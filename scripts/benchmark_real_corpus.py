#!/usr/bin/env python3
"""Benchmark the Rust `note-search` component on real text.

The synthetic benchmark (`benchmark_note_search.py`) proves the workflow on
20,000 generated lines. This script calibrates on real content: by default it
builds a corpus from the repository's own Markdown documentation
(`AGENTS.md`, `README.md`, `docs/**/*.md`) and uses real document lines as
queries, then runs the same Rust release binary and Python inverted-index
baseline.

Usage:
    python scripts/benchmark_real_corpus.py
    python scripts/benchmark_real_corpus.py --corpus path/to/notes --queries queries.txt

Results are written to `tmp/note-search-real-corpus.json` (git-ignored).
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUST_DIR = ROOT / "rust" / "note-search"
RUST_BIN = RUST_DIR / "target" / "release" / "note-search"
TMP = ROOT / "tmp"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from benchmark_note_search import build_index, search, tokenize  # noqa: E402

CORPUS_FILE = TMP / "note-search-real-corpus.txt"
QUERIES_FILE = TMP / "note-search-real-queries.txt"
RESULTS = TMP / "note-search-real-corpus.json"

DEFAULT_ITERATIONS = 3
DEFAULT_QUERY_COUNT = 120
DEFAULT_SEED = 20261212


def collect_corpus(path: Path) -> tuple[list[str], list[Path]]:
    """Collect non-empty lines from a file or a directory tree of Markdown."""
    if path.is_file():
        files = [path]
    else:
        files = sorted(
            p
            for p in path.rglob("*")
            if p.is_file() and p.suffix.lower() in {".md", ".txt"}
        )
    lines: list[str] = []
    seen: set[str] = set()
    for p in files:
        for raw in p.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw.strip()
            if not line or line in seen:
                continue
            seen.add(line)
            lines.append(line)
    return lines, files


def make_queries(lines: list[str], count: int, seed: int) -> list[str]:
    """Use real document lines as queries so vocabulary and length are real."""
    rng = random.Random(seed)
    candidates = [line for line in lines if len(tokenize(line)) >= 3]
    if len(candidates) < count:
        count = len(candidates)
    return rng.sample(candidates, count)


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


def run_rust_benchmark(corpus: Path, queries: Path, iterations: int) -> dict[str, float | int]:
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
            str(corpus),
            "--queries",
            str(queries),
            "--iterations",
            str(iterations),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--corpus",
        type=Path,
        default=None,
        help="Markdown/text file or directory (default: repo docs)",
    )
    parser.add_argument(
        "--queries",
        type=Path,
        default=None,
        help="File with one query per line (default: sampled real lines)",
    )
    parser.add_argument("--iterations", type=int, default=DEFAULT_ITERATIONS)
    parser.add_argument("--query-count", type=int, default=DEFAULT_QUERY_COUNT)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()

    if args.iterations <= 0:
        print("--iterations must be > 0", file=sys.stderr)
        return 2

    TMP.mkdir(parents=True, exist_ok=True)

    corpus_path = args.corpus or (ROOT / "docs")
    lines, files = collect_corpus(corpus_path)
    if not lines:
        print(f"no text found in {corpus_path}", file=sys.stderr)
        return 1

    if args.queries:
        queries = [
            line.strip()
            for line in args.queries.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    else:
        queries = make_queries(lines, args.query_count, args.seed)

    CORPUS_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    QUERIES_FILE.write_text("\n".join(queries) + "\n", encoding="utf-8")

    rust = run_rust_benchmark(CORPUS_FILE, QUERIES_FILE, args.iterations)
    python = python_benchmark(lines, queries, args.iterations)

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
        "corpus": {
            "source": str(corpus_path),
            "lines": len(lines),
            "files": len(files),
        },
        "queries": len(queries),
        "iterations": args.iterations,
        "rust": rust,
        "python": python,
        "speedup_build": build_speedup,
        "speedup_search": search_speedup,
    }
    RESULTS.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    print(f"corpus: {len(lines):,} real lines from {corpus_path}")
    print(f"queries: {len(queries)} real document lines | iterations: {args.iterations}")
    print()
    print(f"{'component':<10} {'build ms':>12} {'search ms':>12} {'hits':>8}")
    print(f"{'Rust':<10} {rust['build_ms_median']:>12.2f} {rust['search_ms_median']:>12.2f} {rust['hits_total']:>8}")
    print(f"{'Python':<10} {python['build_ms_median']:>12.2f} {python['search_ms_median']:>12.2f} {python['hits_total']:>8}")
    print()
    print(f"build speedup (Python/Rust): {build_speedup:.2f}x")
    print(f"search speedup (Python/Rust): {search_speedup:.2f}x")
    print(f"parity: hit counts match ({rust['hits_total']})")
    print(f"results: {RESULTS.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
