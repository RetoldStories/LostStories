//! Step `challenges`: the mission definitions the server embedded in its
//! answers (game data only).
//!
//! Every row of a `user*ChallengeList` model (`userTotalChallengeList`, ...)
//! carries the full `challenge` object of its mission: the bean it counts,
//! the count, the reward and, for chained missions, `requiredChallengeId`.
//! Only those objects are kept, never the account's progress around them
//! (`clearedCount`, `clearedAt`, `receivedAt`). Sources: the cache copies and
//! the split captures (`<folder>/*.response.json`). Where two sources have
//! one id, the object with more fields wins, then the later source. Ids
//! repeat across the lists, so the definitions are kept by list.
//!
//! Writes `<out>/challenges.json` (`{model: {challengeId: challenge}}`).
//!
//! This is the port of `offline_server/prepare/challenges.py`, which stays
//! the reference: the tests below run both and compare the file and the
//! printed line. A mission whose id is not an integer is left out here;
//! Python would keep it under that key.

use std::collections::BTreeMap;
use std::fmt;
use std::path::{Path, PathBuf};

use serde_json::{Map, Value};

use super::json;
use super::quests::{each_cache_answer, each_capture_answer};
use super::webcache;

#[derive(Debug, thiserror::Error)]
pub enum Error {
  #[error("{}: {source}", .path.display())]
  Io {
    path: PathBuf,
    source: std::io::Error,
  },

  #[error(transparent)]
  Cache(#[from] webcache::Error),

  #[error(transparent)]
  Json(#[from] serde_json::Error),
}

/// The missions by list (the model's name) and id.
type Found = BTreeMap<String, BTreeMap<i64, Map<String, Value>>>;

/// The line `offline-server prepare` prints.
#[derive(Debug, PartialEq)]
pub struct Summary(Vec<(String, usize)>);

impl fmt::Display for Summary {
  fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
    let counts: Vec<String> = self
      .0
      .iter()
      .map(|(model, count)| format!("{model} {count}"))
      .collect();
    write!(f, "  {}", counts.join(", "))
  }
}

/// Add the missions of one answer: of two with one id, the one with more
/// fields wins, then the later one.
fn collect(answer: &Value, found: &mut Found) {
  let Value::Object(models) = answer else {
    return;
  };
  for (model, rows) in models {
    let Value::Array(rows) = rows else {
      continue;
    };
    if !(model.starts_with("user") && model.ends_with("ChallengeList")) {
      continue;
    }
    for row in rows {
      let Some(Value::Object(challenge)) = row.get("challenge") else {
        continue;
      };
      let Some(id) = challenge.get("id").and_then(Value::as_i64) else {
        continue;
      };
      let known = found.entry(model.clone()).or_default();
      if challenge.len() >= known.get(&id).map_or(0, Map::len) {
        known.insert(id, challenge.clone());
      }
    }
  }
}

/// Collect the missions from the cache `copies` and the `captures` folders
/// (each read without its subfolders), and write them to `out`.
///
/// # Errors
///
/// When a cache cannot be read or the file cannot be written.
pub fn build(
  out: &Path,
  copies: &[PathBuf],
  captures: &[PathBuf],
) -> Result<Summary, Error> {
  let mut found = Found::new();
  each_cache_answer(copies, |answer| {
    collect(answer, &mut found)
  })?;
  each_capture_answer(captures, |answer| {
    collect(answer, &mut found)
  });
  std::fs::create_dir_all(out).map_err(|source| Error::Io {
    path: out.to_path_buf(),
    source,
  })?;
  let ordered: Map<String, Value> = found
    .iter()
    .map(|(model, by_id)| {
      (
        model.clone(),
        Value::Object(
          by_id
            .iter()
            .map(|(id, challenge)| {
              (
                id.to_string(),
                Value::Object(challenge.clone()),
              )
            })
            .collect(),
        ),
      )
    })
    .collect();
  let path = out.join("challenges.json");
  std::fs::write(&path, json::to_string(&ordered)?).map_err(|source| {
    Error::Io {
      path,
      source,
    }
  })?;
  Ok(Summary(
    found
      .into_iter()
      .map(|(model, by_id)| (model, by_id.len()))
      .collect(),
  ))
}

#[cfg(test)]
mod tests {
  use super::*;
  use crate::bootstrap::quests::capture_folders;
  use crate::bootstrap::tests::{python_available, run_python, server_dir};
  use crate::bootstrap::web_files::tests::make_copy;

  /// Write `content` to `root/name`, with its folders.
  fn put(root: &Path, name: &str, content: &str) {
    let file = root.join(name);
    std::fs::create_dir_all(file.parent().unwrap()).unwrap();
    std::fs::write(file, content).unwrap();
  }

