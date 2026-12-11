# Day 4 — Rust Execution Foundation

**Date:** 2026-12-11 (IST)
**Status:** Complete; pushed to GitHub (`main` @ `090aceb`).
**Module:** `rust/note-search` — a minimal in-memory text search component
(tokenizer + inverted index) with a CLI, tests, and a measured comparison
against a Python baseline.

**Evidence:** `rust/note-search/` (library, CLI, integration tests, `Cargo.lock`),
`scripts/benchmark_note_search.py`, this document. `cargo fmt --check` is clean;
`cargo test` passes 8 tests (4 library + 4 CLI); the release build succeeds.
The benchmark compares 20,000 lines and 200 queries over 3 iterations.

## 1. Result

- A working Rust component: tokenize text into lowercase alphanumeric tokens,
  build an inverted index, and return OR-query hits scored by the number of
  distinct query tokens found. Hits are sorted by score descending, then line
  number ascending.
- A CLI with three commands:
  - `index <corpus>` — JSON line/token counts.
  - `search <query> --corpus <corpus>` — JSON hits.
  - `benchmark --corpus <corpus> --queries <queries> [--iterations N]` — JSON
    median build/search timings.
- 8 Rust tests pass: tokenizer, index/search scoring/sorting, empty query,
  index counts, plus CLI tests for `index`, `search`, `benchmark`, and invalid
  arguments (exit code 2 with a usage message).
- `cargo fmt --check` clean; release build clean.
- A Python benchmark script generates a deterministic corpus/queries, runs the
  Rust release binary and a fair Python inverted-index baseline, checks hit-count
  parity, and prints/saves the comparison.

**Measured run (final):**

| Component | Build median | Search median | Hits |
| --- | ---: | ---: | ---: |
| Rust | 102.88 ms | 87.02 ms | 450,809 |
| Python | 197.51 ms | 476.52 ms | 450,809 |

Build speedup (Python/Rust): **1.92x**. Search speedup: **5.48x**. Hit counts
match exactly (parity check passed). The benchmark uses 20,000 lines, 200
queries, 3 iterations, release builds, in-process timings, and excludes process
startup. These are synthetic-corpus results on this machine; rerun for variance.

## 2. What was built

### `rust/note-search/src/lib.rs`

- `tokenize(text)` — lowercases and splits on non-alphanumeric characters;
  empty tokens are dropped. Underscores are separators.
- `Index` — inverted index from `token -> 0-based line indices`, deduplicated
  per line, with line and unique-token counts.
- `Index::search(query)` — OR semantics, distinct query tokens, score = number
  of distinct tokens found, sorted by score then line.
- Unit tests for tokenization, scoring/sorting, empty queries, and counts.

### `rust/note-search/src/main.rs`

- `parse_args` handles positional arguments, `--corpus`, `--queries`, and
  `--iterations` (default 3; must be > 0).
- `index` reads a corpus, builds the index, and prints `{"lines": N,
  "unique_tokens": M}`.
- `search` reads a corpus, builds the index, and prints `{"query": "...",
  "hits": [{"line": L, "score": S}, ...]}`.
- `benchmark` builds the index once per iteration, runs all queries, and prints
  median build/search times plus the last iteration's total hit count.
- CLI errors print to stderr and exit with code 2; `--help` prints usage.

### `rust/note-search/tests/cli.rs`

- Integration tests using Cargo's `CARGO_BIN_EXE_note-search`: index counts,
  sorted search hits, benchmark JSON shape, and invalid-argument exit code.
- Tests write temporary corpus/query files under the system temp directory;
  they are temp-only and git-ignored. Cleanup is listed under known gaps.

### `rust/note-search/Cargo.toml` / `Cargo.lock`

- Package `note-search` 0.1.0, edition 2021, `publish = false`.
- Dependency: `serde_json = "1"`; no other runtime dependencies.
- `Cargo.lock` is committed for reproducible builds.

### `scripts/benchmark_note_search.py`

- Generates a deterministic 20,000-line corpus (vocabulary `word000`–`word199`,
  8–16 words/line) and 200 queries (1–3 terms), seeded for reproducibility.
- Builds the Rust release binary if missing, runs 3 iterations, and computes
  medians.
- Python baseline: regex tokenizer, `defaultdict` inverted index, OR search with
  the same scoring/sorting. It is a fair implementation, not a naive linear scan.
- Checks hit-count parity; prints a table and speedups; writes
  `tmp/note-search-benchmark.json` (git-ignored).

