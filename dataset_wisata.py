
from pathlib import Path
import pandas as pd

from app.services.load_dataset import load_datasets


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = BASE_DIR / "data" / "wisata_gabungan.csv"


# Nama dari wisata_utama yang cocok dengan wisata_diperluas
ALIAS_WISATA = {
    "Siregar Aek Nalas (Pantai Sigaol-Siregar Aek Nalas)": "Pantai Siregar Aek Nalas",
    "Pantai Lumban Bulbul (Pantai Pasir Putih)": "Pantai Lumban Bul Bul",
    "Air Terjun Situmurun (Binangalom)": "Air Terjun Situmurun",
    "Makam Raja Sisingamangaraja XII": "Makam Raja Sisimangaraja XII",
    "Museum T.B. Silalahi Center": "Museum TB Silalahi",
    "Air Terjun Siboruon": "Air Terjun Siboruon",
    "Jangga Dolok (Ekowisata & Perkampungan Tradisional)": "Jangga Dolok",
    "Adian Nalambok (Rest Area)": "Pemandangan Indah Adian Nalambok",
    "Pantai Lumban Binanga (Laguboti)": "Pantai Lumban Binanga",
    "Gereja HKBP Kota Balige": "Gereja HKBP Balige",
}


def clean_value(value):
    """Mengubah nilai kosong menjadi None."""
    if pd.isna(value):
        return None

    return value


def add_source(current, new_source):
    """Menggabungkan informasi sumber tanpa duplikasi."""
    sources = []

    if current:
        sources.extend(str(current).split("; "))

    if new_source:
        sources.extend(str(new_source).split("; "))

    return "; ".join(dict.fromkeys(sources))


