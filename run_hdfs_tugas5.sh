#!/usr/bin/env bash
# ==============================================================================
# Script: run_hdfs_tugas5.sh
# Purpose: Automate HDFS storage & disk capacity logging for Tugas 5
# Dataset: Cell Towers Worldwide (Europe.csv & Asia.csv)
# Environment: Ubuntu on WSL2 (Single-Node / Pseudo-Distributed HDFS)
# ==============================================================================

set -eo pipefail  # Exit immediately if a command exits with a non-zero status

# Resolve script directory so it can be called from any path
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="${SCRIPT_DIR}/logs"
mkdir -p "${LOG_DIR}"

EUROPE_FILE="${SCRIPT_DIR}/Europe.csv"
ASIA_FILE="${SCRIPT_DIR}/Asia.csv"
HDFS_TARGET_DIR="/tugas5/cell_towers"

echo "======================================================================"
echo "  TUGAS 5: PENYIMPANAN DATASET CELL TOWERS DI HDFS & LOG KAPASITAS HD"
echo "  Komparasi 2 Benua: Benua Eropa (Europe.csv) & Benua Asia (Asia.csv)"
echo "======================================================================"

# ------------------------------------------------------------------------------
# 1. Check Hadoop Environment & Active Daemons
# ------------------------------------------------------------------------------
echo "[*] Step 1: Checking Hadoop environment variables & active Java processes..."

if [ -z "${HADOOP_HOME:-}" ]; then
    if [ -d "/usr/local/hadoop" ]; then
        export HADOOP_HOME="/usr/local/hadoop"
    elif [ -d "/opt/hadoop" ]; then
        export HADOOP_HOME="/opt/hadoop"
    else
        echo "[!] Error: HADOOP_HOME is not set and default paths were not found."
        exit 1
    fi
fi

export PATH="${HADOOP_HOME}/bin:${HADOOP_HOME}/sbin:${PATH}"

echo "    HADOOP_HOME : ${HADOOP_HOME}"
echo "    Java Daemons (jps):"
jps | sed 's/^/      /'

if ! jps | grep -q "NameNode"; then
    echo "[!] NameNode daemon is NOT running! Please start Hadoop with: start-dfs.sh"
    exit 1
fi
if ! jps | grep -q "DataNode"; then
    echo "[!] DataNode daemon is NOT running! Please start Hadoop with: start-dfs.sh"
    exit 1
fi

# ------------------------------------------------------------------------------
# 2. Check Local Dataset Files (Generate fallback if missing)
# ------------------------------------------------------------------------------
if [ ! -f "${EUROPE_FILE}" ] || [ ! -f "${ASIA_FILE}" ]; then
    echo "[*] File Europe.csv atau Asia.csv belum lengkap di ${SCRIPT_DIR}."
    echo "[*] Menjalankan prepare_dataset.py untuk menyiapkan file lokal..."
    python3 "${SCRIPT_DIR}/prepare_dataset.py" --sample-test
fi

echo "[+] Local dataset files ready:"
echo "    Europe: ${EUROPE_FILE} ($(du -h "${EUROPE_FILE}" | cut -f1))"
echo "    Asia  : ${ASIA_FILE} ($(du -h "${ASIA_FILE}" | cut -f1))"

# ------------------------------------------------------------------------------
# 3. Step 3A: Log Kapasitas Harddisk & HDFS SEBELUM Upload
# ------------------------------------------------------------------------------
LOG_BEFORE="${LOG_DIR}/01_kapasitas_sebelum_upload.log"
echo "[*] Step 2: Logging Disk & HDFS capacity BEFORE upload -> ${LOG_BEFORE}"

{
    echo "======================================================================"
    echo "LOG KAPASITAS HARDDISK & HDFS SEBELUM UPLOAD"
    echo "Dataset  : Cell Towers Worldwide (Europe.csv & Asia.csv)"
    echo "Timestamp: $(date '+%Y-%m-%d %H:%M:%S %Z')"
    echo "Hostname : $(hostname)"
    echo "======================================================================"
    echo ""
    echo "--- 1. KAPASITAS HARDDISK FISIK LOKAL (OS & WSL2 MOUNT) ---"
    df -hT
    echo ""
    echo "--- 2. RINGKASAN KAPASITAS HDFS (DFSADMIN REPORT) ---"
    hdfs dfsadmin -report
    echo ""
    echo "--- 3. PENGGUNAAN RUANG ROOT HDFS (HDFS DFS -DF -H) ---"
    hdfs dfs -df -h /
    echo ""
} > "${LOG_BEFORE}"

echo "[+] Log sebelum upload berhasil disimpan ke: ${LOG_BEFORE}"

