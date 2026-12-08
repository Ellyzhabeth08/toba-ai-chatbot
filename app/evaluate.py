import os
from functools import lru_cache
from pathlib import Path

import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


# ==========================================
# KONFIGURASI GROUND TRUTH
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[1]
GROUND_TRUTH_PATH = (
    BASE_DIR
    / "data"
    / "processed"
    / "ground_truth_evaluasi.csv"
)

# Ambang awal pencocokan pertanyaan.
# Nilai ini perlu diuji dengan contoh pertanyaan yang benar-benar relevan
# dan tidak relevan sebelum dijadikan patokan final penelitian.
QUESTION_MATCH_THRESHOLD = float(
    os.getenv("QUESTION_MATCH_THRESHOLD", "0.75")
)

EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"


# ==========================================
# MODEL EMBEDDING
# ==========================================

embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)


# ==========================================
# NORMALISASI TEKS
# ==========================================

def normalize_text(text):
    """Menormalkan teks untuk pencocokan pertanyaan secara tepat."""
    if pd.isna(text):
        return ""

    text = str(text).strip().lower()
    return " ".join(text.split())


# ==========================================
# MEMUAT DAN MENYIAPKAN GROUND TRUTH
# ==========================================

@lru_cache(maxsize=1)
def load_ground_truth():
    """Memuat Ground Truth sekali agar tidak membaca CSV berulang kali."""

    if not GROUND_TRUTH_PATH.exists():
        raise FileNotFoundError(
            f"File Ground Truth tidak ditemukan: {GROUND_TRUTH_PATH}"
        )

    df = pd.read_csv(GROUND_TRUTH_PATH, encoding="utf-8-sig")

    required_columns = ["Kategori", "Pertanyaan", "Ground_Truth"]
    missing_columns = [
        column for column in required_columns if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            "Kolom wajib tidak ditemukan pada Ground Truth: "
            + ", ".join(missing_columns)
        )

    # Baris tanpa pertanyaan atau jawaban referensi tidak dapat dievaluasi.
    df = df.copy()
    df["Pertanyaan"] = df["Pertanyaan"].fillna("").astype(str).str.strip()
    df["Ground_Truth"] = df["Ground_Truth"].fillna("").astype(str).str.strip()
    df["Kategori"] = df["Kategori"].fillna("").astype(str).str.strip()
    df = df[
        (df["Pertanyaan"] != "")
        & (df["Ground_Truth"] != "")
    ].copy()

    df["_pertanyaan_normalized"] = df["Pertanyaan"].apply(normalize_text)
    df["_kategori_normalized"] = df["Kategori"].apply(normalize_text)

    return df.reset_index(drop=True)


@lru_cache(maxsize=16)
def get_question_embeddings(category_key):
    """Membuat embedding pertanyaan referensi sesuai kategori, lalu menyimpannya."""
    df = load_ground_truth()

    if category_key == "__all__":
        filtered = df
    elif category_key == "__wisata__":
        filtered = df[df["_kategori_normalized"] == "wisata"]
    elif category_key == "__penginapan__":
        filtered = df[
            df["_kategori_normalized"].isin(["penginapan", "labersa"])
        ]
    else:
        filtered = df[df["_kategori_normalized"] == category_key]

    filtered = filtered.reset_index(drop=True)

    if filtered.empty:
        return filtered, None

    embeddings = embedding_model.encode(
        filtered["Pertanyaan"].tolist(),
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )

    return filtered, embeddings


# ==========================================
# FILTER KATEGORI
# ==========================================

def get_category_key(category):
    category_normalized = normalize_text(category)

    if category_normalized in {
        "", "semua kategori", "semua", "all", "all categories"
    }:
        return "__all__"

    if category_normalized in {"wisata", "budaya", "lokasi"}:
        return "__wisata__"

    if category_normalized in {"hotel", "penginapan"}:
        return "__penginapan__"

    return category_normalized


# ==========================================
# MENCARI GROUND TRUTH
# ==========================================

