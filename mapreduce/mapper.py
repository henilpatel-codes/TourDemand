#!/usr/bin/env python3
"""
MapReduce - MAP phase
----------------------
Reads review text from stdin (one review per line) and emits
(word, 1) pairs, one per line, tab-separated — the standard
Hadoop Streaming mapper contract.

This file is intentionally written so it also works unmodified
with real Hadoop Streaming:
    hadoop jar hadoop-streaming.jar \
        -input reviews_input.txt -output out \
        -mapper mapper.py -reducer reducer.py
but here it's used locally by run_mapreduce.py via subprocess pipes.
"""

import sys
import re

# Force UTF-8 on stdin/stdout regardless of the host OS's default locale
# (e.g. Windows can default to cp1252, which would crash on accented
# characters in review text). Safe to skip on very old Python builds
# that lack reconfigure().
for _stream in (sys.stdin, sys.stdout):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

# Same stopword list used in analysis.py, kept consistent across
# the project so word-frequency results match between components.
STOPWORDS = {
    "hotel", "room", "rooms", "stay", "stayed", "staying",
    "good", "great", "nice", "very", "really", "also",
    "would", "could", "one", "get", "got", "go", "went",
    "like", "just", "place", "day", "days", "time",
    "said", "was", "were", "had", "have", "has", "this",
    "that", "with", "from", "they", "them", "there",
    "our", "their", "you", "your", "for", "and", "the",
    "but", "not", "all"
}


def main():
    for line in sys.stdin:
        line = line.strip().lower()
        if not line:
            continue

        words = re.findall(r"\b[a-z]{3,}\b", line)

        for word in words:
            if word not in STOPWORDS:
                # Standard MapReduce (key, value) emission
                print(f"{word}\t1")


if __name__ == "__main__":
    main()
