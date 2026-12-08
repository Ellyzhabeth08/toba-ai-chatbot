
import re
import pandas as pd

from app.services.database import load_datasets_from_db


# ==========================================
# KATA UMUM YANG DIABAIKAN
# ==========================================

STOPWORDS = {
    "berada", "kecamatan", "mana",
    "apa", "saja", "yang", "ada", "di", "ke", "dari",
    "kabupaten", "toba", "wisata", "tempat", "objek",
    "informasi", "tolong", "jelaskan", "sebutkan",
    "untuk", "dan", "atau", "dengan", "berapa",
    "bagaimana", "apakah", "ini", "itu", "sekitar",
    "terdekat", "dekat", "tampilkan", "daftar",
    "adalah", "merupakan", "wilayah", "tentang",
    "hotel", "penginapan", "akomodasi",
    "unggulan", "terbaik", "utama"
}


# ==========================================
# NORMALISASI TEKS
# ==========================================

def normalize_text(text):
    """Mengubah teks menjadi huruf kecil dan menghapus tanda baca."""

    return " ".join(
        re.findall(r"[a-z0-9]+", str(text).lower())
    )


def get_query_tokens(question):
    """Mengambil kata penting dari pertanyaan pengguna."""

    normalized = normalize_text(question)

    return {
        word
        for word in normalized.split()
        if len(word) >= 3 and word not in STOPWORDS
    }


# ==========================================
# DETEKSI KECAMATAN
# ==========================================

def detect_location(question, datasets):
    """Mendeteksi kecamatan berdasarkan data PostgreSQL."""

    normalized_question = normalize_text(question)

    all_districts = set()

    for df in datasets.values():

        if "Kecamatan" not in df.columns:
            continue

        for district in df["Kecamatan"].dropna().unique():

            district = str(district).strip()

            if district:
                all_districts.add(district)

    # Memprioritaskan nama kecamatan yang lebih panjang
    sorted_districts = sorted(
        all_districts,
        key=len,
        reverse=True
    )

    for district in sorted_districts:

        normalized_district = normalize_text(district)

        if normalized_district in normalized_question:
            return district

    return None


# ==========================================
# FILTER BERDASARKAN KECAMATAN
# ==========================================

def filter_by_location(df, location):
    """Memfilter data berdasarkan kecamatan."""

    if "Kecamatan" not in df.columns:
        return df.iloc[0:0]

    normalized_location = normalize_text(location)

    return df[
        df["Kecamatan"].fillna("").apply(
            lambda value: normalize_text(value)
            == normalized_location
        )
    ]


# ==========================================
# PENCARIAN BERDASARKAN RELEVANSI
# ==========================================

def rank_dataset_rows(df, query_tokens, limit=5):
    """Mencari baris dataset berdasarkan relevansi kata."""

    if not query_tokens:
        return []

    results = []

    name_columns = [
        "Nama_Wisata",
        "Nama_Akomodasi",
        "Nama_Hotel",
        "Nama Objek Wisata",
        "Nama Hotel",
        "Nama_Alternatif"
    ]

    for position, (_, row) in enumerate(df.iterrows()):

        name_score = 0

        # Skor kecocokan nama
        for column in name_columns:

            if column not in row.index or pd.isna(row[column]):
                continue

            name_tokens = set(
                normalize_text(row[column]).split()
            )

            name_score = max(
                name_score,
                len(query_tokens.intersection(name_tokens))
            )

        # Skor kecocokan seluruh informasi
        row_text = " ".join(
            str(value)
            for column, value in row.items()
            if column not in {"id", "raw_data"}
            and pd.notna(value)
        )

        row_tokens = set(
            normalize_text(row_text).split()
        )

        general_score = len(
            query_tokens.intersection(row_tokens)
        )

        if name_score > 0:

            results.append(
                (name_score, general_score, position, row)
            )

    if not results:
        return []

    highest_name_score = max(
        item[0] for item in results
    )

    results = [
        item for item in results
        if item[0] == highest_name_score
    ]

    results.sort(
        key=lambda item: (-item[1], item[2])
    )

    return [
        item[3] for item in results[:limit]
    ]


# ==========================================
# FORMAT DATA MENJADI KONTEKS
# ==========================================

def format_record(row):
    """Mengubah satu baris dataset menjadi teks."""

    information = []

    ignored_columns = {
        "id",
        "raw_data",
        "No",
        "FID",
        "OBJECTID"
    }

    for column, value in row.items():

        if column in ignored_columns:
            continue

        if pd.isna(value):
            continue

        information.append(
            f"{column}: {value}"
        )

    return "- " + "; ".join(information)


# ==========================================
# MEMBANGUN KNOWLEDGE CONTEXT
# ==========================================

def build_knowledge_context(
    question,
    category,
    limit_per_dataset=10
):
    """Mengambil informasi dari PostgreSQL untuk chatbot."""

    # Memuat data langsung dari PostgreSQL
    datasets = load_datasets_from_db()

    # Menentukan dataset berdasarkan kategori
    if category == "wisata":

        df = datasets["lokasi_wisata"]

    elif category == "penginapan":

        df = datasets["penginapan"]

    else:

        raise ValueError(
            "Kategori tidak valid."
        )

    # Mendeteksi kecamatan
    detected_location = detect_location(
        question,
        datasets
    )

    # Pencarian berdasarkan kecamatan
    if detected_location:

        filtered_df = filter_by_location(
            df,
            detected_location
        )

        matched_rows = filtered_df.head(
            limit_per_dataset
        ).to_dict("records")

    # Pencarian berdasarkan relevansi kata
    else:

        query_tokens = get_query_tokens(question)

        matched_rows = rank_dataset_rows(
            df=df,
            query_tokens=query_tokens,
            limit=limit_per_dataset
        )

    # Membentuk konteks dan sumber informasi
    context_parts = []
    source_names = []

    for row in matched_rows:

        if isinstance(row, dict):
            row = pd.Series(row)

        context_parts.append(
            format_record(row)
        )

        if (
            "Sumber" in row.index
            and pd.notna(row["Sumber"])
        ):

            source = str(row["Sumber"])

            if source not in source_names:
                source_names.append(source)

    # Menyusun konteks untuk model
    if context_parts:

        context = (
            "INFORMASI ACUAN DARI DATABASE POSTGRESQL:\n"
            f"Kategori: {category}\n"
            + "\n".join(context_parts)
        )

    else:

        context = (
            "Tidak ditemukan informasi yang cocok "
            "dengan pertanyaan pada database penelitian."
        )

    return {
        "context": context,
        "matched_records": len(matched_rows),
        "sources": source_names,
        "has_match": len(matched_rows) > 0,
        "detected_location": detected_location
    }
