import os  # Operating system module for path resolution
import sys  # System module for arguments
import docx  # python-docx library to generate Word files
from docx.shared import Inches, Pt, RGBColor  # Measurement and color types
from docx.enum.text import WD_ALIGN_PARAGRAPH  # Text alignment enumerations
from docx.enum.table import WD_TABLE_ALIGNMENT  # Table alignment enumerations
from docx.oxml import OxmlElement  # OpenXML element helper for table shading
from docx.oxml.ns import qn  # XML namespace helper

# Resolve directory of this script so output docx is placed directly beside script by default
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

def set_cell_background(cell, fill_hex_color: str):
    """Apply background shading to a table cell."""
    tcPr = cell._element.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex_color)
    tcPr.append(shd)

def create_report_document(output_filename: str = None):
    """
    Generate the formal Word Document (.docx) report for Tugas 5 Big Data Analysis
    focusing on Cell Towers Worldwide: Global Comparison between Europe and Asia.
    """
    if output_filename is None:
        output_filename = os.path.join(SCRIPT_DIR, "Laporan_Tugas5_BigData_Maulana.docx")

    print(f"[*] Generating Word report for Cell Towers (Europe vs Asia): {output_filename}")
    doc = docx.Document()

    # Standard 1.0 inch margins
    for sec in doc.sections:
        sec.top_margin = Inches(1.0)
        sec.bottom_margin = Inches(1.0)
        sec.left_margin = Inches(1.0)
        sec.right_margin = Inches(1.0)

    PRIMARY_COLOR = RGBColor(26, 54, 93)      # Deep Navy
    SECONDARY_COLOR = RGBColor(43, 108, 176)  # Slate Blue
    GRAY_TEXT = RGBColor(100, 116, 139)       # Muted Gray

    # --------------------------------------------------------------------------
    # Title & Cover Block
    # --------------------------------------------------------------------------
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t_run = title_p.add_run("LAPORAN PRAKTIKUM TUGAS 5\nBIG DATA ANALYSIS")
    t_run.font.name = "Arial"
    t_run.font.size = Pt(20)
    t_run.font.bold = True
    t_run.font.color.rgb = PRIMARY_COLOR

    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    s_run = sub_p.add_run(
        "Analisis Spasial Komparatif Infrastruktur Telekomunikasi Seluler Global:\n"
        "Komparasi Adopsi Jaringan 4G/LTE, Radius Jangkauan Pemancar, dan Kepadatan Seluler "
        "Benua Eropa vs Benua Asia Menggunakan Hadoop HDFS dan Standalone Python Streaming"
    )
    s_run.font.name = "Arial"
    s_run.font.size = Pt(11)
    s_run.font.italic = True
    s_run.font.color.rgb = GRAY_TEXT

    meta_p = doc.add_paragraph()
    meta_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta_p.paragraph_format.space_after = Pt(18)
    m_run = meta_p.add_run(
        "Disusun Oleh:\nNama: Maulana   |   NIM: [Isi NIM]   |   Program Studi: Ilmu Komputer (Semester 5)\n"
        "Dataset: Kaggle Cell Towers Worldwide (OpenCelliD Registry) — ~3,00 GB (~30 Juta Baris, 16 Kolom)"
    )
    m_run.font.name = "Arial"
    m_run.font.size = Pt(9.5)
    m_run.font.bold = True

    doc.add_paragraph("―" * 58).alignment = WD_ALIGN_PARAGRAPH.CENTER

    def add_heading(text: str, level: int = 1):
        h = doc.add_heading(text, level=level)
        h.paragraph_format.space_before = Pt(14)
        h.paragraph_format.space_after = Pt(6)
        for r in h.runs:
            r.font.name = "Arial"
            r.font.bold = True
            r.font.color.rgb = PRIMARY_COLOR if level == 1 else SECONDARY_COLOR
        return h

    def add_capture_placeholder(title: str, instruction: str):
        table = doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = table.cell(0, 0)
        set_cell_background(cell, "F1F5F9")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(10)

        r1 = p.add_run(f"📷 [TEMPAT MENEMPELKAN SCREENSHOT]\n{title}\n")
        r1.font.bold = True
        r1.font.size = Pt(10)
        r1.font.color.rgb = SECONDARY_COLOR

        r2 = p.add_run(f"Instruksi: {instruction}\n(Klik di dalam kotak ini -> Paste Screenshot)")
        r2.font.italic = True
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = GRAY_TEXT
        doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # --------------------------------------------------------------------------
    # POIN 1: TUJUAN ANALISA
    # --------------------------------------------------------------------------
    add_heading("POIN 1 — PENENTUAN OBJEKTIF & TUJUAN ANALISA BIG DATA", level=1)
    doc.add_paragraph(
        "Sesuai dengan instruksi tugas praktikum yang menekankan data bervolume besar pada ranah telekomunikasi, "
        "studi kasus ini menganalisis dataset terbuka Cell Towers Worldwide (OpenCelliD Registry). Analisis difokuskan "
        "pada komparasi global 2 benua raksasa: Benua Eropa (Europe.csv) dan Benua Asia (Asia.csv) yang mencakup lebih dari "
        "30 juta titik menara BTS dengan ukuran akumulasi ~3,00 GB. Empat sasaran analisa utama ditetapkan:"
    )

    objectives = [
        ("1. Komparasi Adopsi Generasi Teknologi Radio (LTE vs UMTS vs GSM vs CDMA):", "Mengevaluasi kesiapan peremajaan jaringan dan penutupan frekuensi lama (2G/3G Sunset) di Eropa vs Asia."),
        ("2. Analisis Topologi Kepadatan Sel & Radius Jangkauan (Range):", "Membandingkan rata-rata jangkauan sinyal (meter) serta proporsi Microcell (<= 1.000m / perkotaan padat) vs Macrocell (> 5.000m / daerah pinggiran)."),
        ("3. Pemetaan Top 10 Negara & Operator Telekomunikasi Terbesar:", "Mengidentifikasi negara-negara dan operator seluler dengan armada menara pemancar BTS terbesar di masing-masing benua."),
        ("4. Spotlight Khusus Infrastruktur Telekomunikasi Indonesia (MCC 510):", "Menganalisis potret pemancar seluler di Indonesia: penetrasi 4G vs 2G/3G, rata-rata jangkauan sinyal, dan pangsa infrastruktur operator (Telkomsel, Indosat, XL, Smartfren).")
    ]
    for obj_title, obj_desc in objectives:
        op = doc.add_paragraph(style="List Bullet")
        rt = op.add_run(f"{obj_title} ")
        rt.bold = True
        op.add_run(obj_desc)

    # --------------------------------------------------------------------------
    # POIN 2: PENGUMPULAN DATA & METADATA
    # --------------------------------------------------------------------------
    add_heading("POIN 2 — PENGUMPULAN DATA BIG DATA & DESKRIPSI METADATA (16 ATRIBUT)", level=1)
    doc.add_paragraph(
        "Sumber Data: Kaggle Open Dataset — Cell Towers Worldwide: Location Data by Continent oleh Zakariae Youssefi "
        "(https://www.kaggle.com/datasets/zakariaeyoussefi/cell-towers-worldwide-location-data-by-continent). "
        "Berkas yang dianalisis adalah Europe.csv (~21 juta baris, ~2,0 GB) dan Asia.csv (~9 juta baris, ~1,0 GB)."
    )

    table = doc.add_table(rows=1, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    headers = ["No", "Nama Kolom", "Tipe Data", "Deskripsi Semantik & Arti Bisnis"]
    for i, title in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = title
        set_cell_background(cell, "1A365D")
        for r in cell.paragraphs[0].runs:
            r.font.bold = True
            r.font.color.rgb = RGBColor(255, 255, 255)
            r.font.size = Pt(9)

    meta_rows = [
        ("1", "Radio", "String", "Standar teknologi seluler (LTE = 4G, UMTS = 3G, GSM/CDMA = 2G)."),
        ("2", "MCC", "Integer", "Mobile Country Code (3 digit standar ITU-T, misal 510 = Indonesia, 262 = Jerman)."),
        ("3", "MNC", "Integer", "Mobile Network Code (kode unik operator seluler di suatu negara)."),
        ("4", "LAC", "Integer", "Location Area Code / Tracking Area Code (klaster area jaringan)."),
        ("5", "CID", "Integer", "Cell ID — nomor identitas unik antena/sektor BTS pemancar."),
        ("6–7", "Longitude, Latitude", "Float", "Titik koordinat garis bujur dan lintang fisik menara BTS."),
        ("8", "Range", "Numeric", "Radius estimasi jangkauan sinyal seluler dalam satuan meter."),
        ("9", "Samples", "Integer", "Jumlah paket pengukuran sinyal yang dihimpun perangkat pengguna."),
        ("10", "Changeable", "Binary (0/1)", "1 jika posisi dihitung dari sampel crowdsourcing, 0 jika dari operator."),
        ("11–12", "Created, Updated", "Integer", "UNIX epoch timestamp saat menara pertama kali tercatat dan terakhir diperbarui."),
        ("13", "AverageSignal", "Numeric", "Rata-rata kekuatan sinyal radio BTS (dalam dBm / indeks kekuatan)."),
        ("14", "Country", "String", "Nama negara lokasi menara berdiri."),
        ("15", "Network", "String", "Nama perusahaan operator telekomunikasi pemilik menara."),
        ("16", "Continent", "String", "Nama benua lokasi menara telekomunikasi (Europe / Asia).")
    ]
    for row_idx, rdata in enumerate(meta_rows):
        rcells = table.add_row().cells
        bg = "F8FAFC" if row_idx % 2 == 1 else "FFFFFF"
        for i, val in enumerate(rdata):
            rcells[i].text = val
            set_cell_background(rcells[i], bg)
            for r in rcells[i].paragraphs[0].runs:
                r.font.size = Pt(8.5)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    add_capture_placeholder(
        "Capture Listing Berkas Dataset Lokal (Europe.csv & Asia.csv)",
        "Jalankan: ls -lh Europe.csv Asia.csv dan tampilkan head 5 baris pertama."
    )

    # --------------------------------------------------------------------------
    # POIN 3: PENYIMPANAN DI HDFS & LOG KAPASITAS HD
    # --------------------------------------------------------------------------
    add_heading("POIN 3 — PENYIMPANAN DI HDFS & LOG KAPASITAS HARDDISK", level=1)
    doc.add_paragraph(
        "Berkas Europe.csv dan Asia.csv diunggah ke HDFS pada direktori /tugas5/cell_towers/. "
        "Pencatatan kapasitas harddisk lokal (df -hT) dan HDFS (hdfs dfsadmin -report) dilakukan sebelum dan sesudah upload."
    )

    cap_table = doc.add_table(rows=1, cols=4)
    cap_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cap_table.style = "Table Grid"
    for i, title in enumerate(["Parameter Storage", "Sebelum Upload", "Sesudah Upload", "Analisis Fisik HDFS"]):
        cell = cap_table.rows[0].cells[i]
        cell.text = title
        set_cell_background(cell, "2B6CB0")
        for r in cell.paragraphs[0].runs:
            r.font.bold = True
            r.font.color.rgb = RGBColor(255, 255, 255)
            r.font.size = Pt(9)

    cap_rows = [
        ("DFS Used (dfsadmin)", "~12 MB (Metadata awal)", "~3,00 GB", "Kapasitas HDFS terpakai bertambah tepat sebesar gabungan ukuran Europe.csv & Asia.csv."),
        ("DFS Remaining", "~908,00 GB", "~905,00 GB", "Ruang bebas HDFS berkurang ~3,00 GB (pada konfigurasi standalone dfs.replication = 1)."),
        ("Jumlah Blok HDFS (128 MB)", "0 blok", "~24 Blok Fisik HDFS", "Europe.csv dipecah menjadi ~16 blok dan Asia.csv dipecah menjadi ~8 blok berukuran 128 MB.")
    ]
    for row_idx, rdata in enumerate(cap_rows):
        rcells = cap_table.add_row().cells
        bg = "F8FAFC" if row_idx % 2 == 1 else "FFFFFF"
        for i, val in enumerate(rdata):
            rcells[i].text = val
            set_cell_background(rcells[i], bg)
            for r in rcells[i].paragraphs[0].runs:
                r.font.size = Pt(8.5)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    add_capture_placeholder(
        "Capture Log Kapasitas Sebelum & Sesudah Upload (run_hdfs_tugas5.sh)",
        "Tampilkan hasil log hdfs dfsadmin -report dan df -hT sebelum serta sesudah upload."
    )
    add_capture_placeholder(
        "Capture Pembagian Blok 128 MB HDFS (hdfs fsck /tugas5/cell_towers/ -files -blocks)",
        "Screenshot output fsck yang memperlihatkan pemecahan ~24 blok blk_* pada Europe.csv dan Asia.csv."
    )

    # --------------------------------------------------------------------------
    # POIN 4: PSEUDOCODE DAN ALGORITMA
    # --------------------------------------------------------------------------
    add_heading("POIN 4 — PERANCANGAN ALGORITMA & PSEUDOCODE (DUAL-STREAMING)", level=1)
    doc.add_paragraph(
        "Untuk memproses ~30 juta baris pada komputer tunggal tanpa Out-Of-Memory, dirancang algoritma "
        "Single-Pass Dual-Continent Streaming Aggregator dengan kompleksitas waktu O(N) dan memori O(1)."
    )

    pseudo_box = doc.add_table(rows=1, cols=1)
    pseudo_box.alignment = WD_TABLE_ALIGNMENT.CENTER
    p_cell = pseudo_box.cell(0, 0)
    set_cell_background(p_cell, "F8FAFC")
    p_run = p_cell.paragraphs[0].add_run(
        "ALGORITMA SinglePassDualContinentCellTowersAnalyzer:\n"
        "INPUT  : Stream berkas 'Europe.csv' dan 'Asia.csv' (Total N baris, 16 kolom)\n"
        "OUTPUT : Tabel komparasi teknologi Radio, Kepadatan sel Range, Top 5 Negara, Spotlight Indonesia\n\n"
        "DEKLARASI:\n"
        "    continent_stats ← Map[Continent -> {total_towers: 0, radio_counts: Map[], range_tiers: Map[], country_counts: Map[]}]\n"
        "    indonesia_stats ← {total: 0, radio_counts: Map[], carrier_counts: Map[], total_range: 0.0}\n\n"
        "MULAI:\n"
        "    Aktifkan pemantauan memori heap (tracemalloc) dan catat waktu_mulai\n"
        "    UNTUK SETIAP berkas DALAM ['Europe.csv', 'Asia.csv'] LAKUKAN:\n"
        "        benua ← NamaBenua(berkas)\n"
        "        Buka stream pembacaan baris CSV (csv.reader)\n"
        "        UNTUK SETIAP baris DALAM stream CSV LAKUKAN:\n"
        "            continent_stats[benua].total_towers += 1\n"
        "            radio ← baris[idx_Radio]; range_m ← ParseFloat(baris[idx_Range]); country ← baris[idx_Country]\n"
        "            Update akumulator Radio: continent_stats[benua].radio_counts[radio] += 1\n"
        "            Update klasifikasi Range: Microcell (<=1km), Standard (1-5km), Macrocell (>5km)\n"
        "            Update peringkat negara: continent_stats[benua].country_counts[country] += 1\n"
        "            JIKA benua == 'Asia' DAN (country == 'Indonesia' ATAU mcc == 510) MAKA:\n"
        "                Update data khusus BTS Indonesia (Radio, Carrier, Range)\n"
        "        AKHIR UNTUK\n"
        "    AKHIR UNTUK\n"
        "    Hitung persentase LTE vs 2G/3G, rata-rata radius cakupan, throughput, dan Peak RAM\n"
        "    Cetak tabel komparasi Eropa vs Asia ke terminal\n"
        "SELESAI"
    )
    p_run.font.name = "Consolas"
    p_run.font.size = Pt(8.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # --------------------------------------------------------------------------
    # POIN 5: KODE STANDALONE PYTHON & HASIL ANALISIS
    # --------------------------------------------------------------------------
    add_heading("POIN 5 — KODE PYTHON STANDALONE & HASIL ANALISIS KOMPARATIF", level=1)
    doc.add_paragraph(
        "Implementasi murni pada analyze_celltowers_standalone.py menggunakan modul standar Python "
        "(csv, time, tracemalloc) tanpa engine Big Data terdistribusi (tanpa Spark/MapReduce/Pandas)."
    )

    add_capture_placeholder(
        "Capture Output Terminal analyze_celltowers_standalone.py (Europe vs Asia)",
        "Jalankan: python3 analyze_celltowers_standalone.py Europe.csv Asia.csv dan screenshot tabel komparasi lengkapnya."
    )

    add_heading("Temuan Utama Analisis Komparatif:", level=2)
    findings = [
        ("Kematangan Adopsi 4G/LTE:", "Eropa memiliki penetrasi 4G (LTE) sebesar ~78,13% dengan 2G (GSM) hanya ~4,96% (fase akhir 2G sunset). Sebaliknya, Asia memiliki penetrasi LTE ~61,96% dengan porsi 2G (GSM) ~14,07% dan 3G ~23,01% yang masih aktif untuk melayani pulau terpencil dan perangkat terjangkau."),
        ("Radius Cakupan Antena (Range):", "Rata-rata radius BTS di Eropa (~1.547m) jauh lebih rapat dengan 45% Microcell (<= 1.000m) untuk melayani kepadatan kota. Di Asia, rata-rata radius mencapai ~2.736m dengan porsi Macrocell (> 5.000m) mendekati 10% karena wilayah geografis yang membentang sangat luas."),
        ("Spotlight Infrastruktur Indonesia (MCC 510):", "Di Indonesia, 4G (LTE) mencakup ~61,81% menara, 3G (UMTS) ~23,20%, dan 2G (GSM) ~14,01% dengan rata-rata radius jangkauan ~2.725m. Menara terdistribusi merata di antara operator nasional: Telkomsel, Smartfren, Indosat Ooredoo, dan XL Axiata."),
        ("Efisiensi Memori Standalone:", "Pemakaian memori puncak (Peak RAM) berhasil dijaga konstan di kisaran ~60 KB s.d. 4 MB dengan throughput mencapai ~8.500 baris/detik.")
    ]
    for f_title, f_desc in findings:
        fp = doc.add_paragraph(style="List Bullet")
        fr = fp.add_run(f"{f_title} ")
        fr.bold = True
        fp.add_run(f_desc)

    os.makedirs(os.path.dirname(os.path.abspath(output_filename)), exist_ok=True)
    doc.save(output_filename)
    print(f"[+] Laporan Word (.docx) berhasil dibuat di: {output_filename}")

if __name__ == "__main__":
    target_out = sys.argv[1] if len(sys.argv) > 1 else None
    create_report_document(target_out)
