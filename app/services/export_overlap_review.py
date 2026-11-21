
from pathlib import Path
import pandas as pd

from load_dataset import load_datasets
from check_overlap import normalize_name, calculate_similarity


# Menentukan lokasi proyek
BASE_DIR = Path(__file__).resolve().parents[2]

# Folder penyimpanan hasil
OUTPUT_DIR = BASE_DIR / "data" / "processed"

def collect_metadata(nama_wisata, datasets):
    """Mengambil metadata berdasarkan nama wisata yang cocok persis."""

    konfigurasi = [
        (
            "Wisata Utama",
            datasets["wisata_utama"],
            "Nama Objek Wisata",
            {
                "Kecamatan": "Kecamatan",
                "Desa/Lokasi": "Desa_Lokasi",
                "Latitude": "Latitude",
                "Longitude": "Longitude",
                "Kategori": "Kategori_Jenis_Klasifikasi",
                "Sumber": "Sumber",
                "Catatan": "Catatan"
            }
        ),
        (
            "Wisata Diperluas",
            datasets["wisata_diperluas"],
            "Nama_Wisata",
            {
                "Kecamatan": "Kecamatan",
                "Latitude_Y": "Latitude",
                "Longitude_X": "Longitude",
                "Jenis_Wisata": "Kategori_Jenis_Klasifikasi",
                "Sumber": "Sumber",
                "Status_Koordinat": "Status_Koordinat"
            }
        ),
        (
            "Wisata 18 Lokasi",
            datasets["wisata_18_lokasi"],
            "Nama_Wisata",
            {
                "Kabupaten": "Kabupaten",
                "KTA": "KTA",
                "Latitude_Y": "Latitude",
                "Longitude_X": "Longitude",
                "Klasifikasi": "Kategori_Jenis_Klasifikasi"
            }
        )
    ]

    metadata = {
        "Dataset": [],
        "Kecamatan": [],
        "Desa_Lokasi": [],
        "Kabupaten": [],
        "KTA": [],
        "Latitude": [],
        "Longitude": [],
        "Kategori_Jenis_Klasifikasi": [],
        "Sumber": [],
        "Status_Koordinat": [],
        "Catatan": []
    }

    def tambah_nilai(kolom, nilai):
        if pd.notna(nilai):
            nilai = str(nilai).strip()

            if nilai and nilai not in metadata[kolom]:
                metadata[kolom].append(nilai)

    for nama_dataset, df, kolom_nama, pemetaan in konfigurasi:

        cocok = df[
            df[kolom_nama]
            .fillna("")
            .astype(str)
            .str.strip()
            == str(nama_wisata).strip()
        ]

        if cocok.empty:
            continue

        tambah_nilai("Dataset", nama_dataset)

        for _, baris in cocok.iterrows():

            for kolom_asal, kolom_tujuan in pemetaan.items():

                if kolom_asal in df.columns:
                    tambah_nilai(
                        kolom_tujuan,
                        baris[kolom_asal]
                    )

    return {
        kolom: " | ".join(nilai)
        for kolom, nilai in metadata.items()
    }

