
from sentence_transformers import SentenceTransformer
from app.services.database import get_db_connection
from pgvector.psycopg2 import register_vector


# ==========================================
# KONFIGURASI CHUNKING DAN EMBEDDING
# ==========================================

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

embedding_model = SentenceTransformer(EMBEDDING_MODEL)


# ==========================================
# MEMBAGI TEKS MENJADI CHUNK
# ==========================================

def split_text(text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    words = str(text).split()

    if not words:
        return []

    chunks = []
    start = 0

    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        chunks.append(chunk)

        if end >= len(words):
            break

        start = end - overlap

    return chunks


# ==========================================
# MEMBENTUK DOKUMEN WISATA
# ==========================================

def build_wisata_documents(cursor):

    cursor.execute("""
        SELECT
            id,
            canonical_name,
            category,
            district,
            location,
            attraction,
            description_notes
        FROM lokasi_wisata
        ORDER BY id
    """)

    documents = []

    for row in cursor.fetchall():

        (
            record_id,
            name,
            category,
            district,
            location,
            attraction,
            notes
        ) = row

        content_parts = [
            f"Nama wisata: {name or ''}.",
            f"Kategori: {category or ''}.",
            f"Kecamatan: {district or ''}.",
            f"Lokasi: {location or ''}.",
            f"Daya tarik: {attraction or ''}.",
            f"Catatan: {notes or ''}."
        ]

        documents.append({
            "name": name or f"Wisata {record_id}",
            "type": "wisata",
            "source": f"lokasi_wisata.id={record_id}",
            "content": " ".join(content_parts)
        })

    return documents


# ==========================================
# MEMBENTUK DOKUMEN PENGINAPAN
# ==========================================

def build_penginapan_documents(cursor):

    cursor.execute("""
        SELECT
            id,
            canonical_name,
            accommodation_type,
            class_rating,
            district,
            address,
            nearby_tourism,
            notes
        FROM penginapan
        ORDER BY id
    """)

    documents = []

    for row in cursor.fetchall():

        (
            record_id,
            name,
            accommodation_type,
            class_rating,
            district,
            address,
            nearby_tourism,
            notes
        ) = row

        content_parts = [
            f"Nama penginapan: {name or ''}.",
            f"Jenis akomodasi: {accommodation_type or ''}.",
            f"Klasifikasi: {class_rating or ''}.",
            f"Kecamatan: {district or ''}.",
            f"Alamat: {address or ''}.",
            f"Wisata terdekat: {nearby_tourism or ''}.",
            f"Catatan: {notes or ''}."
        ]

        documents.append({
            "name": name or f"Penginapan {record_id}",
            "type": "penginapan",
            "source": f"penginapan.id={record_id}",
            "content": " ".join(content_parts)
        })

    return documents


# ==========================================
# MEMBENTUK DOKUMEN SUPLEMEN LABERSA
# ==========================================

def build_suplemen_documents(cursor):

    cursor.execute("""
        SELECT
            id,
            record_type,
            canonical_name,
            question,
            ground_truth_answer,
            year,
            numeric_value,
            source_references,
            notes,
            source_files,
            raw_data
        FROM penginapan_suplemen
        ORDER BY id
    """)

    documents = []

    for row in cursor.fetchall():

        (
            record_id,
            record_type,
            name,
            question,
            answer,
            year,
            numeric_value,
            references,
            notes,
            source_files,
            raw_data
        ) = row

        if not isinstance(raw_data, dict):
            raw_data = {}

        address = raw_data.get("Address")
        district = raw_data.get("District")
        nearby_tourism = raw_data.get("Nearby_Tourism")
        accommodation_type = raw_data.get("Accommodation_Type")

        content_parts = [
            f"Nama penginapan: {name or 'Labersa'}.",
            f"Jenis informasi: {record_type or ''}."
        ]

        if accommodation_type:
            content_parts.append(
                f"Jenis akomodasi: {accommodation_type}."
            )

        if district:
            content_parts.append(
                f"Kecamatan: {district}."
            )

        if address:
            content_parts.append(
                f"Alamat: {address}."
            )

        if nearby_tourism:
            content_parts.append(
                f"Wisata terdekat: {nearby_tourism}."
            )

        if question:
            content_parts.append(f"Pertanyaan: {question}.")

        if answer:
            content_parts.append(f"Jawaban: {answer}.")

        if year is not None:
            content_parts.append(f"Tahun: {year}.")

        if numeric_value is not None:
            content_parts.append(
                f"Nilai numerik: {numeric_value}."
            )

        if notes:
            content_parts.append(
                f"Informasi dan catatan: {notes}."
            )

        if references:
            content_parts.append(
                f"Referensi sumber: {references}."
            )

        if source_files:
            content_parts.append(
                f"File sumber: {source_files}."
            )

        documents.append({
            "name": (
                f"{name or 'Labersa'} - "
                f"{record_type or 'Suplemen'} - {record_id}"
            ),
            "type": "penginapan",
            "source": f"penginapan_suplemen.id={record_id}",
            "content": " ".join(content_parts)
        })

    return documents


# ==========================================
# MENYIMPAN DOKUMEN DAN EMBEDDING KE DATABASE
# ==========================================

def save_documents(cursor, documents):

    total_chunks = 0

    for document in documents:

        cursor.execute("""
            INSERT INTO dokumen
                (document_name, document_type, source)
            VALUES (%s, %s, %s)
            RETURNING id
        """, (
            document["name"],
            document["type"],
            document["source"]
        ))

        document_id = cursor.fetchone()[0]

        text_chunks = split_text(document["content"])

        for chunk_text in text_chunks:

            embedding = embedding_model.encode(
                chunk_text
            ).tolist()

            cursor.execute("""
                INSERT INTO chunks
                    (document_id, chunk_text, page_number, embedding)
                VALUES (%s, %s, %s, %s)
            """, (
                document_id,
                chunk_text,
                None,
                embedding
            ))

            total_chunks += 1

    return total_chunks


# ==========================================
# PROSES CHUNKING SELURUH KNOWLEDGE BASE
# ==========================================

def process_chunking():

    conn = get_db_connection()
    register_vector(conn)

    try:

        with conn.cursor() as cursor:

            # Menghapus hasil chunking lama dari ketiga sumber.
            # Tidak menghapus data pada tabel sumber maupun Ground Truth.

            cursor.execute("""
                DELETE FROM chunks
                WHERE document_id IN (
                    SELECT id
                    FROM dokumen
                    WHERE
                        source LIKE 'lokasi_wisata.id=%'
                        OR source LIKE 'penginapan.id=%'
                        OR source LIKE 'penginapan_suplemen.id=%'
                )
            """)

            cursor.execute("""
                DELETE FROM dokumen
                WHERE
                    source LIKE 'lokasi_wisata.id=%'
                    OR source LIKE 'penginapan.id=%'
                    OR source LIKE 'penginapan_suplemen.id=%'
            """)

            wisata_documents = build_wisata_documents(cursor)
            penginapan_documents = build_penginapan_documents(cursor)
            suplemen_documents = build_suplemen_documents(cursor)

            all_documents = (
                wisata_documents
                + penginapan_documents
                + suplemen_documents
            )

            if not all_documents:
                raise ValueError(
                    "Tidak ada data knowledge base yang ditemukan."
                )

            total_chunks = save_documents(
                cursor,
                all_documents
            )

        conn.commit()

        print("CHUNKING KNOWLEDGE BASE BERHASIL")
        print("Jumlah dokumen wisata:", len(wisata_documents))
        print("Jumlah dokumen penginapan:", len(penginapan_documents))
        print("Jumlah dokumen suplemen:", len(suplemen_documents))
        print("Total dokumen:", len(all_documents))
        print("Total chunks:", total_chunks)

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    process_chunking()
