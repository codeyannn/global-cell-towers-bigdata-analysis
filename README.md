# 📡 Tugas 5: Big Data Analysis — Cell Towers Worldwide (Europe vs Asia)

Repository ini berisi implementasi lengkap untuk **Tugas 5 Praktikum Big Data Analysis** (Program Studi Ilmu Komputer, Semester 5). Tugas ini berfokus pada **Komparasi Global Infrastruktur Menara Seluler Benua Eropa vs Benua Asia** menggunakan **Hadoop HDFS** untuk penyimpanan terdistribusi dan **Standalone Python Streaming** untuk komputasi analitik tanpa memicu *Out-Of-Memory (OOM)*.

---

## 🎯 4 Objektif / Tujuan Analisa (Poin 1)

1. **Komparasi Kematangan Teknologi Jaringan (`Radio`):** Mengukur adopsi 4G (`LTE`) vs teknologi lama 3G (`UMTS`) dan 2G (`GSM`) di Eropa vs Asia untuk evaluasi kesiapan *2G/3G Network Sunset*.
2. **Kepadatan Sel & Radius Sinyal Antena (`Range`):** Mengklasifikasikan menara ke dalam *Microcell* ($\le 1.000\text{ m}$ / perkotaan padat) vs *Standard* ($1.000\text{--}5.000\text{ m}$) vs *Macrocell* ($> 5.000\text{ m}$ / jangkauan luas antarkota).
3. **Peta Top Negara & Operator Terbesar:** Memetakan 5 negara dan provider seluler dengan menara pemancar terbanyak di masing-masing benua.
4. **Spotlight Infrastruktur Indonesia (MCC 510):** Potret mendalam penetrasi 4G di Indonesia, rata-rata radius menara (~2.725 m), dan pembagian infrastruktur operator nasional (Telkomsel, Indosat Ooredoo, XL Axiata, Smartfren).

---

## 📂 Struktur Berkas Repository

```
Tugas5_BigData_Analysis/
├── .gitignore                          # Mencegah commit file CSV > 100 MB ke GitHub
├── .gitattributes                     # Memaksa line-ending LF (Linux) untuk skrip *.sh
├── requirements.txt                   # Dependensi pustaka Python (python-docx)
├── README.md                          # Panduan praktikum dan penggunaan skrip ini
├── prepare_dataset.py                 # Skrip penyiap metadata & generator dataset uji
├── run_hdfs_tugas5.sh                 # Skrip Bash otomasi upload HDFS & log kapasitas di WSL2
├── analyze_celltowers_standalone.py   # Program analitik Python Standalone O(1) RAM
├── generate_laporan_docx.py           # Generator berkas laporan Microsoft Word (.docx)
├── Draft_Laporan_Tugas5.md            # Draf laporan lengkap BAB I s.d. BAB VI + checklist
├── Laporan_Tugas5_BigData_Maulana.docx # Berkas laporan Word formal siap tempel screenshot
├── metadata_summary.json              # Kamus metadata & checksum MD5
└── logs/                              # Tempat penyimpanan file output log terminal
    ├── 01_kapasitas_sebelum_upload.log
    ├── 02_kapasitas_sesudah_upload.log
    ├── 03_hdfs_fsck_blocks.log
    ├── 04_hasil_analisis_standalone.txt
    └── 04_metrics.json
```

> **Catatan:** Berkas dataset mentah `Europe.csv` dan `Asia.csv` **diabaikan oleh Git** (`.gitignore`) karena ukurannya yang mencapai gigabyte (melebihi batas maksimal 100 MB per file di GitHub).

---

## 🚀 Panduan Eksekusi Langkah Demi Langkah (Untuk Teman Kelompok)

### 1. Prasyarat Lingkungan
- **Sistem Operasi:** Windows 11 dengan **WSL2 Ubuntu** (sudah terinstal Java 11/17 dan Apache Hadoop).
- **Python:** Versi 3.8 ke atas.
- Install dependensi Python:
  ```bash
  pip install -r requirements.txt
  ```

---

### 2. Penyiapan Dataset (`Europe.csv` & `Asia.csv`)

Teman kelompok memiliki 2 opsi:

* **Opsi A (Menggunakan Data Asli Kaggle):**
  1. Unduh dataset dari [Kaggle Cell Towers Worldwide](https://www.kaggle.com/datasets/zakariaeyoussefi/cell-towers-worldwide-location-data-by-continent).
  2. Ekstrak dan letakkan file `Europe.csv` dan `Asia.csv` langsung di dalam folder ini.
  3. Perbarui metadata ringkasan:
     ```bash
     python3 prepare_dataset.py --inspect
     ```

* **Opsi B (Generate Data Pengujian Otomatis Tanpa Kuota Download):**
  Jalankan skrip untuk membuat file simulasi 16 kolom dengan parameter distribusi riil Eropa & Asia:
  ```bash
  # Untuk pengujian cepat (sample 20 MB):
  python3 prepare_dataset.py --sample-test

  # ATAU untuk ukuran Big Data penuh (1.5 GB Europe & 1.0 GB Asia):
  python3 prepare_dataset.py --size-europe-gb 1.5 --size-asia-gb 1.0
  ```

---

### 3. Eksekusi HDFS & Pencatatan Log Kapasitas Harddisk (Poin 3)

Jalankan skrip otomasi Bash di dalam terminal **Ubuntu WSL2**:
```bash
chmod +x run_hdfs_tugas5.sh
./run_hdfs_tugas5.sh
```

**Hasil yang didapatkan di folder `logs/`:**
- `01_kapasitas_sebelum_upload.log`: Catatan `df -hT` dan `hdfs dfsadmin -report` sebelum upload.
- `02_kapasitas_sesudah_upload.log`: Catatan pergeseran kapasitas HDFS sesudah upload (~3 GB).
- `03_hdfs_fsck_blocks.log`: Laporan pemecahan ~24 blok HDFS berukuran 128 MB (`blk_*`).

---

### 4. Menjalankan Analisis Python Standalone (Poin 5)

Jalankan program streaming komparatif:
```bash
python3 analyze_celltowers_standalone.py Europe.csv Asia.csv
```

**Karakteristik Komputasi:**
- **Kompleksitas Waktu:** $O(N)$ (Single-pass streaming).
- **Kompleksitas Memori:** $O(1)$ (Peak RAM konstan di bawah **5 MB** menggunakan `tracemalloc`).
- Output tabel komparasi akan otomatis tercetak di layar terminal dan tersimpan di `logs/04_hasil_analisis_standalone.txt`.

---

### 5. Pembuatan Laporan Microsoft Word (`.docx`)

Jika ingin men-generate ulang dokumen Word terbaru:
```bash
python3 generate_laporan_docx.py
```
Buka file `Laporan_Tugas5_BigData_Maulana.docx`, tempelkan hasil screenshot terminal ke dalam kotak berlabel `📷 [TEMPAT MENEMPELKAN SCREENSHOT]`, sesuaikan nama kelompok dan NIM, lalu ekspor ke format PDF.