def main():
    datasets = load_datasets()

    utama = datasets["wisata_utama"]
    diperluas = datasets["wisata_diperluas"]
    lokasi18 = datasets["wisata_18_lokasi"]

    # Dataset 18 lokasi merupakan pelengkap wisata_diperluas.
    lokasi18_map = {
        str(row["Nama_Wisata"]).strip(): row
        for _, row in lokasi18.iterrows()
    }

    records = []

    # ==========================================
    # 1. MEMBANGUN DATA DARI WISATA DIPERLUAS
    # ==========================================

    for _, row in diperluas.iterrows():

        nama = str(row["Nama_Wisata"]).strip()

        tambahan = lokasi18_map.get(nama)

        record = {
            "Nama_Wisata": nama,
            "Nama_Alternatif": None,
            "Kecamatan": clean_value(row["Kecamatan"]),
            "Desa_Lokasi": None,
            "Jenis_Wisata": clean_value(row["Jenis_Wisata"]),
            "Kategori": None,
            "Latitude": clean_value(row["Latitude_Y"]),
            "Longitude": clean_value(row["Longitude_X"]),
            "KTA": None,
            "Klasifikasi": None,
            "Atraksi_Daya_Tarik": None,
            "Catatan": clean_value(row["Status_Koordinat"]),
            "Sumber": clean_value(row["Sumber"]),
            "Dataset_Asal": "wisata_diperluas",
            "Koordinat_Alternatif": None,
        }

        if tambahan is not None:
            record["KTA"] = clean_value(tambahan["KTA"])
            record["Klasifikasi"] = clean_value(
                tambahan["Klasifikasi"]
            )

            # Menggunakan koordinat dari dataset 18
            # hanya jika koordinat utama belum tersedia.
            if pd.isna(record["Latitude"]):
                record["Latitude"] = clean_value(
                    tambahan["Latitude_Y"]
                )

            if pd.isna(record["Longitude"]):
                record["Longitude"] = clean_value(
                    tambahan["Longitude_X"]
                )

            record["Dataset_Asal"] += "; wisata_18_lokasi"

        records.append(record)

    # ==========================================
    # 2. MENGGABUNGKAN WISATA UTAMA
    # ==========================================

    for _, row in utama.iterrows():

        nama_asli = str(row["Nama Objek Wisata"]).strip()
        nama_cocok = ALIAS_WISATA.get(nama_asli, nama_asli)

        target = next(
            (
                item for item in records
                if item["Nama_Wisata"].strip().casefold()
                == nama_cocok.casefold()
            ),
            None
        )

        if target is None:
            # Jika tidak cocok, tambahkan sebagai objek baru.
            records.append({
                "Nama_Wisata": nama_asli,
                "Nama_Alternatif": None,
                "Kecamatan": clean_value(row["Kecamatan"]),
                "Desa_Lokasi": clean_value(row["Desa/Lokasi"]),
                "Jenis_Wisata": None,
                "Kategori": clean_value(row["Kategori"]),
                "Latitude": clean_value(row["Latitude"]),
                "Longitude": clean_value(row["Longitude"]),
                "KTA": None,
                "Klasifikasi": None,
                "Atraksi_Daya_Tarik": clean_value(
                    row["Atraksi/Daya Tarik"]
                ),
                "Catatan": clean_value(row["Catatan"]),
                "Sumber": clean_value(row["Sumber"]),
                "Dataset_Asal": "wisata_utama",
                "Koordinat_Alternatif": None,
            })

            continue

        if nama_asli.casefold() != target["Nama_Wisata"].casefold():
            target["Nama_Alternatif"] = add_source(
            target["Nama_Alternatif"],
            nama_asli
    )

        # Lengkapi informasi yang masih kosong.
        if not target["Kecamatan"] or pd.isna(target["Kecamatan"]):
            target["Kecamatan"] = clean_value(row["Kecamatan"])

        if not target["Desa_Lokasi"]:
            target["Desa_Lokasi"] = clean_value(row["Desa/Lokasi"])

        if not target["Kategori"]:
            target["Kategori"] = clean_value(row["Kategori"])

        if not target["Atraksi_Daya_Tarik"]:
            target["Atraksi_Daya_Tarik"] = clean_value(
                row["Atraksi/Daya Tarik"]
            )

        # Jika koordinat berbeda, simpan keduanya.
        lat_baru = clean_value(row["Latitude"])
        lon_baru = clean_value(row["Longitude"])

        if lat_baru is not None and lon_baru is not None:

            lat_lama = target["Latitude"]
            lon_lama = target["Longitude"]

            if lat_lama is None or lon_lama is None:
                target["Latitude"] = lat_baru
                target["Longitude"] = lon_baru

            elif (
                abs(float(lat_lama) - float(lat_baru)) > 0.000001
                or abs(float(lon_lama) - float(lon_baru)) > 0.000001
            ):
                target["Koordinat_Alternatif"] = (
                    f"wisata_utama: {lat_baru}, {lon_baru}; "
                    f"wisata_diperluas: {lat_lama}, {lon_lama}"
                )

        # Gabungkan catatan dan sumber.
        catatan_baru = clean_value(row["Catatan"])

        if catatan_baru:
            target["Catatan"] = add_source(
                target["Catatan"],
                catatan_baru
            )

        target["Sumber"] = add_source(
            target["Sumber"],
            clean_value(row["Sumber"])
        )

        target["Dataset_Asal"] = add_source(
            target["Dataset_Asal"],
            "wisata_utama"
        )

    # ==========================================
    # 3. MENYIMPAN DATASET HASIL PENGGABUNGAN
    # ==========================================

    hasil = pd.DataFrame(records)

    hasil = hasil.drop_duplicates(
        subset=["Nama_Wisata"],
        keep="first"
    )

    hasil = hasil.sort_values(
        by="Nama_Wisata"
    ).reset_index(drop=True)

    hasil.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    print("=" * 55)
    print("DATASET WISATA BERHASIL DIGABUNGKAN")
    print("=" * 55)
    print("Lokasi file:", OUTPUT_FILE)
    print("Jumlah objek wisata:", len(hasil))
    print("Jumlah kolom:", len(hasil.columns))
    print("\nDaftar kolom:")
    print(list(hasil.columns))
    print("\nContoh hasil:")
    print(hasil.head(10).to_string(index=False))


if __name__ == "__main__":
    main()