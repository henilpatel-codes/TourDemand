#!/usr/bin/env python3
"""
MapReduce - REDUCE phase
--------------------------
Reads (word, 1) pairs from stdin that have already been SORTED
by key (this is the "shuffle & sort" step Hadoop normally does
for you), and aggregates them into (word, total_count).

Because the input is sorted, identical words are guaranteed to
arrive consecutively, so counts can be accumulated in a single
pass without loading everything into memory — this is the classic
Hadoop Streaming reducer pattern.
"""

import sys

# Force UTF-8 on stdin/stdout regardless of the host OS's default locale
# (matches the same safeguard in mapper.py).
for _stream in (sys.stdin, sys.stdout):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")


def main():
    current_word = None
    current_count = 0

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        try:
            word, count = line.split("\t", 1)
            count = int(count)
        except ValueError:
            continue

        if word == current_word:
            current_count += count
        else:
            if current_word is not None:
                print(f"{current_word}\t{current_count}")
            current_word = word
            current_count = count

    # Flush the last word
    if current_word is not None:
        print(f"{current_word}\t{current_count}")


if __name__ == "__main__":
    main()
