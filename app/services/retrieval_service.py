
import re

from sentence_transformers import SentenceTransformer
from app.services.database import get_db_connection
from pgvector.psycopg2 import register_vector


# ==========================================
# KONFIGURASI RETRIEVAL
# ==========================================

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
DEFAULT_TOP_K = 5
RRF_K = 60

# Delapan data jenis kamar Labersa
ROOM_TYPE_TOP_K = 8

embedding_model = SentenceTransformer(EMBEDDING_MODEL)

STOPWORDS = {
    "apa", "apakah", "saja", "yang", "di", "ke", "dari",
    "dan", "atau", "untuk", "dengan", "pada", "adalah",
    "berapa", "bagaimana", "dimana", "mana", "ada",
    "sebutkan", "jelaskan", "tolong", "the", "and"
}


# ==========================================
# TOKENISASI KEYWORD
# ==========================================

def tokenize_text(text):
    text = str(text or "").lower()
    text = text.replace("_", " ")

    tokens = re.findall(r"\b[a-z0-9]+\b", text)

    return {
        token for token in tokens
        if len(token) >= 2 and token not in STOPWORDS
    }


# ==========================================
# DETEKSI MAKSUD PERTANYAAN
# ==========================================

def detect_room_type_intent(question):
    """
    Mendeteksi pertanyaan yang meminta informasi
    mengenai jenis atau tipe kamar.
    """

    question = str(question or "").lower()

    patterns = [
        r"\btipe\s+tipe\s+kamar\b",
        r"\btipe\s+kamar\b",
        r"\bjenis\s+jenis\s+kamar\b",
        r"\bjenis\s+kamar\b",
        r"\bkamar\s+apa\s+saja\b",
        r"\bmacam\s+macam\s+kamar\b"
    ]

    return any(
        re.search(pattern, question)
        for pattern in patterns
    )


# ==========================================
# IDENTIFIKASI DOKUMEN TIPE KAMAR LABERSA
# ==========================================

def is_labersa_room_type_record(chunk_text):
    """
    Mengidentifikasi dokumen yang berisi jenis kamar,
    bukan dokumen total kamar atau catatan.
    """

    text = str(chunk_text or "")

    if "Labersa_Supplement_Tipe_Kamar" not in text:
        return False

    match = re.search(
        r"Tipe Kamar:\s*([^;]+)",
        text,
        flags=re.IGNORECASE
    )

    if not match:
        return False

    room_name = match.group(1).strip().lower()

    # Tidak memasukkan data total dan catatan
    if room_name.startswith("total"):
        return False

    if room_name.startswith("catatan"):
        return False

    return True


# ==========================================
# MEMBUAT EMBEDDING PERTANYAAN
# ==========================================

def create_query_embedding(question):
    return embedding_model.encode(question).tolist()


# ==========================================
# RECIPROCAL RANK FUSION
# ==========================================

def calculate_rrf(semantic_rank, keyword_rank):

    score = 0.0

    if semantic_rank is not None:
        score += 1 / (RRF_K + semantic_rank)

    if keyword_rank is not None:
        score += 1 / (RRF_K + keyword_rank)

    return score


# ==========================================
# HYBRID RETRIEVAL
# SEMANTIC SEARCH + KEYWORD SEARCH
# ==========================================

