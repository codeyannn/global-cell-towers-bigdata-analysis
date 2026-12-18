import os  # Resolve script-relative log and fallback file paths
import json  # Load standalone baseline metrics and save Spark metrics
import time  # Measure Spark job wall-clock latency
import argparse  # Parse optional HDFS/local path and master flags
from pyspark.sql import SparkSession  # Entry point for Spark SQL & DataFrame API
from pyspark.sql import functions as F  # Built-in distributed SQL aggregations
from pyspark.sql.window import Window  # Partitioned ranking for Top-N countries

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_HDFS_EUROPE = "hdfs://localhost:9000/tugas5/cell_towers/Europe.csv"
DEFAULT_HDFS_ASIA = "hdfs://localhost:9000/tugas5/cell_towers/Asia.csv"


def load_and_prepare(spark: SparkSession, europe_path: str, asia_path: str):
    """Load Europe and Asia CSVs into a unified cached DataFrame."""
    df_eu = (
        spark.read.csv(europe_path, header=True, inferSchema=True)
        .withColumn("Continent", F.lit("Europe"))
    )
    df_as = (
        spark.read.csv(asia_path, header=True, inferSchema=True)
        .withColumn("Continent", F.lit("Asia"))
    )
    df = df_eu.unionByName(df_as).select(
        F.upper(F.trim(F.col("Radio"))).alias("Radio"),
        F.col("MCC").cast("int").alias("MCC"),
        F.col("Range").cast("double").alias("Range"),
        F.trim(F.col("Country")).alias("Country"),
        F.trim(F.col("Network")).alias("Network"),
        F.col("Continent"),
    )
    # Persist once so all 4 analytical queries reuse distributed memory
    return df.cache()


