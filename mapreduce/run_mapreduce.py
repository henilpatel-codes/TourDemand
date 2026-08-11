"""
MapReduce driver (local simulation of Hadoop Streaming)
---------------------------------------------------------
Runs the classic MapReduce pipeline on the TripAdvisor reviews:

    Reviews -> MAP (mapper.py) -> SHUFFLE & SORT -> REDUCE (reducer.py)
             -> word_frequency_mapreduce.csv

This does NOT require Hadoop/HDFS/a cluster - it runs mapper.py and
reducer.py as separate processes connected by pipes, exactly the way
Hadoop Streaming would invoke them, just on a single machine. This
keeps the MapReduce *concept* (independent map tasks, a sort-based
shuffle grouping keys, and a reduce aggregation) genuinely intact.

Run from inside the mapreduce/ folder:
    python run_mapreduce.py
"""

import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
INPUT_CSV = BASE_DIR.parent / "tripadvisor_hotel_reviews.csv"
REVIEWS_TXT = BASE_DIR / "reviews_input.txt"
OUTPUT_CSV = BASE_DIR / "word_frequency_mapreduce.csv"

# Force UTF-8 for the mapper/reducer subprocesses regardless of the host
# OS's default locale (e.g. Windows can default to cp1252, which would
# crash the pipeline on accented characters in review text).
SUBPROCESS_ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}


def load_input_csv() -> pd.DataFrame:
    if not INPUT_CSV.exists():
        sys.exit(
            f"ERROR: {INPUT_CSV.name} not found in {INPUT_CSV.parent}.\n"
            f"Make sure the dataset CSV is in the project root."
        )
    try:
        return pd.read_csv(INPUT_CSV, encoding="utf-8")
    except UnicodeDecodeError:
        print("WARNING: file is not UTF-8 encoded, retrying as latin-1...")
        return pd.read_csv(INPUT_CSV, encoding="latin-1")


def run_stage(cmd, *, stdin_file=None, input_text=None, stage_name: str):
    """Run a mapper/reducer subprocess and fail loudly (with stderr) if it
    errors out, instead of silently producing an empty result."""
    result = subprocess.run(
        cmd,
        stdin=stdin_file,
        input=input_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=SUBPROCESS_ENV,
    )
    if result.returncode != 0:
        sys.exit(f"ERROR: {stage_name} failed:\n{result.stderr}")
    return result.stdout


def main():
    print("=" * 55)
    print("MapReduce Word Frequency Analysis")
    print("=" * 55)

    # ---- Step 1: Prepare input (one review per line, like an HDFS file) ----
    print("\n[1/4] Preparing input file for MapReduce...")
    df = load_input_csv()
    if "Review" not in df.columns:
        sys.exit(f"ERROR: {INPUT_CSV.name} must contain a 'Review' column.")
    with open(REVIEWS_TXT, "w", encoding="utf-8") as f:
        for review in df["Review"].astype(str):
            clean_line = review.replace("\n", " ").replace("\t", " ")
            f.write(clean_line + "\n")
    print(f"      {len(df)} reviews written to {REVIEWS_TXT.name}")

    # ---- Step 2: MAP phase ----
    print("\n[2/4] Running MAP phase (mapper.py)...")
    with open(REVIEWS_TXT, "r", encoding="utf-8") as infile:
        map_stdout = run_stage(
            [sys.executable, str(BASE_DIR / "mapper.py")],
            stdin_file=infile,
            stage_name="mapper.py",
        )
    mapped_lines = map_stdout.splitlines()
    print(f"      Mapper emitted {len(mapped_lines)} (word, 1) pairs")

    # ---- Step 3: SHUFFLE & SORT phase ----
    print("\n[3/4] SHUFFLE & SORT phase (grouping identical keys)...")
    mapped_lines.sort()
    sorted_input = "\n".join(mapped_lines) + "\n"

    # ---- Step 4: REDUCE phase ----
    print("\n[4/4] Running REDUCE phase (reducer.py)...")
    reduce_stdout = run_stage(
        [sys.executable, str(BASE_DIR / "reducer.py")],
        input_text=sorted_input,
        stage_name="reducer.py",
    )
    reduced_lines = reduce_stdout.splitlines()
    print(f"      Reducer produced {len(reduced_lines)} unique words")

    # ---- Save results ----
    results = []
    for line in reduced_lines:
        try:
            word, count = line.split("\t")
            results.append((word, int(count)))
        except ValueError:
            continue

    results.sort(key=lambda x: x[1], reverse=True)

    out_df = pd.DataFrame(results, columns=["word", "count"])
    out_df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")
    print(f"\nSaved full word-frequency table to {OUTPUT_CSV.name}")

    print("\nTop 15 words (MapReduce word count):")
    print(out_df.head(15).to_string(index=False))


if __name__ == "__main__":
    main()