  /// Both implementations on the inputs must write the same file and print
  /// the same line. `None` without Python.
  fn assert_same_as_python(
    copies: &[PathBuf],
    captures: &[PathBuf],
    scratch: &Path,
  ) -> Option<Summary> {
    if !python_available() {
      eprintln!("skipped: no Python environment");
      return None;
    }
    let script = "import sys\nfrom pathlib import Path\n\
                  from offline_server.prepare import challenges\n\
                  out, n_copies = Path(sys.argv[1]), int(sys.argv[2])\n\
                  paths = [Path(a) for a in sys.argv[3:]]\n\
                  challenges.main(out, paths[:n_copies], paths[n_copies:])";
    let (rust_out, python_out) = (
      scratch.join("rust"),
      scratch.join("python"),
    );
    let n_copies = copies.len().to_string();
    let args: Vec<&Path> = [python_out.as_path(), Path::new(&n_copies)]
      .into_iter()
      .chain(copies.iter().map(PathBuf::as_path))
      .chain(captures.iter().map(PathBuf::as_path))
      .collect();
    let printed = run_python(script, &args);
    let summary = build(&rust_out, copies, captures).unwrap();
    assert_eq!(format!("{summary}\n"), printed);
    assert_eq!(
      std::fs::read(rust_out.join("challenges.json")).unwrap(),
      std::fs::read(python_out.join("challenges.json")).unwrap(),
    );
    Some(summary)
  }

  /// A row as the answers carry it: progress around a mission.
  fn row(id: i64, extra: &str) -> String {
    format!(
      r#"{{"challengeId": {id}, "clearedCount": 3, "challenge": {{"id": {id}, "bean": "B", "count": 5,
        "displayName": "ミ\t{id}"{extra}}}}}"#
    )
  }

  /// One id in several lists and sources (more fields win, a tie goes to the
  /// later source), rows without a usable mission, models that are no
  /// challenge list, folders in mixed case, files that are no JSON, a cache
  /// entry that is not an `/api/` answer.
  #[test]
  fn the_file_equals_the_python_one_on_awkward_inputs() {
    let tmp = tempfile::tempdir().unwrap();
    let copies_root = tmp.path().join("copies");
    let answer = format!(
      r#"{{"userTotalChallengeList": [{a}, {b}, {{"challengeId": 9}},
          {{"challenge": {{}}}}, {{"challenge": {{"bean": "no id"}}}}],
        "userBeginnerChallengeList": [{a}],
        "userCardList": [{a}], "userDailyChallengeList": 5,
        "challengeList": [{a}]}}"#,
      a = row(10, ""),
      b = row(11, r#", "requiredChallengeId": 10"#)
    );
    let copy = make_copy(
      &copies_root,
      "a",
      &[
        (
          "https://app.lost-stories.net/api/page/MissionTop",
          5,
          answer.as_bytes(),
        ),
        (
          "https://app.lost-stories.net/web/x.js",
          5,
          b"{\"userTotalChallengeList\": []}",
        ),
        (
          "https://app.lost-stories.net/api/bad",
          5,
          b"{no json",
        ),
      ],
    );
    let captures = tmp.path().join("captures");
    put(
      &captures,
      "B/1.response.json",
      &format!(
        r#"{{"userTotalChallengeList": [{}]}}"#,
        row(10, r#", "extra": 2"#)
      ),
    );
    put(
      &captures,
      "a/2.RESPONSE.JSON",
      &format!(
        r#"{{"userWeeklyChallengeList": [{}]}}"#,
        row(12, "")
      ),
    );
    put(
      &captures,
      "a/3.response.json",
      &format!(
        r#"[{{"userTotalChallengeList": [{}]}}]"#,
        row(13, "")
      ),
    );
    put(
      &captures,
      "a/bad.response.json",
      "{nope",
    );
    put(
      &captures,
      "a/deep/4.response.json",
      &format!(
        r#"{{"userTotalChallengeList": [{}]}}"#,
        row(77, "")
      ),
    );
    let folders = capture_folders(&[captures]);
    if let Some(summary) = assert_same_as_python(&[copy], &folders, tmp.path())
    {
      assert_eq!(
        summary.to_string(),
        "  userBeginnerChallengeList 1, userTotalChallengeList 2, \
         userWeeklyChallengeList 1"
      );
    }
  }

  /// The cache copies and captures of this PC (read-only); the output goes
  /// to scratch.
  #[test]
  fn the_file_equals_the_python_one_on_the_real_data() {
    let Ok(config) =
      cgls_server_common::config::load(&server_dir().join("server.toml"))
    else {
      eprintln!("skipped: no server.toml");
      return;
    };
    let copies = config
      .prepare
      .cache_copies
      .as_deref()
      .and_then(|root| webcache::copies(root).ok())
      .unwrap_or_default();
    let folders = capture_folders(&config.prepare.captures);
    if copies.is_empty() && folders.is_empty() {
      eprintln!("skipped: no cache copies and no captures");
      return;
    }
    let tmp = tempfile::tempdir().unwrap();
    if let Some(summary) = assert_same_as_python(&copies, &folders, tmp.path())
    {
      assert!(!summary.0.is_empty());
    }
  }
}