def search_relevant_chunks(
    question,
    category=None,
    top_k=DEFAULT_TOP_K
):

    if not question or not question.strip():
        return []

    if category not in (None, "wisata", "penginapan"):
        raise ValueError(
            "Kategori harus wisata, penginapan, atau None."
        )

    if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k < 1:
        raise ValueError(
            "top_k harus berupa bilangan bulat positif."
        )

    room_type_intent = detect_room_type_intent(question)

    query_embedding = create_query_embedding(question)
    query_tokens = tokenize_text(question)

    conn = get_db_connection()
    register_vector(conn)

    try:

        with conn.cursor() as cursor:

            if category is not None:

                cursor.execute("""
                    SELECT
                        d.document_name,
                        d.document_type,
                        d.source,
                        c.chunk_text,
                        1 - (c.embedding <=> %s::vector)
                            AS semantic_similarity
                    FROM chunks c
                    JOIN dokumen d
                        ON c.document_id = d.id
                    WHERE d.document_type = %s
                      AND c.embedding IS NOT NULL
                    ORDER BY c.embedding <=> %s::vector
                """, (
                    query_embedding,
                    category,
                    query_embedding
                ))

            else:

                cursor.execute("""
                    SELECT
                        d.document_name,
                        d.document_type,
                        d.source,
                        c.chunk_text,
                        1 - (c.embedding <=> %s::vector)
                            AS semantic_similarity
                    FROM chunks c
                    JOIN dokumen d
                        ON c.document_id = d.id
                    WHERE c.embedding IS NOT NULL
                    ORDER BY c.embedding <=> %s::vector
                """, (
                    query_embedding,
                    query_embedding
                ))

            rows = cursor.fetchall()

        if not rows:
            return []

        # ======================================
        # MEMBENTUK HASIL PENCARIAN
        # ======================================

        results = []

        for row in rows:

            chunk_text = row[3]
            document_tokens = tokenize_text(chunk_text)

            matched_tokens = query_tokens.intersection(
                document_tokens
            )

            semantic_similarity = float(row[4])

            results.append({
                "document_name": row[0],
                "document_type": row[1],
                "source": row[2],
                "chunk_text": chunk_text,

                # Skor cosine similarity asli
                "semantic_similarity": semantic_similarity,

                # Skala cosine similarity x 100
                "semantic_similarity_percentage":
                    semantic_similarity * 100,

                "matched_keywords": sorted(matched_tokens),

                # Cakupan keyword pertanyaan
                "keyword_score": (
                    len(matched_tokens) / len(query_tokens)
                    if query_tokens else 0.0
                )
            })

        # ======================================
        # PERINGKAT SEMANTIC
        # ======================================

        semantic_results = sorted(
            results,
            key=lambda item: item["semantic_similarity"],
            reverse=True
        )

        semantic_ranks = {}

        for rank, result in enumerate(
            semantic_results, start=1
        ):
            semantic_ranks[result["source"]] = rank

        # ======================================
        # PERINGKAT KEYWORD
        # ======================================

        keyword_results = [
            result for result in results
            if result["keyword_score"] > 0
        ]

        keyword_results.sort(
            key=lambda item: (
                item["keyword_score"],
                item["semantic_similarity"]
            ),
            reverse=True
        )

        keyword_ranks = {}

        for rank, result in enumerate(
            keyword_results, start=1
        ):
            keyword_ranks[result["source"]] = rank

        # ======================================
        # PENGGABUNGAN PERINGKAT DENGAN RRF
        # ======================================

        for result in results:

            source = result["source"]

            semantic_rank = semantic_ranks.get(source)
            keyword_rank = keyword_ranks.get(source)

            result["semantic_rank"] = semantic_rank
            result["keyword_rank"] = keyword_rank

            result["hybrid_score"] = calculate_rrf(
                semantic_rank,
                keyword_rank
            )

        # ======================================
        # PENGURUTAN HASIL HYBRID
        # ======================================

        results.sort(
            key=lambda item: (
                item["hybrid_score"],
                item["semantic_similarity"]
            ),
            reverse=True
        )

        # ======================================
        # PRIORITAS BERDASARKAN INTENT
        # TIPE KAMAR LABERSA
        # ======================================

        if room_type_intent:

            room_type_results = [
                result for result in results
                if is_labersa_room_type_record(
                    result["chunk_text"]
                )
            ]

            # Jika data khusus ditemukan,
            # prioritaskan seluruh jenis kamar.
            if room_type_results:

                room_type_results.sort(
                    key=lambda item: (
                        item["hybrid_score"],
                        item["semantic_similarity"]
                    ),
                    reverse=True
                )

                return room_type_results[:ROOM_TYPE_TOP_K]

        # ======================================
        # HASIL PENCARIAN NORMAL
        # ======================================

        return results[:top_k]

    finally:
        conn.close()


# ==========================================
# MEMBANGUN KONTEKS UNTUK CHATBOT
# ==========================================

def build_retrieval_context(
    question,
    category,
    top_k=DEFAULT_TOP_K
):

    results = search_relevant_chunks(
        question=question,
        category=category,
        top_k=top_k
    )

    context_parts = []
    source_names = []

    for result in results:

        context_parts.append(
            "- " + result["chunk_text"]
        )

        source = result["source"]

        if source and source not in source_names:
            source_names.append(source)

    if context_parts:

        context = (
            "INFORMASI ACUAN DARI DATABASE PENELITIAN:\n"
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
        "matched_records": len(results),
        "sources": source_names,
        "has_match": len(results) > 0,
        "detected_location": None,
        "retrieval_results": results
    }


# ==========================================
# PENGUJIAN HYBRID RETRIEVAL
# ==========================================

if __name__ == "__main__":

    test_questions = [
        {
            "question": "Apa saja tempat wisata di Balige?",
            "category": "wisata"
        },
        {
            "question": "Apa saja hotel di Balige?",
            "category": "penginapan"
        },
        {
            "question": (
                "Apa saja tipe kamar di "
                "Labersa Toba Hotel and Convention Centre?"
            ),
            "category": "penginapan"
        }
    ]

    for test in test_questions:

        question = test["question"]
        category = test["category"]

        knowledge = build_retrieval_context(
            question=question,
            category=category,
            top_k=DEFAULT_TOP_K
        )

        print("\n" + "=" * 70)
        print("PERTANYAAN:", question)
        print("KATEGORI:", category)
        print("JUMLAH HASIL:", knowledge["matched_records"])

        print("\nHASIL HYBRID RETRIEVAL:")

        for index, result in enumerate(
            knowledge["retrieval_results"], start=1
        ):

            print("\nPERINGKAT:", index)
            print("NAMA:", result["document_name"])
            print("SUMBER:", result["source"])

            print(
                "SEMANTIC SIMILARITY x 100:",
                round(
                    result["semantic_similarity_percentage"], 2
                )
            )

            print(
                "HYBRID SCORE:",
                round(result["hybrid_score"], 6)
            )

            print(
                "KEYWORD MATCH:",
                result["matched_keywords"]
            )

            print("ISI:", result["chunk_text"])

        print("\nSUMBER:", knowledge["sources"])
