import os  # Operating system interactions, directory traversal, and path handling
import sys  # System module for CLI arguments and status reporting
import csv  # Standard CSV reader for streaming line-by-line low memory parsing
import time  # Time module to profile execution latency and throughput
import json  # JSON module to serialize comparative analytical metrics
import tracemalloc  # Python memory profiling tool to measure peak RAM allocations
from collections import defaultdict  # Dictionary with default values for online counters

# Resolve directory of this script so logs and files are placed correctly relative to script location
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

def format_bytes(bytes_count: int) -> str:
    """Format raw byte counts into human-readable metric units (KB, MB, GB)."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if bytes_count < 1024.0:
            return f"{bytes_count:.2f} {unit}"
        bytes_count /= 1024.0
    return f"{bytes_count:.2f} PB"

def safe_float(val: str, default: float = 0.0) -> float:
    """Safely parse a string into float, falling back to default if empty or invalid."""
    try:
        return float(val) if val else default
    except ValueError:
        return default

def safe_int(val: str, default: int = 0) -> int:
    """Safely parse a string into integer, falling back to default if empty or invalid."""
    try:
        return int(float(val)) if val else default
    except ValueError:
        return default

def analyze_continent_stream(file_path: str, continent_name: str) -> dict:
    """
    Stream a single continent CSV file row-by-row in O(1) space complexity.
    Returns accumulated statistical metrics for technology, range, country, and carrier.
    """
    print(f"[*] Starting single-pass streaming ingestion: {continent_name} ({file_path})...")
    start_time = time.time()
    
    total_rows = 0
    total_range_m = 0.0
    total_samples = 0
    total_signal = 0.0
    signal_count = 0
    
    # 1. Radio technology counters (LTE, UMTS, GSM, CDMA)
    radio_counts = defaultdict(int)
    
    # 2. Coverage range tier classification
    range_tiers = {
        "microcell_le_1km": 0,
        "standard_1km_to_5km": 0,
        "macrocell_gt_5km": 0
    }
    
    # 3. Country and Carrier (Network) counters
    country_counts = defaultdict(int)
    carrier_counts = defaultdict(int)
    
    # Indonesia specific counters if processing Asia
    indonesia_stats = {
        "total_towers": 0,
        "radio_counts": defaultdict(int),
        "carrier_counts": defaultdict(int),
        "total_range_m": 0.0
    }

    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        reader = csv.reader(f)
        header = next(reader)
        
        # Map column positions once before loop
        col_map = {name.strip(): idx for idx, name in enumerate(header)}
        idx_radio = col_map.get("Radio", 0)
        idx_mcc = col_map.get("MCC", 1)
        idx_range = col_map.get("Range", 7)
        idx_samples = col_map.get("Samples", 8)
        idx_signal = col_map.get("AverageSignal", 12)
        idx_country = col_map.get("Country", 13)
        idx_network = col_map.get("Network", 14)
        
        for row in reader:
            if len(row) < 14:
                continue
                
            total_rows += 1
            
            radio = row[idx_radio].strip().upper() or "UNKNOWN"
            range_m = safe_float(row[idx_range], 0.0)
            samples = safe_int(row[idx_samples], 0)
            signal = safe_float(row[idx_signal], 0.0)
            country = row[idx_country].strip() or "Unknown"
            network = row[idx_network].strip() or "Unknown"
            mcc = safe_int(row[idx_mcc], 0)
            
            # Update Radio technology
            radio_counts[radio] += 1
            
            # Update Range tiers
            total_range_m += range_m
            if range_m <= 1000.0:
                range_tiers["microcell_le_1km"] += 1
            elif range_m <= 5000.0:
                range_tiers["standard_1km_to_5km"] += 1
            else:
                range_tiers["macrocell_gt_5km"] += 1
                
            # Update Samples & Signal
            total_samples += samples
            if signal != 0.0:
                total_signal += signal
                signal_count += 1
                
            # Update Country & Carrier
            country_counts[country] += 1
            carrier_counts[f"{network} ({country})"] += 1
            
            # Check Indonesia spotlight (Country name or MCC 510)
            if continent_name == "Asia" and (country.lower() == "indonesia" or mcc == 510):
                indonesia_stats["total_towers"] += 1
                indonesia_stats["radio_counts"][radio] += 1
                indonesia_stats["carrier_counts"][network] += 1
                indonesia_stats["total_range_m"] += range_m
                
            if total_rows % 500000 == 0:
                elapsed = time.time() - start_time
                print(f"    -> {continent_name}: {total_rows:,} rows processed | Elapsed: {elapsed:.1f}s")

    elapsed_time = time.time() - start_time
    avg_range = (total_range_m / total_rows) if total_rows > 0 else 0.0
    avg_samples = (total_samples / total_rows) if total_rows > 0 else 0.0
    avg_signal = (total_signal / signal_count) if signal_count > 0 else 0.0
    
    return {
        "continent": continent_name,
        "total_rows": total_rows,
        "elapsed_seconds": round(elapsed_time, 2),
        "throughput_rows_sec": round(total_rows / elapsed_time, 2) if elapsed_time > 0 else 0,
        "avg_range_meters": round(avg_range, 2),
        "avg_samples": round(avg_samples, 2),
        "avg_signal_dbm": round(avg_signal, 2),
        "radio_counts": dict(radio_counts),
        "range_tiers": range_tiers,
        "top_countries": sorted(country_counts.items(), key=lambda x: x[1], reverse=True)[:10],
        "top_carriers": sorted(carrier_counts.items(), key=lambda x: x[1], reverse=True)[:10],
        "indonesia_stats": {
            "total_towers": indonesia_stats["total_towers"],
            "radio_counts": dict(indonesia_stats["radio_counts"]),
            "top_carriers": sorted(indonesia_stats["carrier_counts"].items(), key=lambda x: x[1], reverse=True)[:5],
            "avg_range_m": round((indonesia_stats["total_range_m"] / indonesia_stats["total_towers"]), 2) if indonesia_stats["total_towers"] > 0 else 0
        } if continent_name == "Asia" else None
    }

def run_comparative_analysis(europe_csv: str, asia_csv: str):
    """Execute streaming comparative analysis between Europe and Asia."""
    print("=" * 82)
    print("  STANDALONE PYTHON CELL TOWERS COMPARATIVE ANALYZER (EUROPE VS ASIA)")
    print("  No Big Data Engines (Spark / MapReduce / Pandas) - Pure Python Streaming")
    print("=" * 82)
    
    tracemalloc.start()
    overall_start = time.time()
    
    europe_res = analyze_continent_stream(europe_csv, "Europe")
    asia_res = analyze_continent_stream(asia_csv, "Asia")
    
    overall_time = time.time() - overall_start
    current_ram, peak_ram = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    total_combined_rows = europe_res["total_rows"] + asia_res["total_rows"]
    combined_throughput = total_combined_rows / overall_time if overall_time > 0 else 0
    
    # Display formatted comparative terminal report
    lines = []
    def log(msg: str = ""):
        print(msg)
        lines.append(msg)
        
    log("\n" + "=" * 82)
    log("  HASIL ANALISIS KOMPARASI GLOBAL: BENUA EROPA VS BENUA ASIA")
    log("=" * 82)
    log(f"Total Menara Dianalisis : {total_combined_rows:,} BTS (Eropa: {europe_res['total_rows']:,} | Asia: {asia_res['total_rows']:,})")
    log(f"Durasi Komputasi Total  : {overall_time:.2f} detik")
    log(f"Throughput Pemrosesan   : {combined_throughput:,.0f} baris/detik")
    log(f"Penggunaan Memori (RAM) : Current: {format_bytes(current_ram)} | Peak: {format_bytes(peak_ram)}")
    log("-" * 82)
    
    log("\n[1] KOMPARASI ADOPSI TEKNOLOGI SELULER (RADIO: 4G LTE VS 3G/2G)")
    log(f"{'Teknologi':<12} | {'Eropa (Menara)':<18} | {'Eropa (%)':<12} | {'Asia (Menara)':<18} | {'Asia (%)':<10}")
    log("-" * 82)
    all_radios = sorted(set(list(europe_res["radio_counts"].keys()) + list(asia_res["radio_counts"].keys())))
    for r in all_radios:
        eu_cnt = europe_res["radio_counts"].get(r, 0)
        as_cnt = asia_res["radio_counts"].get(r, 0)
        eu_pct = (eu_cnt / europe_res["total_rows"] * 100) if europe_res["total_rows"] > 0 else 0
        as_pct = (as_cnt / asia_res["total_rows"] * 100) if asia_res["total_rows"] > 0 else 0
        log(f"{r:<12} | {eu_cnt:<18,} | {eu_pct:<11.2f}% | {as_cnt:<18,} | {as_pct:<9.2f}%")
    log("-" * 82)
    
    log("\n[2] KOMPARASI RADIUS CAKUPAN PEMANCAR (RANGE) & KEPADATAN SEL")
    log(f"Rata-rata Radius Jangkauan : Eropa = {europe_res['avg_range_meters']:,} meter | Asia = {asia_res['avg_range_meters']:,} meter")
    log(f"{'Klasifikasi Sel':<24} | {'Eropa (Jumlah)':<16} | {'Eropa (%)':<10} | {'Asia (Jumlah)':<16} | {'Asia (%)':<10}")
    log("-" * 82)
    tiers = [
        ("Microcell (<= 1.000m)", "microcell_le_1km"),
        ("Standard (1.001-5.000m)", "standard_1km_to_5km"),
        ("Macrocell (> 5.000m)", "macrocell_gt_5km")
    ]
    for label, key in tiers:
        eu_t = europe_res["range_tiers"][key]
        as_t = asia_res["range_tiers"][key]
        eu_tp = (eu_t / europe_res["total_rows"] * 100) if europe_res["total_rows"] > 0 else 0
        as_tp = (as_t / asia_res["total_rows"] * 100) if asia_res["total_rows"] > 0 else 0
        log(f"{label:<24} | {eu_t:<16,} | {eu_tp:<9.2f}% | {as_t:<16,} | {as_tp:<9.2f}%")
    log("-" * 82)
    
    log("\n[3] TOP 5 NEGARA DENGAN INFRASTRUKTUR BTS TERBANYAK")
    log("  BENUA EROPA:")
    for rank, (c_name, c_cnt) in enumerate(europe_res["top_countries"][:5], 1):
        pct = (c_cnt / europe_res["total_rows"] * 100) if europe_res["total_rows"] > 0 else 0
        log(f"    #{rank} {c_name:<18}: {c_cnt:<10,} menara ({pct:.2f}%)")
    log("  BENUA ASIA:")
    for rank, (c_name, c_cnt) in enumerate(asia_res["top_countries"][:5], 1):
        pct = (c_cnt / asia_res["total_rows"] * 100) if asia_res["total_rows"] > 0 else 0
        log(f"    #{rank} {c_name:<18}: {c_cnt:<10,} menara ({pct:.2f}%)")
    log("-" * 82)
    
    if asia_res["indonesia_stats"] and asia_res["indonesia_stats"]["total_towers"] > 0:
        indo = asia_res["indonesia_stats"]
        log("\n[4] SPOTLIGHT KHUSUS: INFRASTRUKTUR TELEKOMUNIKASI INDONESIA (MCC 510)")
        log(f"Total Menara Terdata di Indonesia : {indo['total_towers']:,} BTS")
        log(f"Rata-rata Radius Jangkauan        : {indo['avg_range_m']} meter")
        log("Sebaran Teknologi di Indonesia    :")
        for r_name, r_c in indo["radio_counts"].items():
            r_pct = (r_c / indo["total_towers"] * 100)
            log(f"  - {r_name:<8}: {r_c:<8,} menara ({r_pct:.2f}%)")
        log("Top Operator Seluler di Indonesia :")
        for op_name, op_c in indo["top_carriers"]:
            log(f"  - {op_name:<18}: {op_c:<8,} menara")
        log("-" * 82)
        
    log("=" * 82)
    
    # Save output logs for academic reporting
    log_dir = os.path.join(SCRIPT_DIR, "logs")
    os.makedirs(log_dir, exist_ok=True)
    txt_path = os.path.join(log_dir, "04_hasil_analisis_standalone.txt")
    with open(txt_path, "w", encoding="utf-8") as rf:
        rf.write("\n".join(lines))
    print(f"\n[+] Hasil teks eksekusi disimpan ke: {txt_path}")
    
    metrics = {
        "dataset": "Cell Towers Worldwide (Europe vs Asia)",
        "total_rows_combined": total_combined_rows,
        "duration_seconds": round(overall_time, 2),
        "throughput_rows_sec": round(combined_throughput, 2),
        "peak_memory_bytes": peak_ram,
        "peak_memory_mb": round(peak_ram / (1024**2), 3),
        "europe": europe_res,
        "asia": asia_res
    }
    json_path = os.path.join(log_dir, "04_metrics.json")
    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump(metrics, jf, indent=2)
    print(f"[+] Metrics JSON disimpan ke: {json_path}")

if __name__ == "__main__":
    default_eu = os.path.join(SCRIPT_DIR, "Europe.csv")
    default_as = os.path.join(SCRIPT_DIR, "Asia.csv")
    
    eu_file = sys.argv[1] if len(sys.argv) > 1 else default_eu
    as_file = sys.argv[2] if len(sys.argv) > 2 else default_as
    
    if not os.path.exists(eu_file) or not os.path.exists(as_file):
        print(f"[!] File '{eu_file}' atau '{as_file}' belum ditemukan!")
        print("    Jalankan generator terlebih dahulu: python prepare_dataset.py")
        sys.exit(1)
        
    run_comparative_analysis(eu_file, as_file)