# ------------------------------------------------------------------------------
# 4. Upload Datasets ke HDFS (Menggunakan CD ke direktori agar aman dari spasi)
# ------------------------------------------------------------------------------
echo "[*] Step 3: Preparing HDFS directory ${HDFS_TARGET_DIR}..."
hdfs dfs -mkdir -p "${HDFS_TARGET_DIR}"

echo "[*] Uploading Europe.csv & Asia.csv to HDFS..."
START_TIME=$(date +%s)

# Masuk ke direktori SCRIPT_DIR agar hdfs dfs -put membaca nama file relatif tanpa terganggu spasi path Windows
(
    cd "${SCRIPT_DIR}"
    hdfs dfs -put -f "Europe.csv" "${HDFS_TARGET_DIR}/Europe.csv"
    hdfs dfs -put -f "Asia.csv" "${HDFS_TARGET_DIR}/Asia.csv"
)

END_TIME=$(date +%s)
UPLOAD_DURATION=$((END_TIME - START_TIME))
echo "[+] Upload completed in ${UPLOAD_DURATION} seconds."

# ------------------------------------------------------------------------------
# 5. Step 3B: Log Kapasitas Harddisk & HDFS SESUDAH Upload
# ------------------------------------------------------------------------------
LOG_AFTER="${LOG_DIR}/02_kapasitas_sesudah_upload.log"
echo "[*] Step 4: Logging Disk & HDFS capacity AFTER upload -> ${LOG_AFTER}"

{
    echo "======================================================================"
    echo "LOG KAPASITAS HARDDISK & HDFS SESUDAH UPLOAD"
    echo "Timestamp      : $(date '+%Y-%m-%d %H:%M:%S %Z')"
    echo "Upload Duration: ${UPLOAD_DURATION} seconds"
    echo "Target HDFS Dir: ${HDFS_TARGET_DIR}"
    echo "======================================================================"
    echo ""
    echo "--- 1. KAPASITAS HARDDISK FISIK LOKAL (OS & WSL2 MOUNT) ---"
    df -hT
    echo ""
    echo "--- 2. RINGKASAN KAPASITAS HDFS (DFSADMIN REPORT) ---"
    hdfs dfsadmin -report
    echo ""
    echo "--- 3. PENGGUNAAN RUANG ROOT HDFS (HDFS DFS -DF -H) ---"
    hdfs dfs -df -h /
    echo ""
    echo "--- 4. UKURAN LOGIS FILE DI HDFS (HDFS DFS -DU -H) ---"
    hdfs dfs -du -h "${HDFS_TARGET_DIR}"
    echo ""
    echo "--- 5. LISTING FILE HDFS BESERTA REPLIKASI DAN PERMISSIONS ---"
    hdfs dfs -ls -h "${HDFS_TARGET_DIR}"
    echo ""
} > "${LOG_AFTER}"

echo "[+] Log sesudah upload berhasil disimpan ke: ${LOG_AFTER}"

# ------------------------------------------------------------------------------
# 6. Step 3C: Verifikasi Integritas & Sebaran Blok HDFS (128 MB Block Splitting)
# ------------------------------------------------------------------------------
LOG_FSCK="${LOG_DIR}/03_hdfs_fsck_blocks.log"
echo "[*] Step 5: Checking HDFS block fragmentation & physical locations -> ${LOG_FSCK}"

{
    echo "======================================================================"
    echo "HDFS FSCK HEALTH & BLOCK METADATA REPORT"
    echo "Directory Analyzed: ${HDFS_TARGET_DIR}"
    echo "Timestamp         : $(date '+%Y-%m-%d %H:%M:%S %Z')"
    echo "======================================================================"
    echo ""
    echo "--- A. PEMBAGIAN BLOK 128 MB UNTUK EUROPE.CSV ---"
    hdfs fsck "${HDFS_TARGET_DIR}/Europe.csv" -files -blocks -locations
    echo ""
    echo "--- B. PEMBAGIAN BLOK 128 MB UNTUK ASIA.CSV ---"
    hdfs fsck "${HDFS_TARGET_DIR}/Asia.csv" -files -blocks -locations
    echo ""
} > "${LOG_FSCK}"

echo "[+] Log pembagian blok berhasil disimpan ke: ${LOG_FSCK}"
echo ""
echo "======================================================================"
echo "  PROSES HDFS TUGAS 5 (CELL TOWERS EUROPE VS ASIA) SELESAI!"
echo "  Semua file log siap disematkan ke dalam laporan Word:"
echo "  - ${LOG_BEFORE}"
echo "  - ${LOG_AFTER}"
echo "  - ${LOG_FSCK}"
echo "======================================================================"