def find_ground_truth(question, category):
    """
    Prioritas pencarian:
    1. Pertanyaan yang sama persis setelah normalisasi.
    2. Pertanyaan dengan kemiripan embedding tertinggi.
    3. Jika skor di bawah threshold, kembalikan None.

    Skor kemiripan pertanyaan TIDAK sama dengan skor evaluasi jawaban.
    """
    question_normalized = normalize_text(question)

    if not question_normalized:
        return None

    category_key = get_category_key(category)
    filtered_data, question_embeddings = get_question_embeddings(category_key)

    if filtered_data.empty:
        return None

    # 1. Prioritaskan pertanyaan yang sama persis.
    exact_matches = filtered_data[
        filtered_data["_pertanyaan_normalized"] == question_normalized
    ]

    if not exact_matches.empty:
        result = exact_matches.iloc[0].to_dict()
        result["_match_method"] = "exact"
        result["_question_similarity"] = 1.0
        return result

    # 2. Cari kandidat semantik paling mirip.
    question_embedding = embedding_model.encode(
        [str(question)],
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )

    scores = cosine_similarity(question_embedding, question_embeddings)[0]
    best_index = int(scores.argmax())
    best_score = float(scores[best_index])

    # 3. Jangan gunakan kandidat yang kemiripannya terlalu rendah.
    if best_score < QUESTION_MATCH_THRESHOLD:
        return None

    result = filtered_data.iloc[best_index].to_dict()
    result["_match_method"] = "semantic"
    result["_question_similarity"] = best_score
    return result


# ==========================================
# COSINE SIMILARITY JAWABAN
# ==========================================

def calculate_cosine_similarity(answer_llm, answer_ground_truth):
    embeddings = embedding_model.encode(
        [str(answer_llm), str(answer_ground_truth)],
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False
    )

    score = cosine_similarity(
        [embeddings[0]],
        [embeddings[1]],
    )[0][0]

    return float(score)


# ==========================================
# VERIFIKASI FAKTUAL BERBASIS REFERENSI TERVALIDASI
# ==========================================

def verify_factual_answer(answer_llm, ground_truth):
    """
    Tidak mengeluarkan vonis benar/salah hanya dari cosine similarity.

    Verifikasi faktual baru boleh dilakukan jika baris referensi memiliki:
    - Status_Verifikasi yang secara eksplisit menyatakan terverifikasi; dan
    - Fakta_Kunci berisi fakta atomik yang sudah diperiksa dari sumber.

    Dataset saat ini belum memiliki kolom Fakta_Kunci dan sebagian besar
    status sumber masih meminta pemeriksaan. Karena itu hasilnya N/A.
    """
    verification_status = normalize_text(
        ground_truth.get("Status_Verifikasi", "")
    )
    key_facts_raw = ground_truth.get("Fakta_Kunci", "")

    if verification_status not in {"terverifikasi", "terverifikasi sumber"}:
        return {
            "factual_verification": "Belum dapat diverifikasi",
            "factual_verification_note": (
                "Status sumber Ground Truth belum menyatakan terverifikasi. "
                "Periksa sumber rujukan terlebih dahulu."
            ),
            "factual_checks": [],
            "factual_score": None,
        }

    if pd.isna(key_facts_raw) or not str(key_facts_raw).strip():
        return {
            "factual_verification": "Belum dapat diverifikasi",
            "factual_verification_note": (
                "Referensi belum memiliki daftar Fakta_Kunci yang telah "
                "dipecah dan divalidasi. Ground Truth berbentuk paragraf "
                "tidak cukup untuk menentukan benar atau salah secara otomatis."
            ),
            "factual_checks": [],
            "factual_score": None,
        }

    # Format Fakta_Kunci yang didukung: satu fakta per baris atau dipisahkan |.
    facts = [
        item.strip()
        for item in str(key_facts_raw).replace("\n", "|").split("|")
        if item.strip()
    ]
    answer_normalized = normalize_text(answer_llm)
    checks = [
        {"fact": fact, "found_in_answer": normalize_text(fact) in answer_normalized}
        for fact in facts
    ]
    found_count = sum(item["found_in_answer"] for item in checks)

    # Kehadiran fakta dapat diperiksa, tetapi ketiadaan fakta bukan bukti
    # bahwa model menyampaikan fakta yang salah. Karena itu tidak ada vonis
    # "Tidak sesuai" hanya berdasarkan pencocokan string.
    if found_count == len(facts):
        status = "Fakta kunci ditemukan"
    elif found_count > 0:
        status = "Sebagian fakta kunci ditemukan"
    else:
        status = "Fakta kunci tidak ditemukan"

    return {
        "factual_verification": status,
        "factual_verification_note": (
            "Pemeriksaan ini hanya mencocokkan keberadaan frasa fakta kunci. "
            "Hasilnya bukan bukti final kebenaran atau kesalahan jawaban."
        ),
        "factual_checks": checks,
        "factual_score": round(found_count / len(facts) * 100, 2) if facts else None,
    }


# ==========================================
# EVALUASI JAWABAN MODEL
# ==========================================


