"""
TourDemand Analytics - Python Processing & Analysis
-----------------------------------------------------
Step 1 of the pipeline (see README.md).

Loads the raw TripAdvisor reviews, then:
  - explores the rating distribution
  - generates a word cloud of frequently mentioned words
  - computes the top 15 meaningful terms (stopwords removed)
  - runs VADER sentiment analysis on every review
  - saves the enriched dataset as processed_reviews.csv

All charts are saved as PNG files under plots/python/ so they exist
even when the script is run non-interactively (e.g. from
run_project.py, a CI job, or a machine with no display). By default
they are also shown on screen; pass --no-show to skip that (this is
what run_project.py does so the pipeline doesn't block waiting for
windows to be closed).

Usage:
    python analysis.py
    python analysis.py --no-show
"""

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# Paths - all relative to this file's location, so the script works no
# matter which directory it is *run* from.
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
INPUT_CSV = BASE_DIR / "tripadvisor_hotel_reviews.csv"
OUTPUT_CSV = BASE_DIR / "processed_reviews.csv"
PLOTS_DIR = BASE_DIR / "plots" / "python"

# Common words that are not useful for identifying specific tourist
# preferences. Kept identical to mapreduce/mapper.py's STOPWORDS list so
# that the "top terms" seen here and the MapReduce word-frequency output
# stay consistent with each other.
STOPWORDS = {
    "hotel", "room", "rooms", "stay", "stayed", "staying",
    "good", "great", "nice", "very", "really", "also",
    "would", "could", "one", "get", "got", "go", "went",
    "like", "just", "place", "day", "days", "time",
    "said", "was", "were", "had", "have", "has", "this",
    "that", "with", "from", "they", "them", "there",
    "our", "their", "you", "your", "for", "and", "the",
    "but", "not", "all",
}


def load_reviews(csv_path: Path) -> pd.DataFrame:
    """Load the raw reviews CSV, tolerating non-UTF-8 encodings."""
    if not csv_path.exists():
        sys.exit(
            f"ERROR: {csv_path.name} not found in {csv_path.parent}.\n"
            f"Make sure the dataset CSV is in the project folder."
        )
    try:
        df = pd.read_csv(csv_path, encoding="utf-8")
    except UnicodeDecodeError:
        # Some exported datasets are Windows/Excel encoded rather than
        # UTF-8. Fall back gracefully instead of crashing.
        print("WARNING: file is not UTF-8 encoded, retrying as latin-1...")
        df = pd.read_csv(csv_path, encoding="latin-1")

    if "Review" not in df.columns or "Rating" not in df.columns:
        sys.exit(
            f"ERROR: {csv_path.name} must contain 'Review' and 'Rating' "
            f"columns. Found: {list(df.columns)}"
        )

    before = len(df)
    df = df.dropna(subset=["Review", "Rating"]).reset_index(drop=True)
    dropped = before - len(df)
    if dropped:
        print(f"NOTE: dropped {dropped} row(s) with missing Review/Rating.")

    return df


def plot_wordcloud(df: pd.DataFrame, show: bool) -> None:
    from wordcloud import WordCloud
    import matplotlib.pyplot as plt

    text = " ".join(df["Review"].astype(str))
    wc = WordCloud(width=1200, height=600, background_color="white").generate(text)

    plt.figure(figsize=(14, 7))
    plt.imshow(wc, interpolation="bilinear")
    plt.axis("off")
    plt.title("Frequently Mentioned Words in Tourist Reviews")
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "wordcloud.png", dpi=150)
    if show:
        plt.show()
    plt.close()


def plot_rating_distribution(df: pd.DataFrame, show: bool) -> None:
    import matplotlib.pyplot as plt

    rating_counts = df["Rating"].value_counts().sort_index()

    plt.figure(figsize=(8, 5))
    rating_counts.plot(kind="bar")
    plt.title("Distribution of Tourist Ratings")
    plt.xlabel("Rating")
    plt.ylabel("Number of Reviews")
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "rating_distribution.png", dpi=150)
    if show:
        plt.show()
    plt.close()


def compute_top_terms(df: pd.DataFrame, show: bool, top_n: int = 15):
    import matplotlib.pyplot as plt

    text = " ".join(df["Review"].astype(str).str.lower())
    words = re.findall(r"\b[a-z]{3,}\b", text)
    filtered_words = [w for w in words if w not in STOPWORDS]
    word_counts = Counter(filtered_words)
    top_words = word_counts.most_common(top_n)

    print(f"\nTop {top_n} Frequently Discussed Terms:")
    for word, count in top_words:
        print(f"{word}: {count}")

    words_list = [w for w, _ in top_words]
    counts_list = [c for _, c in top_words]

    plt.figure(figsize=(10, 6))
    plt.barh(words_list[::-1], counts_list[::-1])
    plt.title("Top Discussed Terms in Tourist Reviews")
    plt.xlabel("Number of Mentions")
    plt.ylabel("Term")
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "top_terms.png", dpi=150)
    if show:
        plt.show()
    plt.close()

    return top_words


def run_sentiment_analysis(df: pd.DataFrame, show: bool) -> pd.DataFrame:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    import matplotlib.pyplot as plt

    analyzer = SentimentIntensityAnalyzer()

    def get_sentiment(review: str) -> str:
        score = analyzer.polarity_scores(str(review))["compound"]
        if score >= 0.05:
            return "Positive"
        elif score <= -0.05:
            return "Negative"
        return "Neutral"

    df = df.copy()
    df["Sentiment"] = df["Review"].apply(get_sentiment)

    sentiment_counts = df["Sentiment"].value_counts()
    print("\nSentiment Distribution:")
    print(sentiment_counts)

    plt.figure(figsize=(8, 5))
    sentiment_counts.plot(kind="bar")
    plt.title("Sentiment Distribution of Tourist Reviews")
    plt.xlabel("Sentiment")
    plt.ylabel("Number of Reviews")
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "sentiment_distribution.png", dpi=150)
    if show:
        plt.show()
    plt.close()

    return df


def main():
    parser = argparse.ArgumentParser(description="TourDemand Python analysis step.")
    parser.add_argument(
        "--no-show", action="store_true",
        help="Don't pop up chart windows; just save PNGs (used by run_project.py).",
    )
    args = parser.parse_args()
    show = not args.no_show

    # A non-interactive backend must be selected *before* pyplot is
    # imported anywhere, otherwise matplotlib may try (and fail) to open
    # a GUI window on a headless machine.
    if not show:
        import matplotlib
        matplotlib.use("Agg")

    PLOTS_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 55)
    print("TourDemand Analytics - Python Processing")
    print("=" * 55)

    print(f"\n[1/4] Loading {INPUT_CSV.name}...")
    df = load_reviews(INPUT_CSV)
    print(f"      Loaded {len(df):,} reviews.")

    print("\n[2/4] Building word cloud and rating distribution...")
    plot_wordcloud(df, show)
    plot_rating_distribution(df, show)

    print("\n[3/4] Computing top discussed terms...")
    compute_top_terms(df, show)

    print("\n[4/4] Running VADER sentiment analysis (this may take a moment)...")
    df = run_sentiment_analysis(df, show)

    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")
    print(f"\nProcessed dataset saved to {OUTPUT_CSV.name}")
    print(f"Charts saved to {PLOTS_DIR.relative_to(BASE_DIR)}/")


if __name__ == "__main__":
    main()
