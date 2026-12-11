use std::fs;
use std::path::PathBuf;
use std::process::Command;

fn temp_file(name: &str, contents: &str) -> PathBuf {
    let path = std::env::temp_dir().join(format!("note-search-{}-{}", std::process::id(), name));
    fs::write(&path, contents).unwrap();
    path
}

#[test]
fn index_reports_counts() {
    let corpus = temp_file(
        "index.txt",
        "rust and python\nrust rocks\npython rocks\nnothing here\n",
    );
    let output = Command::new(env!("CARGO_BIN_EXE_note-search"))
        .arg("index")
        .arg(&corpus)
        .output()
        .unwrap();

    assert!(output.status.success());
    let json: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(json["lines"], 4);
    assert_eq!(json["unique_tokens"], 6);
}

#[test]
fn search_returns_sorted_hits() {
    let corpus = temp_file(
        "search.txt",
        "rust and python\nrust rocks\npython rocks\nnothing here\n",
    );
    let output = Command::new(env!("CARGO_BIN_EXE_note-search"))
        .args(["search", "rust python", "--corpus"])
        .arg(&corpus)
        .output()
        .unwrap();

    assert!(output.status.success());
    let json: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    let hits = json["hits"].as_array().unwrap();
    assert_eq!(hits.len(), 3);
    assert_eq!(hits[0]["line"], 1);
    assert_eq!(hits[0]["score"], 2);
    assert_eq!(hits[1]["line"], 2);
    assert_eq!(hits[2]["line"], 3);
    assert_eq!(hits[2]["score"], 1);
}

#[test]
fn benchmark_prints_medians() {
    let corpus = temp_file(
        "bench-corpus.txt",
        "rust python\nrust rocks\npython rocks\n",
    );
    let queries = temp_file("bench-queries.txt", "rust\npython\nrust python\n");
    let output = Command::new(env!("CARGO_BIN_EXE_note-search"))
        .args(["benchmark", "--corpus"])
        .arg(&corpus)
        .args(["--queries"])
        .arg(&queries)
        .args(["--iterations", "2"])
        .output()
        .unwrap();

    assert!(output.status.success());
    let json: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(json["lines"], 3);
    assert_eq!(json["queries"], 3);
    assert_eq!(json["iterations"], 2);
    assert!(json["build_ms_median"].as_f64().unwrap() >= 0.0);
    assert!(json["search_ms_median"].as_f64().unwrap() >= 0.0);
}

#[test]
fn invalid_arguments_exit_with_usage_code() {
    let output = Command::new(env!("CARGO_BIN_EXE_note-search"))
        .args(["search", "rust"])
        .output()
        .unwrap();

    assert_eq!(output.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&output.stderr).contains("usage"));
}