def run_spark_analysis(europe_path: str, asia_path: str, master: str = None):
    """Run all 4 Cell Towers comparative objectives using PySpark & Spark SQL."""
    builder = SparkSession.builder.appName("Tugas3_Poin6_CellTowers_Spark")
    if master:
        builder = builder.master(master)
    spark = builder.config("spark.sql.shuffle.partitions", 8).getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")

    t0 = time.time()
    df = load_and_prepare(spark, europe_path, asia_path)
    df.createOrReplaceTempView("cell_towers")

    # Materialize cache on first action
    totals_by_cont = {
        r["Continent"]: r["count"]
        for r in df.groupBy("Continent").count().collect()
    }
    eu_total = totals_by_cont.get("Europe", 0)
    as_total = totals_by_cont.get("Asia", 0)
    total_rows = eu_total + as_total

    # 1. Radio technology adoption (LTE vs UMTS vs GSM vs CDMA)
    radio_rows = spark.sql("""
        SELECT Radio,
               SUM(CASE WHEN Continent = 'Europe' THEN 1 ELSE 0 END) AS eu_cnt,
               SUM(CASE WHEN Continent = 'Asia' THEN 1 ELSE 0 END) AS as_cnt
        FROM cell_towers
        GROUP BY Radio
        ORDER BY Radio
    """).collect()

    # 2. Coverage range & cell density tiers
    range_agg = spark.sql("""
        SELECT Continent,
               AVG(Range) AS avg_range,
               SUM(CASE WHEN Range <= 1000 THEN 1 ELSE 0 END) AS micro,
               SUM(CASE WHEN Range > 1000 AND Range <= 5000 THEN 1 ELSE 0 END) AS standard,
               SUM(CASE WHEN Range > 5000 THEN 1 ELSE 0 END) AS macro
        FROM cell_towers
        GROUP BY Continent
    """).collect()
    range_map = {r["Continent"]: r for r in range_agg}

    # 3. Top 5 countries per continent via Window Function
    w_country = Window.partitionBy("Continent").orderBy(F.desc("cnt"))
    top_countries_rows = (
        df.groupBy("Continent", "Country")
        .agg(F.count("*").alias("cnt"))
        .withColumn("rn", F.row_number().over(w_country))
        .filter(F.col("rn") <= 5)
        .orderBy("Continent", "rn")
        .collect()
    )

    # 4. Indonesia Spotlight (MCC = 510 or Country = 'Indonesia')
    df_indo = df.filter(
        (F.col("Continent") == "Asia")
        & ((F.lower(F.col("Country")) == "indonesia") | (F.col("MCC") == 510))
    )
    indo_summary = df_indo.agg(
        F.count("*").alias("total"), F.avg("Range").alias("avg_range")
    ).collect()[0]
    indo_total = indo_summary["total"] or 0
    indo_avg_range = round(indo_summary["avg_range"] or 0.0, 2)
    indo_radios = df_indo.groupBy("Radio").count().orderBy(F.desc("count")).collect()
    indo_carriers = df_indo.groupBy("Network").count().orderBy(F.desc("count")).limit(5).collect()

    duration = time.time() - t0
    throughput = total_rows / duration if duration > 0 else 0.0

    # Format terminal report matching analyze_celltowers_standalone.py
    lines = []

    def log(msg: str = ""):
        print(msg)
        lines.append(msg)

    log("=" * 82)
    log("  HASIL ANALISIS APACHE SPARK (POIN 6 TUGAS 3): BENUA EROPA VS BENUA ASIA")
    log(f"  Master: {spark.sparkContext.master} | Default Parallelism: {spark.sparkContext.defaultParallelism}")
    log("=" * 82)
    log(f"Total Menara Dianalisis : {total_rows:,} BTS (Eropa: {eu_total:,} | Asia: {as_total:,})")
    log(f"Durasi Komputasi Total  : {duration:.2f} detik")
    log(f"Throughput Pemrosesan   : {throughput:,.0f} baris/detik")
    log("-" * 82)

    log("\n[1] KOMPARASI ADOPSI TEKNOLOGI SELULER (RADIO: 4G LTE VS 3G/2G)")
    log(f"{'Teknologi':<12} | {'Eropa (Menara)':<18} | {'Eropa (%)':<12} | {'Asia (Menara)':<18} | {'Asia (%)':<10}")
    log("-" * 82)
    for r in radio_rows:
        eu_p = (r["eu_cnt"] / eu_total * 100) if eu_total else 0.0
        as_p = (r["as_cnt"] / as_total * 100) if as_total else 0.0
        log(f"{r['Radio']:<12} | {r['eu_cnt']:<18,} | {eu_p:<11.2f}% | {r['as_cnt']:<18,} | {as_p:<9.2f}%")
    log("-" * 82)

    eu_r = range_map.get("Europe")
    as_r = range_map.get("Asia")
    eu_avg_r = round(eu_r["avg_range"], 2) if eu_r else 0.0
    as_avg_r = round(as_r["avg_range"], 2) if as_r else 0.0
    log("\n[2] KOMPARASI RADIUS CAKUPAN PEMANCAR (RANGE) & KEPADATAN SEL")
    log(f"Rata-rata Radius Jangkauan : Eropa = {eu_avg_r:,.2f} meter | Asia = {as_avg_r:,.2f} meter")
    log(f"{'Klasifikasi Sel':<24} | {'Eropa (Jumlah)':<16} | {'Eropa (%)':<10} | {'Asia (Jumlah)':<16} | {'Asia (%)':<10}")
    log("-" * 82)
    for label, col_key in [
        ("Microcell (<= 1.000m)", "micro"),
        ("Standard (1.001-5.000m)", "standard"),
        ("Macrocell (> 5.000m)", "macro"),
    ]:
        eu_v = eu_r[col_key] if eu_r else 0
        as_v = as_r[col_key] if as_r else 0
        eu_tp = (eu_v / eu_total * 100) if eu_total else 0.0
        as_tp = (as_v / as_total * 100) if as_total else 0.0
        log(f"{label:<24} | {eu_v:<16,} | {eu_tp:<9.2f}% | {as_v:<16,} | {as_tp:<9.2f}%")
    log("-" * 82)

    log("\n[3] TOP 5 NEGARA DENGAN INFRASTRUKTUR BTS TERBANYAK")
    for cont_label, cont_key, tot in [("BENUA EROPA:", "Europe", eu_total), ("BENUA ASIA:", "Asia", as_total)]:
        log(f"  {cont_label}")
        for row in [x for x in top_countries_rows if x["Continent"] == cont_key]:
            pct = (row["cnt"] / tot * 100) if tot else 0.0
            log(f"    #{row['rn']} {row['Country']:<18}: {row['cnt']:<10,} menara ({pct:.2f}%)")
    log("-" * 82)

    if indo_total > 0:
        log("\n[4] SPOTLIGHT KHUSUS: INFRASTRUKTUR TELEKOMUNIKASI INDONESIA (MCC 510)")
        log(f"Total Menara Terdata di Indonesia : {indo_total:,} BTS")
        log(f"Rata-rata Radius Jangkauan        : {indo_avg_range} meter")
        log("Sebaran Teknologi di Indonesia    :")
        for r in indo_radios:
            log(f"  - {r['Radio']:<8}: {r['count']:<8,} menara ({r['count'] / indo_total * 100:.2f}%)")
        log("Top Operator Seluler di Indonesia :")
        for c in indo_carriers:
            log(f"  - {c['Network']:<18}: {c['count']:<8,} menara")
        log("-" * 82)

    # Compare against Standalone Python baseline (logs/04_metrics.json) if available
    log_dir = os.path.join(SCRIPT_DIR, "logs")
    os.makedirs(log_dir, exist_ok=True)
    standalone_json = os.path.join(log_dir, "04_metrics.json")
    if os.path.exists(standalone_json):
        with open(standalone_json, "r", encoding="utf-8") as sf:
            st = json.load(sf)
        st_dur = st.get("duration_seconds", 0.0)
        st_tp = st.get("throughput_rows_sec", 0.0)
        speedup = (st_dur / duration) if duration > 0 else 0.0
        log("\n[5] PERBANDINGAN PERFORMA: PYTHON STANDALONE (POIN 5) VS APACHE SPARK (POIN 6)")
        log(f"{'Platform':<28} | {'Total Baris':<14} | {'Durasi (detik)':<16} | {'Throughput (baris/s)'}")
        log("-" * 82)
        log(f"{'Python Standalone (1 Core)':<28} | {st.get('total_rows_combined', 0):<14,} | {st_dur:<16.2f} | {st_tp:,.0f}")
        log(f"{'Apache Spark (PySpark)':<28} | {total_rows:<14,} | {duration:<16.2f} | {throughput:,.0f}")
        log(f"Rasio Kecepatan (Speedup)    : {speedup:.2f}x")
    log("=" * 82)

    txt_path = os.path.join(log_dir, "05_hasil_analisis_spark.txt")
    with open(txt_path, "w", encoding="utf-8") as tf:
        tf.write("\n".join(lines))

    spark_metrics = {
        "platform": "Apache Spark (PySpark + Spark SQL)",
        "master": spark.sparkContext.master,
        "europe_input": europe_path,
        "asia_input": asia_path,
        "total_rows_combined": total_rows,
        "duration_seconds": round(duration, 2),
        "throughput_rows_sec": round(throughput, 2),
        "avg_range_europe_m": eu_avg_r,
        "avg_range_asia_m": as_avg_r,
        "indonesia_total_towers": indo_total,
    }
    json_path = os.path.join(log_dir, "05_metrics_spark.json")
    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump(spark_metrics, jf, indent=2)

    print(f"\n[+] Hasil teks Spark disimpan ke: {txt_path}")
    print(f"[+] Metrics Spark JSON disimpan ke: {json_path}")

    df.unpersist()
    spark.stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PySpark Big Data Analyzer for Cell Towers (Tugas 3 Poin 6)")
    parser.add_argument("--europe", type=str, default=DEFAULT_HDFS_EUROPE, help="Europe.csv path (HDFS or local)")
    parser.add_argument("--asia", type=str, default=DEFAULT_HDFS_ASIA, help="Asia.csv path (HDFS or local)")
    parser.add_argument("--local", action="store_true", help="Read local Europe.csv & Asia.csv beside script")
    parser.add_argument("--master", type=str, default=None, help="Optional Spark master (e.g. local[*] or yarn)")
    args = parser.parse_args()

    eu_input = os.path.join(SCRIPT_DIR, "Europe.csv") if args.local else args.europe
    as_input = os.path.join(SCRIPT_DIR, "Asia.csv") if args.local else args.asia
    # Default to local[*] only when running directly with python without spark-submit
    default_master = args.master or ("local[*]" if not os.environ.get("SPARK_SUBMIT_OPTS") else None)
    run_spark_analysis(eu_input, as_input, master=default_master)
