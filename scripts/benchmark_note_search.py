#!/usr/bin/env python3
"""Benchmark the Rust `note-search` component against a Python baseline.

Generates a deterministic corpus/query set, builds the Rust release binary if
needed, runs both implementations on the same input, and prints a comparison.
Results are written to `tmp/note-search-benchmark.json` (git-ignored).
"""

from __future__ import annotations

import json
import random
import re
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUST_DIR = ROOT / "rust" / "note-search"
RUST_BIN = RUST_DIR / "target" / "release" / "note-search"
TMP = ROOT / "tmp"
CORPUS = TMP / "note-search-corpus.txt"
QUERIES = TMP / "note-search-queries.txt"
RESULTS = TMP / "note-search-benchmark.json"

LINES = 20_000
QUERY_COUNT = 200
ITERATIONS = 3
VOCAB_SIZE = 200
TOKEN_RE = re.compile(r"[a-z0-9]+")


def generate_corpus(lines: int) -> list[str]:
    rng = random.Random(12345)
    vocab = [f"word{index:03d}" for index in range(VOCAB_SIZE)]
    corpus: list[str] = []
    for _ in range(lines):
        word_count = rng.randint(8, 16)
        corpus.append(" ".join(rng.choice(vocab) for _ in range(word_count)))
    return corpus


def generate_queries(count: int) -> list[str]:
    rng = random.Random(67890)
    vocab = [f"word{index:03d}" for index in range(VOCAB_SIZE)]
    queries: list[str] = []
    for _ in range(count):
        term_count = rng.randint(1, 3)
        queries.append(" ".join(rng.choice(vocab) for _ in range(term_count)))
    return queries


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def build_index(lines: list[str]) -> dict[str, list[int]]:
    index: dict[str, list[int]] = defaultdict(list)
    for line_idx, line in enumerate(lines):
        for token in set(tokenize(line)):
            index[token].append(line_idx)
    return index


def search(index: dict[str, list[int]], query: str) -> list[tuple[int, int]]:
    terms = set(tokenize(query))
    scores: dict[int, int] = defaultdict(int)
    for term in terms:
        for line_idx in index.get(term, ()):
            scores[line_idx] += 1
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))


def python_benchmark(
    lines: list[str], queries: list[str], iterations: int
) -> dict[str, float | int]:
    build_times: list[float] = []
    search_times: list[float] = []
    hits_total = 0
    for _ in range(iterations):
        start = time.perf_counter()
        index = build_index(lines)
        build_times.append((time.perf_counter() - start) * 1000.0)

        start = time.perf_counter()
        hits_total = sum(len(search(index, query)) for query in queries)
        search_times.append((time.perf_counter() - start) * 1000.0)

    return {
        "build_ms_median": statistics.median(build_times),
        "search_ms_median": statistics.median(search_times),
        "hits_total": hits_total,
    }


def run_rust_benchmark() -> dict[str, float | int]:
    if not RUST_BIN.exists():
        subprocess.run(
            [
                "cargo",
                "build",
                "--release",
                "--manifest-path",
                str(RUST_DIR / "Cargo.toml"),
            ],
            check=True,
        )
    result = subprocess.run(
        [
            str(RUST_BIN),
            "benchmark",
            "--corpus",
            str(CORPUS),
            "--queries",
            str(QUERIES),
            "--iterations",
            str(ITERATIONS),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def main() -> int:
    TMP.mkdir(parents=True, exist_ok=True)
    corpus = generate_corpus(LINES)
    queries = generate_queries(QUERY_COUNT)
    CORPUS.write_text("\n".join(corpus) + "\n", encoding="utf-8")
    QUERIES.write_text("\n".join(queries) + "\n", encoding="utf-8")

    rust = run_rust_benchmark()
    python = python_benchmark(corpus, queries, ITERATIONS)

    if rust["hits_total"] != python["hits_total"]:
        print(
            "parity failure: Rust and Python returned different hit counts "
            f"({rust['hits_total']} vs {python['hits_total']})",
            file=sys.stderr,
        )
        return 1

    build_speedup = python["build_ms_median"] / rust["build_ms_median"]
    search_speedup = python["search_ms_median"] / rust["search_ms_median"]

    summary = {
        "lines": LINES,
        "queries": QUERY_COUNT,
        "iterations": ITERATIONS,
        "rust": rust,
        "python": python,
        "speedup_build": build_speedup,
        "speedup_search": search_speedup,
    }
    RESULTS.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    print(f"corpus: {LINES:,} lines, {QUERY_COUNT} queries, {ITERATIONS} iterations")
    print()
    print(f"{'component':<10} {'build ms':>12} {'search ms':>12} {'hits':>8}")
    print(f"{'Rust':<10} {rust['build_ms_median']:>12.2f} {rust['search_ms_median']:>12.2f} {rust['hits_total']:>8}")
    print(f"{'Python':<10} {python['build_ms_median']:>12.2f} {python['search_ms_median']:>12.2f} {python['hits_total']:>8}")
    print()
    print(f"build speedup (Python/Rust): {build_speedup:.2f}x")
    print(f"search speedup (Python/Rust): {search_speedup:.2f}x")
    print(f"results: {RESULTS.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
