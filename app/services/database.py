
import os
import psycopg2
from dotenv import load_dotenv

# Memuat konfigurasi dari file .env
BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))
    )
)

load_dotenv(
    os.path.join(BASE_DIR, ".env"),
    override=True
)


def get_db_connection():
    """Membuat koneksi ke PostgreSQL."""

    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )


def load_datasets_from_db():
    import pandas as pd

    conn = get_db_connection()

    try:
        wisata = pd.read_sql(
            "SELECT * FROM lokasi_wisata",
            conn
        )

        penginapan = pd.read_sql(
            "SELECT * FROM penginapan",
            conn
        )

        # Mengembalikan nama kolom wisata
        # agar kompatibel dengan knowledge_base.py
        wisata = wisata.rename(columns={
            "canonical_name": "Nama_Wisata",
            "category": "Jenis_Wisata",
            "district": "Kecamatan",
            "location": "Lokasi",
            "latitude": "Latitude",
            "longitude": "Longitude",
            "attraction": "Atraksi_Daya_Tarik",
            "description_notes": "Catatan",
            "source_references": "Referensi_Sumber",
            "source_files": "Sumber"
        })

        # Mengembalikan nama kolom penginapan
        penginapan = penginapan.rename(columns={
            "canonical_name": "Nama_Akomodasi",
            "accommodation_type": "Jenis_Akomodasi",
            "class_rating": "Klasifikasi",
            "district": "Kecamatan",
            "address": "Alamat",
            "latitude": "Latitude",
            "longitude": "Longitude",
            "nearby_tourism": "Wisata_Terdekat",
            "price_traveloka_rp": "Harga_Traveloka",
            "price_expedia_hotelscom_rp": "Harga_Expedia",
            "price_penginapan_co_id_rp": "Harga_Penginapan",
            "review_score_10": "Rating",
            "source_references": "Referensi_Sumber",
            "notes": "Catatan",
            "source_files": "Sumber"
        })

        return {
            "lokasi_wisata": wisata,
            "penginapan": penginapan
        }

    finally:
        conn.close()
