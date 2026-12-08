
from pathlib import Path
import pandas as pd

# =====================================
# LOKASI DATASET TOBA-HALBENCH
# =====================================

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = BASE_DIR / "data" / "processed"

# =====================================
# FUNGSI MEMBACA CSV
# =====================================

def read_dataset(filename):
    """Membaca CSV dari folder data/processed."""

    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {file_path}"
        )

    return pd.read_csv(
        file_path,
        encoding="utf-8-sig",
        low_memory=False
    )

# =====================================
# MEMUAT KNOWLEDGE BASE
# =====================================

def load_datasets():
    """
    Membaca dataset utama untuk Knowledge Base
    wisata dan penginapan Kabupaten Toba.
    """

    datasets = {
        "lokasi_wisata": read_dataset(
            "knowledge_base_wisata.csv"
        ),

        "penginapan": read_dataset(
            "knowledge_base_penginapan.csv"
        )
    }

    return datasets

# =====================================
# MEMUAT GROUND TRUTH
# =====================================

def load_ground_truth():
    """
    Membaca dataset Ground Truth secara terpisah
    untuk proses evaluasi jawaban model.
    """

    ground_truth = read_dataset(
        "ground_truth_evaluasi.csv"
    )

    return ground_truth

# =====================================
# RINGKASAN DATASET
# =====================================

def show_dataset_summary(datasets=None):

    if datasets is None:
        datasets = load_datasets()

    for name, df in datasets.items():

        print("\n" + "=" * 65)
        print("NAMA DATASET:", name)
        print("=" * 65)

        print("JUMLAH BARIS:", len(df))
        print("JUMLAH KOLOM:", len(df.columns))

        print("\nDAFTAR KOLOM:")
        print(list(df.columns))

        print("\nJUMLAH DATA KOSONG:")
        missing = df.isna().sum()
        missing = missing[missing > 0]

        if missing.empty:
            print("Tidak ada data kosong.")
        else:
            print(missing.to_string())

        print("\nCONTOH DATA:")
        print(df.head(3).to_string(index=False))

    # Ringkasan Ground Truth

    ground_truth = load_ground_truth()

    print("\n" + "=" * 65)
    print("DATASET GROUND TRUTH")
    print("=" * 65)

    print("JUMLAH BARIS:", len(ground_truth))
    print("JUMLAH KOLOM:", len(ground_truth.columns))
    print("DAFTAR KOLOM:", list(ground_truth.columns))

    print("\nCONTOH GROUND TRUTH:")
    print(ground_truth.head(3).to_string(index=False))

# =====================================
# PENGUJIAN LOAD DATASET
# =====================================

if __name__ == "__main__":
    show_dataset_summary()