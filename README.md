# Tourist Demand Analytics using Unstructured Tourist Reviews

A Big Data Analytics microproject that analyzes ~20,491 TripAdvisor
hotel reviews to understand tourist demand, sentiment, and frequently
discussed topics — using a MapReduce-style word-frequency pipeline,
Python sentiment analysis, R data visualization, and an interactive
HTML dashboard.

## 1. Objective

To process a real-world, unstructured text dataset (tourist reviews)
and extract actionable insights — rating trends, sentiment, and the
topics tourists mention most — while demonstrating relevant Big Data
techniques covered in coursework: the **MapReduce** processing model
and **R** for data processing/visualization.

## 2. Dataset

- **Source:** TripAdvisor Hotel Reviews dataset
- **File:** `tripadvisor_hotel_reviews.csv`
- **Size:** ~20,491 reviews
- **Columns:**
  - `Review` — free-text review (unstructured data)
  - `Rating` — numeric rating (1–5)

## 3. Project Flow

```
TripAdvisor Reviews (CSV)
        |
        v
Python preprocessing & analysis (analysis.py)
   - rating distribution, word cloud, word frequency, VADER sentiment
        |
        v
MapReduce word-frequency pipeline (mapreduce/)
   - Map -> Shuffle & Sort -> Reduce
        |
        v
R data processing & visualization (r_analysis/visualize.R)  [optional]
        |
        v
HTML dashboard (dashboard.py -> tourist_dashboard.html)
```

All four steps can be run individually, or all at once with
**`run_project.py`** (see Section 9).

## 4. Folder Structure

```
TourDemand/
├── run_project.py                    # runs the entire pipeline in order
├── tripadvisor_hotel_reviews.csv     # raw dataset
├── analysis.py                       # Python: EDA, wordcloud, VADER sentiment
├── processed_reviews.csv             # output of analysis.py (adds Sentiment column)
├── plots/python/                     # charts saved by analysis.py (generated)
├── dashboard.py                      # builds the HTML dashboard
├── dashboard_template.html           # dashboard markup/CSS/JS (static)
├── tourist_dashboard.html            # final dashboard (generated copy of the template)
├── dashboard_data.js                 # data the dashboard reads (generated)
├── requirements.txt                  # Python dependencies
├── mapreduce/
│   ├── mapper.py                     # MAP phase
│   ├── reducer.py                    # REDUCE phase
│   ├── run_mapreduce.py              # driver: Map -> Shuffle/Sort -> Reduce
│   ├── reviews_input.txt             # intermediate input (generated)
│   └── word_frequency_mapreduce.csv  # output (generated)
└── r_analysis/
    ├── visualize.R                   # R data processing + ggplot2 visualization
    └── plots/                        # output PNG charts (generated)
```

Files marked "(generated)" are safe to delete — they're recreated by
running the scripts, and are excluded from version control by
`.gitignore`. This copy of the project ships with them already
generated once, so you can open `tourist_dashboard.html` immediately
without running anything first.

## 5. Python Processing (`analysis.py`)