## 3. Acceptance criteria

| # | Criterion | Evidence | Result |
| --- | --- | --- | --- |
| 1 | Minimal, justified Rust component | `rust/note-search` library + CLI | met |
| 2 | Build/test/format clean | `cargo fmt --check`; `cargo test` 8 passed; release build | met |
| 3 | Benchmark vs Python | `scripts/benchmark_note_search.py`; parity; 1.92x build / 5.48x search | met |
| 4 | Docs/tracker/roadmap/README/setup/AGENTS updated | this doc + files | met |
| 5 | Commit + push to GitHub | Day 4 commit; `origin/main` @ Day 4 commit | met after push |

## 4. Verification evidence

**Rust**

```
cd rust/note-search
cargo fmt --check          # clean
cargo test                 # 8 passed; 0 failed
cargo build --release      # finished
```

Sample CLI output:

```
$ note-search index tmp/rust-sample.txt
{"lines":4,"unique_tokens":6}

$ note-search search "rust python" --corpus tmp/rust-sample.txt
{"hits":[{"line":1,"score":2},{"line":2,"score":1},{"line":3,"score":1}],"query":"rust python"}
```

**Benchmark**

```
.venv\Scripts\python.exe scripts/benchmark_note_search.py
corpus: 20,000 lines, 200 queries, 3 iterations

component      build ms    search ms     hits
Rust             102.88        87.02   450809
Python           197.51       476.52   450809

build speedup (Python/Rust): 1.92x
search speedup (Python/Rust): 5.48x
```

The parity check compares Rust's total hit count with the Python baseline's;
both are 450,809. The script writes `tmp/note-search-benchmark.json`.

**Scope guard**

- New files only under `rust/note-search/`, `scripts/benchmark_note_search.py`,
  and the Day 4 docs/tracker/README/setup/AGENTS updates.
- `rust/note-search/target/` is git-ignored by the root `.gitignore`
  (`target/`); `Cargo.lock` is tracked.
- No secrets; no `.env` changes.

## 5. Decisions

1. **Hot path first.** The first Rust component is search, not an async worker
   or sandbox. The architecture lists hot paths, isolated workers, and
   sandboxed execution; this module establishes the build/test/benchmark
   workflow and a measured hot-path candidate. Days 5 and 7/9 cover
   infrastructure and integration.
2. **Minimal dependency surface.** `serde_json` only; the tokenizer/index are
   stdlib. This keeps the build fast and the component easy to audit.
3. **Release benchmark, debug tests.** The benchmark uses `cargo build --release`;
   tests use the debug profile. Process startup is excluded; timings are
   in-process build/search medians.
4. **Fair Python baseline.** The baseline is a real inverted index with the same
   tokenization/scoring semantics, not a linear scan. Parity is checked on hit
   counts.
5. **Synthetic corpus.** 20,000 lines / 200 queries / 3 iterations is enough to
   demonstrate a signal without pretending to model real Obsidian notes. A
   real-corpus benchmark is a later calibration.
6. **CLI-first integration.** The component is a library + JSON CLI, so the
   Python core can call it via subprocess or, later, an in-process/HTTP bridge
   without a hard dependency.

## 6. Known gaps / next

- No persisted index file, fuzzy/typo search, semantic similarity, concurrency,
  or incremental updates. Those belong to later retrieval work (Day 9) and
  infrastructure (Day 5).
- The CLI is not yet wired into the Python core service or Obsidian; integration
  is a later step (Day 7/9).
- The benchmark leaves temp files under the system temp directory from the CLI
  tests; the script's own inputs/results are under `tmp/` (git-ignored). Add
  cleanup if temp hygiene becomes a concern.
- The benchmark is a single synthetic run; rerun and calibrate with real notes
  before treating the speedup as a general promise.

## 7. Reproduce

```powershell
# from the repository root
cargo build --release --manifest-path rust/note-search/Cargo.toml
cargo test --manifest-path rust/note-search/Cargo.toml
cargo fmt --check --manifest-path rust/note-search/Cargo.toml
.venv\Scripts\python.exe scripts/benchmark_note_search.py
```

Rust 1.89.0 is installed. The root `.gitignore` already ignores `target/`;
`Cargo.lock` is tracked. The benchmark writes only under `tmp/`.

## 8. Next

Day 5 — Local infrastructure: Docker Compose (or a documented fallback),
volumes, health checks, and recovery. The Rust component stays a library/CLI
until the infrastructure and integration days need it.
