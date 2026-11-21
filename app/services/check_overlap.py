
from difflib import SequenceMatcher
import re

from load_dataset import load_datasets


def normalize_name(name):
    """Membersihkan format penulisan nama."""

    if not isinstance(name, str):
        return ""

    name = name.lower()

    # Menyatukan singkatan seperti I.L. menjadi IL
    name = re.sub(r"(?<=[a-z])\.(?=[a-z])", "", name)

    # Menghapus tanda baca
    name = re.sub(r"[^a-z0-9]+", " ", name)

    return " ".join(name.split())


def calculate_similarity(name_a, name_b):
    """Menghitung kemiripan karakter dan kesamaan kata."""

    normalized_a = normalize_name(name_a)
    normalized_b = normalize_name(name_b)

    tokens_a = set(normalized_a.split())
    tokens_b = set(normalized_b.split())

    shared_tokens = tokens_a.intersection(tokens_b)
    union_tokens = tokens_a.union(tokens_b)

    if union_tokens:
        token_score = len(shared_tokens) / len(union_tokens)
    else:
        token_score = 0

    character_score = SequenceMatcher(
        None,
        normalized_a,
        normalized_b
    ).ratio()

    # Memeriksa apakah seluruh kata dari nama pendek
    # terdapat dalam nama yang lebih panjang
    subset_match = (
        tokens_a.issubset(tokens_b)
        or tokens_b.issubset(tokens_a)
    )

    return (
        character_score,
        token_score,
        len(shared_tokens),
        subset_match
    )


def compare_pair(name_a, df_a, col_a, name_b, df_b, col_b):
    """Membandingkan nama wisata dari dua dataset."""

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

    exact_lookup = {}

    for original_b in names_b:
        key = normalize_name(original_b)
        exact_lookup.setdefault(key, []).append(original_b)

    exact_matches = []
    possible_matches = []

    for original_a in names_a:

        normalized_a = normalize_name(original_a)

        # Memeriksa nama yang sama setelah normalisasi
        if normalized_a in exact_lookup:
            for original_b in exact_lookup[normalized_a]:
                exact_matches.append(
                    (original_a, original_b)
                )
            continue

        # Memeriksa kandidat nama yang mirip
        for original_b in names_b:

            (
                character_score,
                token_score,
                shared_tokens,
                subset_match
            ) = calculate_similarity(original_a, original_b)

            if shared_tokens >= 2 and (
                character_score >= 0.80
                or token_score >= 0.50
                or subset_match
            ):
                possible_matches.append(
                    (
                        original_a,
                        original_b,
                        character_score,
                        token_score,
                        shared_tokens
                    )
                )

    possible_matches.sort(
        key=lambda item: (item[3], item[2]),
        reverse=True
    )

    print("\n" + "=" * 75)
    print(f"PERBANDINGAN: {name_a} vs {name_b}")

    print("\n1. NAMA SAMA SETELAH NORMALISASI:")

    if exact_matches:
        for nama_a, nama_b in exact_matches:
            print(f"- {nama_a} <-> {nama_b}")

        print(f"Total: {len(exact_matches)}")
    else:
        print("Tidak ditemukan.")

    print("\n2. KANDIDAT NAMA MIRIP:")

    if possible_matches:
        for nama_a, nama_b, char_score, token_score, shared in possible_matches:

            print(f"\n- {nama_a} <-> {nama_b}")
            print(
                f"  Kemiripan karakter: {char_score * 100:.2f}%"
            )
            print(
                f"  Kesamaan kata: {token_score * 100:.2f}%"
            )
            print(
                f"  Jumlah kata yang sama: {shared}"
            )

        print(f"\nTotal kandidat: {len(possible_matches)}")

    else:
        print("Tidak ditemukan kandidat.")


if __name__ == "__main__":

    datasets = load_datasets()

    compare_pair(
        "Wisata Utama",
        datasets["wisata_utama"],
        "Nama Objek Wisata",
        "Wisata Diperluas",
        datasets["wisata_diperluas"],
        "Nama_Wisata"
    )

    compare_pair(
        "Wisata Utama",
        datasets["wisata_utama"],
        "Nama Objek Wisata",
        "Wisata 18 Lokasi",
        datasets["wisata_18_lokasi"],
        "Nama_Wisata"
    )

    compare_pair(
        "Wisata Diperluas",
        datasets["wisata_diperluas"],
        "Nama_Wisata",
        "Wisata 18 Lokasi",
        datasets["wisata_18_lokasi"],
        "Nama_Wisata"
    )
