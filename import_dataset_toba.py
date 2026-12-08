from pathlib import Path
import json
import getpass

import pandas as pd
import psycopg2
from psycopg2.extras import Json, execute_values

BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw"

WISATA_FILE = RAW_DIR / "dataset_lokasi_wisata_GABUNGAN_FINAL.csv"
PENGINAPAN_FILE = RAW_DIR / "dataset_penginapan_GABUNGAN_FINAL.csv"
GROUND_TRUTH_FILE = RAW_DIR / "ground_truth_TOBA_HALBENCH_GABUNGAN.xlsx"


def clean(value):
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        value = value.item()
    return value


def as_dict(row):
    return {str(k): clean(v) for k, v in row.items()}


def as_number(value):
    value = clean(value)
    if value is None or str(value).strip() == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def as_integer(value):
    value = as_number(value)
    return int(value) if value is not None else None


def jsonb(data):
    return Json(data, dumps=lambda obj: json.dumps(obj, ensure_ascii=False, default=str))


def main():
    for path in (WISATA_FILE, PENGINAPAN_FILE, GROUND_TRUTH_FILE):
        if not path.exists():
            raise FileNotFoundError(f"File tidak ditemukan: {path}")

    wisata = pd.read_csv(WISATA_FILE, encoding="utf-8-sig")
    penginapan = pd.read_csv(PENGINAPAN_FILE, encoding="utf-8-sig")
    gt = pd.read_excel(
        GROUND_TRUTH_FILE,
        sheet_name="Semua Ground Truth",
        engine="openpyxl",
    )

    master = penginapan[penginapan["Record_Type"] == "Accommodation_Master"].copy()
    suplemen = penginapan[
        penginapan["Record_Type"].astype(str).str.startswith("Labersa_Supplement_")
    ].copy()
    qa = penginapan[penginapan["Record_Type"] == "Hotel_Ground_Truth_QA"].copy()

    print("\nPemeriksaan sebelum impor:")
    print(f"Lokasi wisata          : {len(wisata)}")
    print(f"Penginapan utama       : {len(master)}")
    print(f"Penginapan suplemen    : {len(suplemen)}")
    print(f"Baris QA yang dilewati : {len(qa)}")
    print(f"Ground Truth           : {len(gt)}")

    expected = {
        "wisata": (len(wisata), 72),
        "penginapan utama": (len(master), 68),
        "penginapan suplemen": (len(suplemen), 54),
        "baris QA": (len(qa), 4),
        "Ground Truth": (len(gt), 207),
    }
    for label, (actual, target) in expected.items():
        if actual != target:
            raise ValueError(f"Jumlah {label} tidak sesuai: {actual}; target {target}")

    password = getpass.getpass("Masukkan password PostgreSQL user postgres: ")
    conn = psycopg2.connect(
        host="localhost",
        port=5433,
        dbname="toba_knowledge_db",
        user="postgres",
        password=password,
    )

    try:
        with conn:
            with conn.cursor() as cur:
                # Do not duplicate or overwrite existing data.
                tables = ("lokasi_wisata", "penginapan", "penginapan_suplemen", "ground_truth")
                counts = {}
                for table in tables:
                    cur.execute(f"SELECT COUNT(*) FROM {table}")
                    counts[table] = cur.fetchone()[0]
                if any(counts.values()):
                    details = ", ".join(f"{name}={count}" for name, count in counts.items())
                    raise RuntimeError(
                        "Impor dibatalkan: tabel tujuan tidak kosong (" + details +
                        "). Tidak ada data yang dihapus atau ditimpa."
                    )

                # Import 72 tourism records; preserve all source columns in raw_data.
                rows = []
                for _, row in wisata.iterrows():
                    d = as_dict(row)
                    rows.append((
                        d.get("Canonical_Name"), d.get("Category"), d.get("District"),
                        d.get("Location"), as_number(d.get("Latitude")),
                        as_number(d.get("Longitude")), d.get("Attraction"),
                        d.get("Description_Notes"), d.get("Source_References"),
                        d.get("Source_Files"), jsonb(d),
                    ))
                execute_values(cur, """
                    INSERT INTO lokasi_wisata
                    (canonical_name, category, district, location, latitude, longitude,
                     attraction, description_notes, source_references, source_files, raw_data)
                    VALUES %s
                """, rows)

                # Import 68 main accommodation records.
                rows = []
                for _, row in master.iterrows():
                    d = as_dict(row)
                    rows.append((
                        d.get("Canonical_Name"), d.get("Accommodation_Type"),
                        d.get("Class_Rating"), d.get("District"), d.get("Address"),
                        as_number(d.get("Latitude")), as_number(d.get("Longitude")),
                        d.get("Nearby_Tourism"), as_number(d.get("Price_Traveloka_Rp")),
                        as_number(d.get("Price_Expedia_Hotelscom_Rp")),
                        as_number(d.get("Price_Penginapan_co_id_Rp")),
                        as_number(d.get("Review_Score_10")), d.get("Source_References"),
                        d.get("Notes"), d.get("Source_Files"), jsonb(d),
                    ))
                execute_values(cur, """
                    INSERT INTO penginapan
                    (canonical_name, accommodation_type, class_rating, district, address,
                     latitude, longitude, nearby_tourism, price_traveloka_rp,
                     price_expedia_hotelscom_rp, price_penginapan_co_id_rp,
                     review_score_10, source_references, notes, source_files, raw_data)
                    VALUES %s
                """, rows)

                # Import 54 Labersa supplementary records; skip 4 QA rows.
                rows = []
                for _, row in suplemen.iterrows():
                    d = as_dict(row)
                    rows.append((
                        d.get("Record_Type"), d.get("Canonical_Name"), d.get("Question"),
                        d.get("Ground_Truth_Answer"), as_integer(d.get("Year")),
                        as_number(d.get("Numeric_Value")), d.get("Source_References"),
                        d.get("Notes"), d.get("Source_Files"), jsonb(d),
                    ))
                execute_values(cur, """
                    INSERT INTO penginapan_suplemen
                    (record_type, canonical_name, question, ground_truth_answer, year,
                     numeric_value, source_references, notes, source_files, raw_data)
                    VALUES %s
                """, rows)

                # Import 207 rows from the Excel sheet "Semua Ground Truth".
                rows = []
                for _, row in gt.iterrows():
                    d = as_dict(row)
                    rows.append((
                        d.get("ID"), d.get("Kategori"), d.get("Subkategori"),
                        d.get("Nama_Entitas"), d.get("Pertanyaan"),
                        d.get("Ground_Truth"), d.get("Sumber"),
                        d.get("Jenis_Ground_Truth"),
                    ))
                execute_values(cur, """
                    INSERT INTO ground_truth
                    (gt_code, category, subcategory, entity_name, question,
                     ground_truth, source, ground_truth_type)
                    VALUES %s
                """, rows)

        print("\nIMPOR BERHASIL. Jumlah data di PostgreSQL:")
        with conn.cursor() as cur:
            for table in ("lokasi_wisata", "penginapan", "penginapan_suplemen", "ground_truth"):
                cur.execute(f"SELECT COUNT(*) FROM {table}")
                print(f"{table:22s}: {cur.fetchone()[0]} baris")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
