TOBA-HALBENCH — DATASET BERSIH UNTUK KNOWLEDGE BASE DAN EVALUASI
===================================================================

ISI PAKET
---------
1. knowledge_base_wisata.csv
   - 72 record dari dataset_lokasi_wisata_GABUNGAN_FINAL.csv.
   - Satu baris per Canonical_Name (72 nama unik pada master ini).
   - Isian kosong dan literal "nan"/"None" dibersihkan menjadi kosong.
   - Tidak mengarang kecamatan, desa, koordinat, atraksi, atau deskripsi.
   - KB_ID WIS-xxx adalah ID teknis baru untuk pelacakan, bukan ID sumber.

2. knowledge_base_penginapan.csv
   - 68 record dengan Record_Type = Accommodation_Master dari dataset_penginapan_GABUNGAN_FINAL.csv.
   - Baris Labersa supplementary dan QA tidak dicampur ke tabel master akomodasi.
   - KB_ID HOT-xxx adalah ID teknis baru untuk pelacakan, bukan ID sumber.
   - Harga, kelas, rating, alamat, kecamatan dan sumber dipertahankan sebagaimana tersedia.

3. ground_truth_evaluasi.csv
   - 207 pertanyaan dari ground_truth_TOBA_HALBENCH_GABUNGAN.csv.
   - Disiapkan khusus untuk evaluasi; jangan otomatis diberikan sebagai konteks RAG saat pengujian yang sama.
   - Kolom Status_Verifikasi menandai sitasi kosong/placeholder dan jawaban harga yang belum final.

4. labersa_data_pendukung.csv
   - 54 baris data pendukung Labersa (profil/fasilitas, karyawan F&B, tipe kamar, okupansi, sumber).
   - Empat baris Hotel_Ground_Truth_QA tidak dimasukkan di sini karena sudah tercakup di ground_truth_evaluasi.csv.
   - Beberapa nilai antar-sumber berkonflik; pertahankan sebagai data pendukung dengan catatan, jangan diringkas menjadi satu fakta tanpa verifikasi.

5. wisata_pendukung_pantai_lumban_bulbul.csv
   - Satu record rinci dari sumber artikel/PDF; banyak atribut deskriptif dan penelitian.
   - Disimpan terpisah agar klaim/persepsi penelitian tidak tercampur dengan atribut umum seluruh objek.

6. kandidat_duplikat_wisata_verifikasi_manual.csv
   - 26 pasangan kandidat duplikat.
   - Tidak ada penggabungan otomatis; perlu verifikasi manusia.

7. penginapan_luar_kabupaten_toba_parapat_simalungun.csv
   - 36 baris dari file Parapat/Simalungun.
   - Dipisahkan dari KB utama karena data tersebut berlokasi di Kabupaten Simalungun, bukan Kabupaten Toba.

8. catatan_kualitas_dan_verifikasi.csv
   - Daftar record yang punya field penting kosong atau catatan perlu verifikasi.

9. inventaris_semua_sumber.csv
   - Daftar semua CSV dan Excel dalam ZIP asli, termasuk jumlah baris/kolom atau sheet.

PRINSIP PEMBERSIHAN
-------------------
- File sumber asli tidak diubah.
- Tidak ada fakta kosong yang diisi dengan tebakan.
- Literal "nan", "None", "null" yang merupakan penanda kosong dinormalisasi menjadi sel kosong.
- Teks sumber, referensi, dan catatan dipertahankan.
- Tidak dilakukan deduplikasi otomatis selain pemisahan tipe record yang memang sudah diberi Record_Type di master penginapan.
- Data luar wilayah Kabupaten Toba dipisahkan dari KB utama.
- Kandidat duplikat wisata tetap menunggu verifikasi manual.

TEMUAN UTAMA
------------
- Wisata master: 72 record; 69 memiliki kecamatan; 32 memiliki koordinat lengkap.
- Penginapan master: 68 record; 66 memiliki kecamatan; 58 memiliki alamat; hanya 1 memiliki koordinat lengkap.
- Ground Truth: 207 pertanyaan; 5 baris tidak memiliki sumber, dan GT-0004 masih memuat placeholder sumber serta jawaban harga belum final.
- Master penginapan gabungan terdiri dari 68 Accommodation_Master, 54 baris supplement, dan 4 baris QA Labersa.
- File kandidat duplikat wisata berisi 26 pasangan dan tidak digabung otomatis.

REKOMENDASI PENGGUNAAN
----------------------
Untuk RAG tahap awal:
- Gunakan knowledge_base_wisata.csv dan knowledge_base_penginapan.csv sebagai koleksi pengetahuan.
- Gunakan ground_truth_evaluasi.csv hanya untuk evaluasi setelah model menjawab.
- Jangan memasukkan CSV Ground Truth ke retriever pada pengujian yang sama, karena dapat menyebabkan kebocoran jawaban.
- Masukkan labersa_data_pendukung.csv atau wisata_pendukung_pantai_lumban_bulbul.csv secara selektif setelah menilai relevansi dan konflik sumber.
- Tampilkan catatan "informasi belum tersedia" bila suatu atribut kosong; jangan mendorong model menebak.

PENTING
-------
Ini adalah paket preprocessing awal yang menjaga jejak sumber. Ini belum merupakan fine-tuning model.
Untuk proyek saat ini, RAG/Knowledge Base lokal adalah jalur awal yang disarankan. Fine-tuning dapat dipertimbangkan sebagai eksperimen terpisah setelah dataset instruksi (pertanyaan-jawaban) dirapikan dan metode penelitian dipastikan.