def export_candidates():

    datasets = load_datasets()

    comparisons = [
        (
            "Wisata Utama vs Wisata Diperluas",
            datasets["wisata_utama"],
            "Nama Objek Wisata",
            datasets["wisata_diperluas"],
            "Nama_Wisata"
        ),
        (
            "Wisata Utama vs Wisata 18 Lokasi",
            datasets["wisata_utama"],
            "Nama Objek Wisata",
            datasets["wisata_18_lokasi"],
            "Nama_Wisata"
        ),
        (
            "Wisata Diperluas vs Wisata 18 Lokasi",
            datasets["wisata_diperluas"],
            "Nama_Wisata",
            datasets["wisata_18_lokasi"],
            "Nama_Wisata"
        )
    ]

    results = []

    for comparison, df_a, col_a, df_b, col_b in comparisons:

        names_a = (
            df_a[col_a]
            .dropna()
            .astype(str)
            .drop_duplicates()
            .tolist()
        )

        names_b = (
            df_b[col_b]
            .dropna()
            .astype(str)
            .drop_duplicates()
            .tolist()
        )

        exact_names = {
            normalize_name(name)
            for name in names_b
        }

        for name_a in names_a:

            # Lewati nama yang sudah cocok persis
            if normalize_name(name_a) in exact_names:
                continue

            for name_b in names_b:

                (
                    character_score,
                    token_score,
                    shared_tokens,
                    subset_match
                ) = calculate_similarity(name_a, name_b)

                if shared_tokens >= 2 and (
                    character_score >= 0.80
                    or token_score >= 0.50
                    or subset_match
                ):

                   
                    # Mengambil metadata kedua nama wisata
                    metadata_a = collect_metadata(name_a, datasets)
                    metadata_b = collect_metadata(name_b, datasets)

                    # Menyimpan hasil perbandingan dan metadata
                    results.append({
                        "Perbandingan": comparison,
                        "Nama_Wisata_A": name_a,
                        "Nama_Wisata_B": name_b,
                        "Kemiripan_Karakter": round(
                            character_score * 100, 2
                        ),
                        "Kesamaan_Kata": round(
                            token_score * 100, 2
                        ),
                        "Jumlah_Kata_Sama": shared_tokens,
                        "Status_Verifikasi": "Belum diperiksa",
                        "Catatan_Verifikasi": "",

                        "Metadata_A_Dataset": metadata_a["Dataset"],
                        "Metadata_A_Kecamatan": metadata_a["Kecamatan"],
                        "Metadata_A_Desa_Lokasi": metadata_a["Desa_Lokasi"],
                        "Metadata_A_Kabupaten": metadata_a["Kabupaten"],
                        "Metadata_A_KTA": metadata_a["KTA"],
                        "Metadata_A_Latitude": metadata_a["Latitude"],
                        "Metadata_A_Longitude": metadata_a["Longitude"],
                        "Metadata_A_Kategori": metadata_a["Kategori_Jenis_Klasifikasi"],
                        "Metadata_A_Sumber": metadata_a["Sumber"],
                        "Metadata_A_Status_Koordinat": metadata_a["Status_Koordinat"],
                        "Metadata_A_Catatan": metadata_a["Catatan"],

                        "Metadata_B_Dataset": metadata_b["Dataset"],
                        "Metadata_B_Kecamatan": metadata_b["Kecamatan"],
                        "Metadata_B_Desa_Lokasi": metadata_b["Desa_Lokasi"],
                        "Metadata_B_Kabupaten": metadata_b["Kabupaten"],
                        "Metadata_B_KTA": metadata_b["KTA"],
                        "Metadata_B_Latitude": metadata_b["Latitude"],
                        "Metadata_B_Longitude": metadata_b["Longitude"],
                        "Metadata_B_Kategori": metadata_b["Kategori_Jenis_Klasifikasi"],
                        "Metadata_B_Sumber": metadata_b["Sumber"],
                        "Metadata_B_Status_Koordinat": metadata_b["Status_Koordinat"],
                        "Metadata_B_Catatan": metadata_b["Catatan"]
                    })               
            
    # Membuat folder jika belum tersedia
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Mengubah hasil menjadi DataFrame
    df_results = pd.DataFrame(results)

    # Memeriksa apakah terdapat hasil kandidat
    if not df_results.empty:

        # Mengambil semua kolom metadata
        metadata_columns = [
            column for column in df_results.columns
            if column.startswith("Metadata_A_")
            or column.startswith("Metadata_B_")
        ]

        # Menentukan cara penggabungan setiap kolom
        aggregation = {
            "Perbandingan": lambda x: " | ".join(
                dict.fromkeys(x)
            ),
            "Kemiripan_Karakter": "max",
            "Kesamaan_Kata": "max",
            "Jumlah_Kata_Sama": "max",
            "Status_Verifikasi": "first",
            "Catatan_Verifikasi": "first"
        }

        # Mempertahankan seluruh kolom metadata
        aggregation.update({
            column: "first"
            for column in metadata_columns
        })

        # Menggabungkan pasangan kandidat yang berulang
        df_results = (
            df_results.groupby(
                ["Nama_Wisata_A", "Nama_Wisata_B"],
                as_index=False,
                sort=False
            )
            .agg(aggregation)
        )

        # Mengurutkan hasil
        df_results = df_results.sort_values(
            by=["Kesamaan_Kata", "Kemiripan_Karakter"],
            ascending=False
        )

        # Menambahkan nomor kandidat setelah pengurutan
        df_results.insert(
            0,
            "ID_Kandidat",
            range(1, len(df_results) + 1)
        )

    # Menyimpan hasil ke CSV
    output_file = OUTPUT_DIR / "kandidat_verifikasi_overlap.csv"

    df_results.to_csv(
        output_file,
        index=False,
        encoding="utf-8-sig"
    )

    print("=" * 60)
    print("HASIL EKSPOR KANDIDAT")
    print("=" * 60)
    print(f"Jumlah kandidat: {len(df_results)}")
    print(f"File tersimpan di: {output_file}")


if __name__ == "__main__":
    export_candidates()
