import re
from pathlib import Path

import pandas as pd


# Kata umum yang tidak digunakan untuk mencari data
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


def rank_dataset_rows(df, query_tokens, limit=5):
    """Mencari baris dataset berdasarkan relevansi kata."""

    if not query_tokens:
        return []

    results = []

    name_columns = [
        "Nama_Wisata",
        "Nama Objek Wisata",
        "Nama Hotel",
        "Nama_Alternatif"
    ]

    for position, (_, row) in enumerate(df.iterrows()):

        name_score = 0
        general_score = 0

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
            for value in row.tolist()
            if pd.notna(value)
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

    # Prioritaskan kecocokan nama tertinggi
    highest_name_score = max(
        item[0] for item in results
    )

    results = [
        item for item in results
        if item[0] == highest_name_score
    ]

    # Urutkan berdasarkan kecocokan informasi
    results.sort(
        key=lambda item: (-item[1], item[2])
    )

    return [
        item[3] for item in results[:limit]
    ]


def format_record(row):
    """Mengubah satu baris dataset menjadi teks."""

    information = []

    ignored_columns = {
        "No", "FID", "OBJECTID"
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



def build_knowledge_context(
    question,
    category,
    limit_per_dataset=10
):
    base_dir = Path(__file__).resolve().parents[2]
    data_dir = base_dir / "data"

    from app.services.load_dataset import load_datasets

    datasets = load_datasets()
    detected_location = detect_location(question, datasets)

    if category == "wisata":
        dataset_file = data_dir / "wisata_gabungan.csv"
    elif category == "penginapan":
        dataset_file = data_dir / "penginapan_bersih.csv"
    else:
        raise ValueError("Kategori tidak valid.")

    if not dataset_file.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {dataset_file}"
        )

    df = pd.read_csv(dataset_file, encoding="utf-8-sig")

    if detected_location and "Kecamatan" in df.columns:
        filtered_df = filter_by_location(df, detected_location)
        matched_rows = filtered_df.to_dict("records")
    else:
        query_tokens = get_query_tokens(question)
        matched_rows = rank_dataset_rows(
            df=df,
            query_tokens=query_tokens,
            search_columns=list(df.columns),
            limit=limit_per_dataset
        )

    context_parts = []
    source_names = []

    for row in matched_rows:
        if isinstance(row, dict):
            row = pd.Series(row)

        context_parts.append(format_record(row))

        if "Sumber" in row.index and pd.notna(row["Sumber"]):
            source = str(row["Sumber"])
            if source not in source_names:
                source_names.append(source)

    if context_parts:
        context = (
            "INFORMASI ACUAN DARI DATASET PENELITIAN:\n"
            f"Kategori: {category}\n"
            + "\n".join(context_parts)
        )
    else:
        context = (
            "Tidak ditemukan informasi yang cocok "
            "dengan pertanyaan pada dataset penelitian."
        )

    return {
        "context": context,
        "matched_records": len(matched_rows),
        "sources": source_names,
        "has_match": len(matched_rows) > 0,
        "detected_location": detected_location
    }
