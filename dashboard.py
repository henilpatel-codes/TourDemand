"""
TourDemand Analytics - Dashboard Generator
--------------------------------------------
Builds a dynamic, data-driven HTML dashboard (tourist_dashboard.html +
dashboard_data.js) from the outputs already produced by the rest of the
pipeline:

    tripadvisor_hotel_reviews.csv  -> analysis.py            -> processed_reviews.csv
    tripadvisor_hotel_reviews.csv  -> mapreduce/run_mapreduce.py -> mapreduce/word_frequency_mapreduce.csv
    processed_reviews.csv          -> r_analysis/visualize.R -> r_analysis/plots/*.png

This script does NOT change any of the above. It only reads their outputs
and renders them into a dashboard. Every number in the dashboard (KPIs,
rating distribution, sentiment split, word frequencies, review table) is
computed here from the actual CSV files at generation time - nothing is
hardcoded.

Run order:
    python analysis.py
    python mapreduce/run_mapreduce.py     (from inside mapreduce/, or adjust path)
    python dashboard.py
    -> open tourist_dashboard.html

No Streamlit / server required: dashboard.py writes two static files
(tourist_dashboard.html, dashboard_data.js) that you open directly in a
browser. All filtering/search/interactivity runs client-side in JavaScript
against the real embedded dataset.
"""

import argparse
import json
import sys
import webbrowser
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
PROCESSED_CSV = BASE_DIR / "processed_reviews.csv"
RAW_CSV = BASE_DIR / "tripadvisor_hotel_reviews.csv"
MAPREDUCE_CSV = BASE_DIR / "mapreduce" / "word_frequency_mapreduce.csv"
PLOTS_DIR = BASE_DIR / "r_analysis" / "plots"

OUTPUT_HTML = BASE_DIR / "tourist_dashboard.html"
OUTPUT_DATA_JS = BASE_DIR / "dashboard_data.js"

# Columns we'd treat as a structured location/hotel field IF one existed.
# We only ever use this to detect a real column dynamically - we never
# invent one.
LOCATION_CANDIDATES = {
    "location", "hotel", "hotel_name", "hotelname", "city",
    "place", "destination", "property", "hotel name",
}

# How many rows of the MapReduce word-frequency output to ship to the
# browser for the searchable table (the top-15 chart always uses the
# true top 15 regardless of this cap).
WORD_TABLE_LIMIT = 500

# How many words must appear for a row to be worth listing in the
# searchable word table (keeps single-typo/noise tokens out of the UI
# without touching the underlying MapReduce output file itself).
WORD_TABLE_MIN_COUNT = 2


def detect_location_column(columns):
    for col in columns:
        if str(col).strip().lower() in LOCATION_CANDIDATES:
            return col
    return None


