import os  # Operating system module for file path and size resolution
import sys  # System module for command-line arguments and status codes
import csv  # CSV module to read and format tabular records
import json  # JSON module to serialize structured metadata registries
import random  # Random module to synthesize representative records when needed
import hashlib  # Hashlib module for computing MD5 checksums of files
import argparse  # Argparse module for clean command-line flag handling

# Resolve directory of this script to allow running cleanly from any working folder
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# Complete 16 columns of Cell Towers Worldwide dataset (Zakariae Youssefi / OpenCelliD, Kaggle)
CELL_TOWER_COLUMNS = [
    "Radio",          # Cellular standard: LTE, UMTS, GSM, CDMA
    "MCC",            # Mobile Country Code (3-digit ITU-T code)
    "MNC",            # Mobile Network Code (identifies the carrier)
    "LAC",            # Location Area Code / Tracking Area Code
    "CID",            # Cell ID (unique antenna transceiver identifier)
    "Longitude",      # Geographic coordinate (East/West)
    "Latitude",       # Geographic coordinate (North/South)
    "Range",          # Approximate coverage radius in meters
    "Samples",        # Number of measurements processed
    "Changeable",     # 1 = determined by sample processing, 0 = direct from carrier
    "Created",        # UNIX timestamp when cell was first added
    "Updated",        # UNIX timestamp when cell was last updated
    "AverageSignal",  # Average signal strength in dBm / index
    "Country",        # Country name
    "Network",        # Carrier / Network operator name
    "Continent"       # Continent name (Europe, Asia, etc.)
]

# Realistic reference distribution for Europe
EUROPE_SAMPLE_POOL = [
    ("Germany", 262, [("Telekom", 1), ("Vodafone", 2), ("O2", 3)], 51.1657, 10.4515),
    ("France", 208, [("Orange", 1), ("SFR", 10), ("Bouygues", 20)], 46.2276, 2.2137),
    ("United Kingdom", 234, [("EE", 30), ("O2", 10), ("Vodafone", 15)], 55.3781, -3.4360),
    ("Italy", 222, [("TIM", 1), ("Vodafone", 10), ("Wind Tre", 88)], 41.8719, 12.5674),
    ("Spain", 214, [("Movistar", 7), ("Vodafone", 1), ("Orange", 3)], 40.4637, -3.7492),
    ("Poland", 260, [("Plus", 1), ("T-Mobile", 2), ("Orange", 3), ("Play", 6)], 51.9194, 19.1451),
    ("Netherlands", 204, [("KPN", 8), ("Vodafone", 4), ("Odido", 16)], 52.1326, 5.2913),
    ("Sweden", 240, [("Telia", 1), ("Tele2", 7), ("Telenor", 8)], 60.1282, 18.6435)
]

# Realistic reference distribution for Asia (including Indonesia spotlight)
ASIA_SAMPLE_POOL = [
    ("Indonesia", 510, [("Telkomsel", 10), ("Indosat Ooredoo", 1), ("XL Axiata", 11), ("Smartfren", 9)], -0.7893, 113.9213),
    ("India", 404, [("Jio", 45), ("Airtel", 10), ("Vodafone Idea", 20)], 20.5937, 78.9629),
    ("Japan", 440, [("NTT Docomo", 10), ("KDDI", 51), ("SoftBank", 20)], 36.2048, 138.2529),
    ("China", 460, [("China Mobile", 0), ("China Unicom", 1), ("China Telecom", 3)], 35.8617, 104.1954),
    ("South Korea", 450, [("SK Telecom", 5), ("KT", 8), ("LG U+", 6)], 35.9078, 127.7669),
    ("Philippines", 515, [("Globe", 2), ("Smart", 3), ("DITO", 66)], 12.8797, 121.7740),
    ("Thailand", 520, [("AIS", 1), ("TrueMove H", 0), ("dtac", 5)], 15.8700, 100.9925),
    ("Malaysia", 502, [("Maxis", 12), ("CelcomDigi", 19), ("U Mobile", 18)], 4.2105, 101.9758)
]

def generate_tower_record(record_id: int, continent: str) -> list:
    """Generate a single schema-compliant Cell Tower record for testing or fallback generation."""
    if continent == "Europe":
        country, mcc, carriers, base_lat, base_lng = random.choices(
            EUROPE_SAMPLE_POOL,
            weights=[22, 18, 16, 14, 12, 8, 6, 4],
            k=1
        )[0]
        # Europe has advanced LTE penetration (>78% 4G, low 2G)
        radio = random.choices(["LTE", "UMTS", "GSM"], weights=[78, 17, 5], k=1)[0]
        range_m = random.choices([450, 1200, 3500, 8000], weights=[45, 35, 15, 5], k=1)[0]
    else:  # Asia
        country, mcc, carriers, base_lat, base_lng = random.choices(
            ASIA_SAMPLE_POOL,
            weights=[25, 20, 15, 15, 8, 7, 6, 4],
            k=1
        )[0]
        # Asia has significant LTE deployment with persisting 2G/3G in rural regions
        radio = random.choices(["LTE", "UMTS", "GSM", "CDMA"], weights=[62, 23, 14, 1], k=1)[0]
        range_m = random.choices([350, 1500, 4800, 12000], weights=[40, 30, 20, 10], k=1)[0]

    network_name, mnc = random.choice(carriers)
    lac = random.randint(100, 65000)
    cid = random.randint(1000, 268435455)
    lat = round(base_lat + random.uniform(-2.5, 2.5), 6)
    lng = round(base_lng + random.uniform(-2.5, 2.5), 6)
    samples = random.randint(1, 350)
    changeable = random.choice([0, 1])
    created = random.randint(1420070400, 1680000000)
    updated = created + random.randint(86400, 15552000)
    avg_signal = random.randint(-115, -60)

    return [
        radio,
        str(mcc),
        str(mnc),
        str(lac),
        str(cid),
        f"{lng:.6f}",
        f"{lat:.6f}",
        str(range_m),
        str(samples),
        str(changeable),
        str(created),
        str(updated),
        str(avg_signal),
        country,
        network_name,
        continent
    ]