def evaluate_answer(question, category, answer_llm, model_name):
    ground_truth = find_ground_truth(question, category)

    def zero_score_result(status, note, matched=None):
        return {
            "model": model_name,
            "question": question,
            "answer": answer_llm,
            "ground_truth": matched.get("Ground_Truth") if matched else None,
            "matched_question": matched.get("Pertanyaan") if matched else None,
            "ground_truth_id": matched.get("ID") if matched else None,
            "question_similarity": (
                round(float(matched["_question_similarity"]), 4)
                if matched else None
            ),
            "match_method": matched.get("_match_method") if matched else None,

            # Tidak ada skor cosine yang valid
            "cosine_similarity": None,
            "cosine_similarity_percentage": 0,
            "similarity_percentage": 0,

            "factual_verification": "Belum dapat diverifikasi",
            "factual_verification_note": note,
            "factual_checks": [],
            "factual_score": None,

            "reference_verification_status": (
                matched.get("Status_Verifikasi", "Tidak tersedia")
                if matched else "Tidak ditemukan"
            ),
            "evaluation_status": status,
            "status": status,
        }

    # 1. Ground Truth tidak ditemukan
    if ground_truth is None:
        return zero_score_result(
            "Ground Truth tidak ditemukan",
            "Pertanyaan tidak memiliki pasangan Ground Truth yang relevan. "
            "Persentase ditampilkan 0% karena referensi tidak ditemukan."
        )

    reference_answer = str(
        ground_truth.get("Ground_Truth", "")
    ).strip()

    # 2. Referensi kosong atau placeholder
    placeholder_markers = (
        "belum ada angka",
        "isi dari",
        "placeholder",
        "belum ada",
        "belum dipastikan",
        "tidak disebut"
    )

    if not reference_answer or any(
        marker in normalize_text(reference_answer)
        for marker in placeholder_markers
    ):
        return zero_score_result(
            "Referensi tidak layak dievaluasi",
            "Ground Truth kosong atau berisi informasi yang belum layak "
            "dijadikan referensi evaluasi.",
            ground_truth
        )

    # 3. Periksa status verifikasi sumber
    verification_status = normalize_text(
        ground_truth.get("Status_Verifikasi", "")
    )

    if verification_status not in {
        "terverifikasi",
        "terverifikasi sumber"
    }:
        return zero_score_result(
            "Referensi belum terverifikasi",
            "Sumber Ground Truth belum terverifikasi. "
            "Cosine Similarity tidak dihitung.",
            ground_truth
        )

    # 4. Periksa ketersediaan fakta kunci
    key_facts = ground_truth.get("Fakta_Kunci", "")

    if pd.isna(key_facts) or not str(key_facts).strip():
        return zero_score_result(
            "Fakta kunci belum tersedia",
            "Fakta_Kunci belum diisi dan divalidasi.",
            ground_truth
        )

    # 5. Hanya referensi valid yang boleh dihitung
    score = calculate_cosine_similarity(
        answer_llm,
        reference_answer
    )

    factual_result = verify_factual_answer(
        answer_llm,
        ground_truth
    )

    return {
        "model": model_name,
        "question": question,
        "answer": answer_llm,
        "ground_truth": reference_answer,
        "matched_question": ground_truth.get("Pertanyaan"),
        "ground_truth_id": ground_truth.get("ID"),
        "question_similarity": round(
            float(ground_truth["_question_similarity"]), 4
        ),
        "match_method": ground_truth["_match_method"],

        "cosine_similarity": score,
        "cosine_similarity_percentage": round(score * 100, 2),
        "similarity_percentage": round(score * 100, 2),

        **factual_result,

        "reference_verification_status": ground_truth.get(
            "Status_Verifikasi", "Tidak tersedia"
        ),
        "evaluation_status": "Berhasil dievaluasi",
        "status": "Berhasil dievaluasi",
    }


# ==========================================
# PENGUJIAN MANUAL
# ==========================================

if __name__ == "__main__":
    question = "Di mana lokasi Balerong Balige di Kabupaten Toba?"
    category = "wisata"

    jawaban_llm = (
        "Balerong Balige berada di kawasan Balige, Kabupaten Toba."
    )

    hasil = evaluate_answer(
        question=question,
        category=category,
        answer_llm=jawaban_llm,
        model_name="Llama 3.1 8B",
    )

    print("\n" + "=" * 55)
    print("HASIL EVALUASI LLM")
    print("=" * 55)

    for key, value in hasil.items():
        print(f"{key}: {value}")
