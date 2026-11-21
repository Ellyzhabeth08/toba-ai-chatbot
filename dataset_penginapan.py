
from pathlib import Path
from app.services.load_dataset import load_datasets


# Lokasi folder proyek
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = BASE_DIR / "data" / "penginapan_bersih.csv"


def clean_hotel_dataset():

    datasets = load_datasets()

    # Ambil dataset hotel asli
    df = datasets["hotel"].copy()

    # Hapus kolom nomor urut
    if "No" in df.columns:
        df = df.drop(columns=["No"])

    # Bersihkan spasi pada kolom teks
    for column in df.select_dtypes(include=["object"]).columns:
        df[column] = df[column].apply(
            lambda value: value.strip()
            if isinstance(value, str)
            else value
        )

    # Ubah teks kosong menjadi nilai kosong
    df = df.replace(r"^\s*$", None, regex=True)

    # Hapus hanya baris yang benar-benar identik
    df = df.drop_duplicates()

    # Simpan dataset baru
    df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    print("=" * 55)
    print("DATASET PENGINAPAN BERHASIL DIBERSIHKAN")
    print("=" * 55)
    print("Lokasi file:", OUTPUT_FILE)
    print("Jumlah penginapan:", len(df))
    print("Jumlah kolom:", len(df.columns))
    print("\nDaftar kolom:")
    print(list(df.columns))
    print("\nContoh hasil:")
    print(df.head(10).to_string(index=False))


if __name__ == "__main__":
    clean_hotel_dataset()
