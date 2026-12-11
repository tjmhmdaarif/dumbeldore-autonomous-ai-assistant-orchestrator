//! Minimal in-memory text search: tokenizer + inverted index.
//!
//! This is the first Rust hot-path component for the Dumbeldore execution
//! foundation. It is deliberately small: alphanumeric tokens, case folding,
//! OR queries, and a score equal to the number of distinct query tokens found.

use std::collections::{HashMap, HashSet};

/// A search hit: 1-based line number and the number of distinct query tokens
/// found on that line.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SearchHit {
    pub line: usize,
    pub score: u32,
}

/// Tokenize text into lowercase alphanumeric words.
///
/// Underscores and all other non-alphanumeric characters are separators.
pub fn tokenize(text: &str) -> Vec<String> {
    text.split(|c: char| !c.is_alphanumeric())
        .filter(|token| !token.is_empty())
        .map(|token| token.to_lowercase())
        .collect()
}

/// Inverted index from tokenized lines.
#[derive(Debug, Clone, Default)]
pub struct Index {
    /// token -> 0-based line indices, deduplicated per line.
    postings: HashMap<String, Vec<usize>>,
    lines: usize,
}

impl Index {
    pub fn build(lines: &[String]) -> Self {
        let mut postings: HashMap<String, Vec<usize>> = HashMap::new();
        for (line_idx, line) in lines.iter().enumerate() {
            let unique: HashSet<String> = tokenize(line).into_iter().collect();
            for token in unique {
                postings.entry(token).or_default().push(line_idx);
            }
        }
        Self {
            postings,
            lines: lines.len(),
        }
    }

    pub fn lines(&self) -> usize {
        self.lines
    }

    pub fn unique_tokens(&self) -> usize {
        self.postings.len()
    }

    /// Search with OR semantics: every hit contains at least one query token.
    /// The score is the number of distinct query tokens found. Hits are sorted
    /// by score descending, then line number ascending.
    pub fn search(&self, query: &str) -> Vec<SearchHit> {
        let mut terms = tokenize(query);
        terms.sort();
        terms.dedup();
        if terms.is_empty() {
            return Vec::new();
        }

        let mut scores: HashMap<usize, u32> = HashMap::new();
        for term in &terms {
            if let Some(list) = self.postings.get(term) {
                for &line in list {
                    *scores.entry(line).or_insert(0) += 1;
                }
            }
        }

        let mut hits: Vec<SearchHit> = scores
            .into_iter()
            .map(|(line, score)| SearchHit {
                line: line + 1,
                score,
            })
            .collect();
        hits.sort_by(|a, b| b.score.cmp(&a.score).then(a.line.cmp(&b.line)));
        hits
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn lines(items: &[&str]) -> Vec<String> {
        items.iter().map(|item| item.to_string()).collect()
    }

    #[test]
    fn tokenizes_lowercase_and_splits() {
        assert_eq!(
            tokenize("Hello, world! hello"),
            vec!["hello", "world", "hello"]
        );
    }

    #[test]
    fn search_scores_and_sorts() {
        let index = Index::build(&lines(&[
            "rust and python",
            "rust rocks",
            "python rocks",
            "nothing here",
        ]));
        let hits = index.search("rust python");
        assert_eq!(hits.len(), 3);
        assert_eq!(hits[0].line, 1);
        assert_eq!(hits[0].score, 2);
        assert_eq!(hits[1].line, 2);
        assert_eq!(hits[2].line, 3);
        assert_eq!(hits[2].score, 1);
    }

    #[test]
    fn empty_query_has_no_hits() {
        let index = Index::build(&lines(&["rust"]));
        assert!(index.search("!!!").is_empty());
    }

    #[test]
    fn index_counts() {
        let index = Index::build(&lines(&["rust and python", "rust rocks"]));
        assert_eq!(index.lines(), 2);
        assert_eq!(index.unique_tokens(), 4);
    }
}
