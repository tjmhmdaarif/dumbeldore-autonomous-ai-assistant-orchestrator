//! CLI for the `note-search` component.
//!
//! Commands:
//! - `index <corpus>` — print corpus/token counts as JSON.
//! - `search <query> --corpus <corpus>` — print hits as JSON.
//! - `benchmark --corpus <corpus> --queries <queries> [--iterations N]` —
//!   print median build/search timings as JSON.

use std::env;
use std::fs;
use std::path::Path;
use std::process::ExitCode;
use std::time::Instant;

use note_search::Index;
use serde_json::json;

fn read_lines(path: &Path) -> Result<Vec<String>, String> {
    let text = fs::read_to_string(path)
        .map_err(|error| format!("cannot read {}: {error}", path.display()))?;
    Ok(text.lines().map(|line| line.to_string()).collect())
}

struct Options {
    positional: Vec<String>,
    corpus: Option<String>,
    queries: Option<String>,
    iterations: usize,
}

fn parse_args(args: &[String]) -> Result<Options, String> {
    let mut positional = Vec::new();
    let mut corpus = None;
    let mut queries = None;
    let mut iterations = 3usize;
    let mut index = 0usize;

    while index < args.len() {
        match args[index].as_str() {
            "--corpus" => {
                index += 1;
                corpus = Some(
                    args.get(index)
                        .ok_or_else(|| "--corpus requires a path".to_string())?
                        .clone(),
                );
            }
            "--queries" => {
                index += 1;
                queries = Some(
                    args.get(index)
                        .ok_or_else(|| "--queries requires a path".to_string())?
                        .clone(),
                );
            }
            "--iterations" => {
                index += 1;
                let raw = args
                    .get(index)
                    .ok_or_else(|| "--iterations requires a value".to_string())?;
                iterations = raw
                    .parse()
                    .map_err(|_| format!("invalid --iterations value: {raw}"))?;
                if iterations == 0 {
                    return Err("--iterations must be greater than zero".to_string());
                }
            }
            flag if flag.starts_with('-') => return Err(format!("unknown option: {flag}")),
            value => positional.push(value.to_string()),
        }
        index += 1;
    }

    Ok(Options {
        positional,
        corpus,
        queries,
        iterations,
    })
}

fn cmd_index(args: &[String]) -> Result<(), String> {
    let options = parse_args(args)?;
    if !options.positional.is_empty() && options.corpus.is_some() {
        return Err("use either a positional corpus or --corpus, not both".to_string());
    }
    let corpus = options
        .positional
        .first()
        .or(options.corpus.as_ref())
        .ok_or_else(|| "usage: note-search index <corpus>".to_string())?;
    let lines = read_lines(Path::new(corpus))?;
    let index = Index::build(&lines);
    println!(
        "{}",
        serde_json::to_string(&json!({
            "lines": index.lines(),
            "unique_tokens": index.unique_tokens(),
        }))
        .map_err(|error| error.to_string())?
    );
    Ok(())
}

fn cmd_search(args: &[String]) -> Result<(), String> {
    let options = parse_args(args)?;
    if options.positional.len() != 1 {
        return Err("usage: note-search search <query> --corpus <corpus>".to_string());
    }
    let query = &options.positional[0];
    let corpus = options
        .corpus
        .as_ref()
        .ok_or_else(|| "usage: note-search search <query> --corpus <corpus>".to_string())?;
    let lines = read_lines(Path::new(corpus))?;
    let index = Index::build(&lines);
    let hits = index.search(query);
    let hits_json: Vec<_> = hits
        .iter()
        .map(|hit| json!({ "line": hit.line, "score": hit.score }))
        .collect();
    println!(
        "{}",
        serde_json::to_string(&json!({
            "query": query,
            "hits": hits_json,
        }))
        .map_err(|error| error.to_string())?
    );
    Ok(())
}

fn median(values: &[f64]) -> f64 {
    let mut sorted = values.to_vec();
    sorted.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
    let middle = sorted.len() / 2;
    if sorted.len() % 2 == 1 {
        sorted[middle]
    } else {
        (sorted[middle - 1] + sorted[middle]) / 2.0
    }
}

fn cmd_benchmark(args: &[String]) -> Result<(), String> {
    let options = parse_args(args)?;
    if !options.positional.is_empty() {
        return Err("benchmark takes no positional arguments".to_string());
    }
    let corpus = options.corpus.as_ref().ok_or_else(|| {
        "usage: note-search benchmark --corpus <corpus> --queries <queries>".to_string()
    })?;
    let queries = options.queries.as_ref().ok_or_else(|| {
        "usage: note-search benchmark --corpus <corpus> --queries <queries>".to_string()
    })?;

    let lines = read_lines(Path::new(corpus))?;
    let queries = read_lines(Path::new(queries))?
        .into_iter()
        .map(|line| line.trim().to_string())
        .filter(|line| !line.is_empty())
        .collect::<Vec<_>>();
    if queries.is_empty() {
        return Err("--queries contains no non-empty lines".to_string());
    }

    let mut build_times = Vec::with_capacity(options.iterations);
    let mut search_times = Vec::with_capacity(options.iterations);
    let mut hits_total = 0usize;
    for _ in 0..options.iterations {
        let start = Instant::now();
        let index = Index::build(&lines);
        build_times.push(start.elapsed().as_secs_f64() * 1000.0);

        let start = Instant::now();
        hits_total = 0;
        for query in &queries {
            hits_total += index.search(query).len();
        }
        search_times.push(start.elapsed().as_secs_f64() * 1000.0);
    }

    println!(
        "{}",
        serde_json::to_string(&json!({
            "lines": lines.len(),
            "queries": queries.len(),
            "iterations": options.iterations,
            "build_ms_median": median(&build_times),
            "search_ms_median": median(&search_times),
            "hits_total": hits_total,
        }))
        .map_err(|error| error.to_string())?
    );
    Ok(())
}

fn print_help() {
    println!("note-search — minimal in-memory text search");
    println!();
    println!("Usage:");
    println!("  note-search index <corpus>");
    println!("  note-search search <query> --corpus <corpus>");
    println!("  note-search benchmark --corpus <corpus> --queries <queries> [--iterations N]");
}

fn main() -> ExitCode {
    let args: Vec<String> = env::args().skip(1).collect();
    let result = match args.first().map(String::as_str) {
        Some("index") => cmd_index(&args[1..]),
        Some("search") => cmd_search(&args[1..]),
        Some("benchmark") => cmd_benchmark(&args[1..]),
        Some("--help") | Some("help") | None => {
            print_help();
            Ok(())
        }
        Some(other) => Err(format!("unknown command: {other}")),
    };

    match result {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("error: {error}");
            ExitCode::from(2)
        }
    }
}