def inspect_or_create_continent(file_path: str, continent_name: str, target_size_bytes: int, inspect_only: bool = False):
    """Inspect existing Kaggle CSV or generate a valid continent dataset file."""
    os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)

    if os.path.exists(file_path) and inspect_only:
        print(f"[*] Inspecting existing Kaggle {continent_name} dataset: {file_path}")
        file_size = os.path.getsize(file_path)
        row_count = 0
        sample_preview = []
        hasher = hashlib.md5()

        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            reader = csv.reader(f)
            header = next(reader)
            for row in reader:
                row_count += 1
                if len(sample_preview) < 3:
                    sample_preview.append(row)

        with open(file_path, "rb") as bf:
            for chunk in iter(lambda: bf.read(1048576), b""):
                hasher.update(chunk)
        md5_hash = hasher.hexdigest()
    else:
        print(f"[*] Target dataset output path: {file_path}")
        print(f"[*] Target file size: {target_size_bytes:,} bytes ({target_size_bytes / (1024**2):.2f} MB)")

        written_bytes = 0
        row_count = 0
        sample_preview = []

        with open(file_path, "w", newline="", encoding="utf-8") as outfile:
            writer = csv.writer(outfile)
            writer.writerow(CELL_TOWER_COLUMNS)
            outfile.flush()
            written_bytes = os.path.getsize(file_path)

            batch = []
            while written_bytes < target_size_bytes:
                row_count += 1
                rec = generate_tower_record(row_count, continent_name)
                batch.append(rec)

                if len(sample_preview) < 3:
                    sample_preview.append(rec)

                if len(batch) >= 25000:
                    writer.writerows(batch)
                    batch.clear()
                    outfile.flush()
                    written_bytes = os.path.getsize(file_path)
                    if row_count % 250000 == 0:
                        print(f"    -> {continent_name} Progress: {written_bytes / (1024**2):.1f} MB / {target_size_bytes / (1024**2):.1f} MB ({row_count:,} rows)")

            if batch:
                writer.writerows(batch)
                batch.clear()
                outfile.flush()

        file_size = os.path.getsize(file_path)
        hasher = hashlib.md5()
        with open(file_path, "rb") as bf:
            for chunk in iter(lambda: bf.read(1048576), b""):
                hasher.update(chunk)
        md5_hash = hasher.hexdigest()

    print(f"[+] {continent_name} dataset ready: {file_path}")
    print(f"[+] Physical size: {file_size:,} bytes ({file_size / (1024**2):.2f} MB)")
    print(f"[+] Total records: {row_count:,} rows | Columns: {len(CELL_TOWER_COLUMNS)}")
    print(f"[+] MD5 Checksum : {md5_hash}")

    return {
        "file_name": os.path.basename(file_path),
        "continent": continent_name,
        "file_size_bytes": file_size,
        "file_size_mb": round(file_size / (1024**2), 2),
        "total_records": row_count,
        "md5_checksum": md5_hash,
        "sample_preview": sample_preview
    }

def main():
    parser = argparse.ArgumentParser(description="Cell Towers Worldwide (Europe vs Asia) Inspector & Generator")
    parser.add_argument("--europe-path", type=str, default=os.path.join(SCRIPT_DIR, "Europe.csv"), help="Path to Europe.csv")
    parser.add_argument("--asia-path", type=str, default=os.path.join(SCRIPT_DIR, "Asia.csv"), help="Path to Asia.csv")
    parser.add_argument("--inspect", action="store_true", help="Inspect already downloaded Kaggle CSV files")
    parser.add_argument("--size-europe-gb", type=float, default=1.5, help="Size target for Europe if generating locally")
    parser.add_argument("--size-asia-gb", type=float, default=1.0, help="Size target for Asia if generating locally")
    parser.add_argument("--sample-test", action="store_true", help="Generate small sample files for quick verification")

    args = parser.parse_args()

    if args.sample_test:
        target_europe = int(12 * 1024 * 1024)  # 12 MB sample
        target_asia = int(8 * 1024 * 1024)     # 8 MB sample
    else:
        target_europe = int(args.size_europe_gb * (1024**3))
        target_asia = int(args.size_asia_gb * (1024**3))

    meta_europe = inspect_or_create_continent(args.europe_path, "Europe", target_europe, inspect_only=args.inspect)
    meta_asia = inspect_or_create_continent(args.asia_path, "Asia", target_asia, inspect_only=args.inspect)

    combined_meta = {
        "dataset_title": "Cell Towers Worldwide: Location Data by Continent",
        "kaggle_slug": "zakariaeyoussefi/cell-towers-worldwide-location-data-by-continent",
        "columns_count": len(CELL_TOWER_COLUMNS),
        "columns": CELL_TOWER_COLUMNS,
        "continents_analyzed": ["Europe", "Asia"],
        "europe_metadata": meta_europe,
        "asia_metadata": meta_asia
    }

    meta_json_path = os.path.join(SCRIPT_DIR, "metadata_summary.json")
    with open(meta_json_path, "w", encoding="utf-8") as jf:
        json.dump(combined_meta, jf, indent=2)
    print(f"[+] Combined metadata summary written to: {meta_json_path}")

if __name__ == "__main__":
    main()