def load_processed_reviews():
    if not PROCESSED_CSV.exists():
        raise SystemExit(
            f"ERROR: {PROCESSED_CSV.name} not found.\n"
            f"Run 'python analysis.py' first to generate it."
        )
    try:
        df = pd.read_csv(PROCESSED_CSV, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(PROCESSED_CSV, encoding="latin-1")
    required = {"Review", "Rating", "Sentiment"}
    missing = required - set(df.columns)
    if missing:
        raise SystemExit(f"ERROR: processed_reviews.csv is missing columns: {missing}")
    df = df.dropna(subset=["Review", "Rating", "Sentiment"]).reset_index(drop=True)
    df["Review"] = df["Review"].astype(str)
    df["Rating"] = df["Rating"].astype(int)
    df["Sentiment"] = df["Sentiment"].astype(str)
    return df


def load_word_frequency():
    if not MAPREDUCE_CSV.exists():
        print(f"WARNING: {MAPREDUCE_CSV} not found.")
        print("Run 'python run_mapreduce.py' inside the mapreduce/ folder first.")
        return pd.DataFrame(columns=["word", "count"])
    wf = pd.read_csv(MAPREDUCE_CSV)
    wf = wf.dropna(subset=["word"])
    wf["word"] = wf["word"].astype(str)
    wf["count"] = wf["count"].astype(int)
    wf = wf.sort_values("count", ascending=False).reset_index(drop=True)
    return wf


def scan_r_plots():
    """Return relative paths (from the HTML file's location) to any PNGs
    the R script has generated. Purely a filesystem scan - nothing is
    assumed to exist."""
    plots = []
    if PLOTS_DIR.exists():
        for p in sorted(PLOTS_DIR.glob("*.png")):
            plots.append({
                "file": f"r_analysis/plots/{p.name}",
                "title": p.stem.replace("_", " ").replace("-", " ").title(),
            })
    return plots


def build_dataset(df):
    sent_code = {"Positive": "P", "Negative": "N", "Neutral": "U"}
    rows = []
    for review, rating, sentiment in zip(df["Review"], df["Rating"], df["Sentiment"]):
        code = sent_code.get(sentiment, "U")
        rows.append([review, int(rating), code])
    return rows


def main():
    parser = argparse.ArgumentParser(description="Build the TourDemand HTML dashboard.")
    parser.add_argument(
        "--no-open", action="store_true",
        help="Don't automatically open the dashboard in a browser after building it.",
    )
    args = parser.parse_args()

    print("=" * 55)
    print("TourDemand Analytics - Building Dashboard")
    print("=" * 55)

    df = load_processed_reviews()
    print(f"\n[1/4] Loaded {len(df):,} processed reviews from {PROCESSED_CSV.name}")

    wf = load_word_frequency()
    print(f"[2/4] Loaded {len(wf):,} unique words from {MAPREDUCE_CSV.name}")

    r_plots = scan_r_plots()
    print(f"[3/4] Found {len(r_plots)} R-generated plot(s) in r_analysis/plots/")

    # ---- KPIs ----
    total_reviews = int(len(df))
    avg_rating = round(float(df["Rating"].mean()), 2)
    sentiment_counts = df["Sentiment"].value_counts().to_dict()
    positive = int(sentiment_counts.get("Positive", 0))
    negative = int(sentiment_counts.get("Negative", 0))
    neutral = int(sentiment_counts.get("Neutral", 0))

    def pct(n):
        return round((n / total_reviews) * 100, 1) if total_reviews else 0.0

    # ---- Rating distribution (1-5, fill any missing rating with 0) ----
    rating_counts_series = df["Rating"].value_counts().sort_index()
    rating_distribution = {int(r): 0 for r in range(1, 6)}
    for r, c in rating_counts_series.items():
        rating_distribution[int(r)] = int(c)

    # ---- Avg rating by sentiment ----
    avg_rating_by_sentiment = (
        df.groupby("Sentiment")["Rating"].mean().round(2).to_dict()
    )

    # ---- Location / hotel column detection (raw + processed) ----
    processed_loc_col = detect_location_column(df.columns)
    raw_loc_col = None
    if RAW_CSV.exists():
        try:
            raw_cols = pd.read_csv(RAW_CSV, nrows=0).columns
            raw_loc_col = detect_location_column(raw_cols)
        except Exception:
            raw_loc_col = None
    location_column = processed_loc_col or raw_loc_col

    location_analytics = None
    if location_column and location_column in df.columns:
        grp = df.groupby(location_column)
        location_analytics = {
            "column": location_column,
            "topByCount": (
                grp.size().sort_values(ascending=False).head(15)
                .reset_index(name="count")
                .values.tolist()
            ),
            "avgRatingByLocation": (
                grp["Rating"].mean().round(2).sort_values(ascending=False)
                .reset_index().values.tolist()
            ),
        }

    # ---- Word frequency ----
    top15 = wf.head(15)[["word", "count"]].values.tolist()
    word_table = (
        wf[wf["count"] >= WORD_TABLE_MIN_COUNT]
        .head(WORD_TABLE_LIMIT)[["word", "count"]]
        .values.tolist()
    )
    mapreduce_meta = {
        "uniqueWords": int(len(wf)),
        "totalOccurrences": int(wf["count"].sum()) if len(wf) else 0,
    }

    # ---- Full review dataset for client-side filtering ----
    reviews = build_dataset(df)

    data = {
        "generatedAt": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
        "kpis": {
            "total": total_reviews,
            "avgRating": avg_rating,
            "positive": positive,
            "negative": negative,
            "neutral": neutral,
            "positivePct": pct(positive),
            "negativePct": pct(negative),
            "neutralPct": pct(neutral),
        },
        "ratingDistribution": rating_distribution,
        "avgRatingBySentiment": avg_rating_by_sentiment,
        "topWords15": top15,
        "wordTable": word_table,
        "mapreduceMeta": mapreduce_meta,
        "locationColumn": location_column,
        "locationAnalytics": location_analytics,
        "rPlots": r_plots,
        "reviews": reviews,
    }

    print(f"\n[4/4] Writing {OUTPUT_DATA_JS.name} and {OUTPUT_HTML.name} ...")
    js_content = "// Auto-generated by dashboard.py - do not edit by hand.\n"
    js_content += "const DASHBOARD_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n"
    OUTPUT_DATA_JS.write_text(js_content, encoding="utf-8")

    html_template = (BASE_DIR / "dashboard_template.html").read_text(encoding="utf-8")
    OUTPUT_HTML.write_text(html_template, encoding="utf-8")

    print(f"\nDone. {OUTPUT_HTML.name} and {OUTPUT_DATA_JS.name} generated successfully.")
    print(f"Total reviews: {total_reviews:,} | Avg rating: {avg_rating} | "
          f"Positive: {positive:,} ({pct(positive)}%) | "
          f"Negative: {negative:,} ({pct(negative)}%) | "
          f"Neutral: {neutral:,} ({pct(neutral)}%)")

    if not args.no_open:
        try:
            webbrowser.open(OUTPUT_HTML.resolve().as_uri())
        except Exception:
            pass


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # pragma: no cover - top-level safety net
        sys.exit(f"ERROR: dashboard build failed unexpectedly: {exc}")