- Loads the dataset (with an automatic encoding fallback if the CSV
  isn't UTF-8) and does basic exploration
- Plots the rating distribution
- Generates a word cloud of review text
- Computes the top 15 meaningful terms (a stopword list filters out
  filler words like "hotel", "room", "stay")
- Runs **VADER sentiment analysis** on every review, labelling it
  Positive / Negative / Neutral
- Saves all four charts as PNGs into `plots/python/`
- Saves the enriched dataset as `processed_reviews.csv`

By default the charts also pop up on screen as the script runs. Pass
`--no-show` to skip that and just save the PNGs — this is what
`run_project.py` does so the pipeline doesn't stop and wait for you
to close chart windows.

## 6. MapReduce Component (`mapreduce/`)

This implements the actual **Map → Shuffle/Sort → Reduce** paradigm
as three separate, independent scripts — the same contract Hadoop
Streaming uses:

- **`mapper.py`** — reads reviews line by line from stdin, tokenizes
  each line, and emits `word<TAB>1` for every meaningful word (a
  stopword list filters out filler words).
- **`reducer.py`** — reads **sorted** `word<TAB>1` pairs from stdin
  and aggregates them into `word<TAB>count`. It relies on identical
  keys arriving consecutively, exactly like a real Hadoop reducer.
- **`run_mapreduce.py`** — the driver. It:
  1. Converts the `Review` column into a line-per-review text file
     (simulating an HDFS input file)
  2. Pipes it through `mapper.py` (the **Map** phase)
  3. Sorts the emitted `(word, 1)` pairs by key (the **Shuffle & Sort**
     phase — this is what groups identical words together, same as
     Hadoop's internal shuffle)
  4. Pipes the sorted output through `reducer.py` (the **Reduce**
     phase)
  5. Saves the final word counts to `word_frequency_mapreduce.csv`

This runs entirely locally with plain Python — **no Hadoop/HDFS
cluster is installed or required.** Because `mapper.py` and
`reducer.py` only read stdin and write stdout, they are written to
be Hadoop-Streaming-compatible: if a real Hadoop cluster is ever
available, the exact same two files could be submitted with:

```
hadoop jar hadoop-streaming.jar \
    -input reviews_input.txt -output output_dir \
    -mapper mapper.py -reducer reducer.py
```

but that is **not** what this project does or claims to do — here it
runs as a local simulation of the concept. Both scripts force UTF-8
on stdin/stdout so accented characters in review text don't crash the
pipeline on platforms (like Windows) whose default locale isn't UTF-8.

`dashboard.py` reads `word_frequency_mapreduce.csv` directly (instead
of a hardcoded list) to draw the "Frequently Discussed Tourist
Topics" chart.

## 7. Sentiment Analysis

Sentiment is computed in `analysis.py` using **VADER**
(`vaderSentiment`), a lexicon/rule-based sentiment analyzer well
suited to short, informal review text. Each review's compound score
is bucketed into Positive (≥ 0.05), Negative (≤ -0.05), or Neutral.

## 8. R Visualization (`r_analysis/visualize.R`)

Demonstrates the R data processing & visualization experiment on the
same processed data:

- Loads `processed_reviews.csv` with `read.csv`
- Uses `dplyr` (`group_by`, `summarise`) to compute rating and
  sentiment summaries — R data processing
- Uses `ggplot2` to plot:
  - Rating distribution
  - Sentiment distribution
  - Top 15 words (from the MapReduce output)
- Computes average rating per sentiment class as an extra
  processing example
- Saves all charts as PNGs into `r_analysis/plots/`

This step is **optional** — `run_project.py` detects whether `Rscript`
is on your PATH and skips this step with a clear message (not an
error) if R isn't installed. Everything else in the project works
without R.

## 9. How to Run

### Option A — run everything with one command

```
pip install -r requirements.txt
python run_project.py
```

This runs Steps 1–4 below in order and opens the dashboard in your
browser at the end. Useful flags:

- `--skip-r` — explicitly skip the R visualization step
- `--no-open` — don't auto-open the dashboard in a browser

### Option B — run each step yourself

#### Step 0 — Install requirements

Python packages:
```
pip install -r requirements.txt
```

R packages (inside R or RStudio, run once — only needed for Step 3):
```r
install.packages("ggplot2")
install.packages("dplyr")
```

#### Step 1 — Run Python analysis

```
python analysis.py
```
Shows and saves charts to `plots/python/`, and produces
`processed_reviews.csv`. Pass `--no-show` to skip popping up chart
windows.

#### Step 2 — Run the MapReduce word-frequency pipeline

```
cd mapreduce
python run_mapreduce.py
cd ..
```
Produces `mapreduce/word_frequency_mapreduce.csv` and prints the
top 15 words with their counts.

#### Step 3 — Run the R visualization (optional)

```
Rscript r_analysis/visualize.R
```
(Run from the project root, or open `visualize.R` in RStudio and run
it there.) Produces PNG charts inside `r_analysis/plots/`. Skip this
step if you don't have R installed — the dashboard will show a
placeholder in that section instead.

#### Step 4 — Build the HTML dashboard

```
python dashboard.py
```
Generates/refreshes `tourist_dashboard.html` and `dashboard_data.js`,
and opens the dashboard in your browser. Run this **after** Step 2
(and Step 3, if you're using it), since it reads their output. Pass
`--no-open` to skip auto-opening the browser.

## 10. The Dashboard

`tourist_dashboard.html` is a static, client-side dashboard (no
server required) — Chart.js renders everything in the browser from
the data embedded in `dashboard_data.js`. It includes:

- **Summary metric cards** — total reviews, average rating, % positive
  / negative / neutral
- **Ratings section** — rating distribution chart + table
- **Sentiment section** — sentiment doughnut chart, average rating by
  sentiment
- **Word Frequency section** — top-15 chart plus a searchable table of
  every word the MapReduce stage counted
- **Review Explorer** — filter reviews by rating, sentiment, and free-
  text keyword search, with pagination
- **R Plots section** — automatically shows whatever PNGs are in
  `r_analysis/plots/` (or a helpful placeholder if that step wasn't run)

Since it's static HTML/JS, you can also just open
`tourist_dashboard.html` directly in a browser without running any
Python at all, as long as `dashboard_data.js` sits next to it.

## 11. Which College Big Data Experiments Are Demonstrated

| Experiment | Used? | Where |
|---|---|---|
| MapReduce (map/shuffle-sort/reduce concept) | ✅ Yes | `mapreduce/mapper.py`, `reducer.py`, `run_mapreduce.py` |
| R basic commands & data processing/visualization | ✅ Yes | `r_analysis/visualize.R` |
| MongoDB | ❌ Not used | — |
| Hadoop / HDFS cluster | ❌ Not used (mapper/reducer are Streaming-*compatible*, but run locally without a cluster) | — |
| Hive | ❌ Not used | — |
| Sqoop / Pig | ❌ Not used | — |
| Spark | ❌ Not used | — |

This project intentionally stays lightweight and runs entirely on a
local Windows/Mac/Linux machine — no cluster, no cloud services, no
database server.

## 12. Tech Stack

- **Python:** pandas, matplotlib, wordcloud, vaderSentiment
- **MapReduce concept:** pure Python (stdlib only), Hadoop-Streaming-style scripts
- **R:** dplyr, ggplot2 (optional)
- **Dashboard:** HTML + Chart.js (via CDN)
