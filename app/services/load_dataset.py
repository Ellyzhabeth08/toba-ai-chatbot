
from pathlib import Path
import pandas as pd

# Menentukan lokasi utama proyek
BASE_DIR = Path(__file__).resolve().parents[2]

# Lokasi penyimpanan dataset
DATA_DIR = BASE_DIR / "data" / "raw"


def load_datasets():
    """Membaca empat dataset wisata dan hotel."""

    datasets = {
        "wisata_utama": pd.read_csv(
            DATA_DIR / "wisata_kabupaten_toba.csv",
            encoding="utf-8-sig"
        ),

        "wisata_diperluas": pd.read_csv(
            DATA_DIR / "dataset_awal_wisata_kabupaten_toba_diperluas.csv",
            encoding="utf-8-sig"
        ),

        "wisata_18_lokasi": pd.read_csv(
            DATA_DIR / "dataset_wisata_kabupaten_toba_18_lokasi.csv",
            encoding="utf-8-sig"
        ),

        "hotel": pd.read_csv(
            DATA_DIR / "hotel_kabupaten_toba.csv",
            sep=";",
            decimal=",",
            encoding="utf-8-sig"
        )
    }

    return datasets


def show_dataset_summary(datasets):
    """Menampilkan ringkasan setiap dataset."""

    for nama, df in datasets.items():
        print("=" * 60)
        print(f"DATASET: {nama}")
        print(f"Jumlah baris: {len(df)}")
        print(f"Jumlah kolom: {len(df.columns)}")

        print("\nNama kolom:")
        print(list(df.columns))

        print("\nJumlah data kosong:")
        data_kosong = df.isna().sum()
        data_kosong = data_kosong[data_kosong > 0]

        if data_kosong.empty:
            print("Tidak ada data kosong.")
        else:
            print(data_kosong.to_string())


def show_dataset_summary(datasets=None):
    """Menampilkan ringkasan setiap dataset."""

    if datasets is None:
        datasets = load_datasets()

    for name, df in datasets.items():
        print("\n" + "=" * 60)
        print("NAMA DATASET:", name)
        print("=" * 60)
        print("JUMLAH BARIS:", len(df))
        print("JUMLAH KOLOM:", len(df.columns))
        print("DAFTAR KOLOM:", list(df.columns))

        print("\nJUMLAH DATA KOSONG:")
        data_kosong = df.isna().sum()
        data_kosong = data_kosong[data_kosong > 0]

        if data_kosong.empty:
            print("Tidak ada data kosong.")
        else:
            print(data_kosong.to_string())

        print("\nCONTOH DATA:")
        print(df.head(2).to_string(index=False))


if __name__ == "__main__":
    show_dataset_summary()