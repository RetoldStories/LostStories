//! Step `battles`: the battle data of the captured quests.
//!
//! Writes one JSON file (`[content] battles`) with:
//! - `quests`: questId -> the `questData` of a captured `battle/start`
//!   answer (any `*.response.json` under the capture folders with a `battle`
//!   object; the last one seen per quest wins), with the `dropId`s of the
//!   run removed: the server rolls its own;
//! - `affiliationData`: the battle's affiliation list, from the same answers
//!   (a later empty one does not replace it).
//!
//! `questData` is the same on every run of a quest except for the drops
//! (verified: 917001 twice, `server/docs/47-battles.md`); `playerData`
//! follows the account and is not kept. The waves exist only in these
//! answers, so quests without a captured battle cannot be played yet.
//!
//! This is the port of `offline_server/prepare/battles.py`, which stays the
//! reference: the tests below run both and compare the file byte for byte.
//! Known difference, not in the real data: a lone surrogate escape in a
//! capture makes the file count as no JSON here, where Python reads it.

use std::collections::BTreeMap;
use std::fmt;
use std::path::{Path, PathBuf};

use serde_json::{Map, Value};

use super::{json, walk};

#[derive(Debug, thiserror::Error)]
pub enum Error {
  #[error("{}: {source}", .path.display())]
  Io {
    path: PathBuf,
    source: std::io::Error,
  },

  #[error("no battle found in {}", join(.0))]
  NoBattle(Vec<PathBuf>),

  #[error(transparent)]
  Json(#[from] serde_json::Error),
}

/// The paths as one comma-separated text.
fn join(paths: &[PathBuf]) -> String {
  paths
    .iter()
    .map(|path| path.display().to_string())
    .collect::<Vec<_>>()
    .join(", ")
}

/// The quests found and the last non-empty affiliation list.
struct Found {
  quests: BTreeMap<i64, Value>,
  affiliations: Value,
}

/// The ids of the quests written.
#[derive(Debug, PartialEq)]
pub struct Summary(Vec<i64>);

impl fmt::Display for Summary {
  /// The line `offline-server prepare` prints.
  fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
    write!(
      f,
      "{} quests with battle data: {:?}",
      self.0.len(),
      self.0
    )
  }
}

/// Collect the battles under the `captures` folders and write them to `out`.
///
/// # Errors
///
/// When a capture file cannot be read, nothing is found, or `out` cannot be
/// written.
pub fn build(captures: &[PathBuf], out: &Path) -> Result<Summary, Error> {
  let found = captures
    .iter()
    .flat_map(|root| {
      walk::sorted(root)
        .into_iter()
        .filter_map(Result::ok)
        .filter(|entry| {
          entry.file_type().is_file()
            && entry
              .file_name()
              .to_string_lossy()
              .to_lowercase()
              .ends_with(".response.json")
        })
    })
    .try_fold(
      Found {
        quests: BTreeMap::new(),
        affiliations: Value::Array(Vec::new()),
      },
      |found, entry| add_file(found, entry.path()),
    )?;
  if found.quests.is_empty() {
    return Err(Error::NoBattle(captures.to_vec()));
  }
  let ids: Vec<i64> = found.quests.keys().copied().collect();
  let quests: Map<String, Value> = found
    .quests
    .into_iter()
    .map(|(id, quest)| (id.to_string(), quest))
    .collect();
  let text = json::to_string(&Map::from_iter([
    (
      "quests".to_owned(),
      Value::Object(quests),
    ),
    (
      "affiliationData".to_owned(),
      found.affiliations,
    ),
  ]))?;
  let write = |source| Error::Io {
    path: out.to_path_buf(),
    source,
  };
  if let Some(folder) = out.parent() {
    std::fs::create_dir_all(folder).map_err(write)?;
  }
  std::fs::write(out, text).map_err(write)?;
  Ok(Summary(ids))
}

/// Add the battle in one capture file, if it holds one. A file that is not
/// JSON, or has no `battle.questData.questId`, adds nothing.
fn add_file(mut found: Found, path: &Path) -> Result<Found, Error> {
  let bytes = std::fs::read(path).map_err(|source| Error::Io {
    path: path.to_path_buf(),
    source,
  })?;
  let Ok(Value::Object(answer)) = serde_json::from_slice(&bytes) else {
    return Ok(found);
  };
  let Some(Value::Object(battle)) = answer.get("battle") else {
    return Ok(found);
  };
  let Some(Value::Object(quest_data)) = battle.get("questData") else {
    return Ok(found);
  };
  let Some(id) = quest_data.get("questId").and_then(Value::as_i64) else {
    return Ok(found);
  };
  found.quests.insert(id, without_drops(quest_data));
  if let Some(list) = battle.get("affiliationData").filter(|v| is_truthy(v)) {
    found.affiliations = list.clone();
  }
  Ok(found)
}

/// The truth value as in Python: empty, zero, false and null are false.
fn is_truthy(value: &Value) -> bool {
  match value {
    Value::Null => false,
    Value::Bool(flag) => *flag,
    Value::Number(number) => number.as_f64() != Some(0.0),
    Value::String(text) => !text.is_empty(),
    Value::Array(items) => !items.is_empty(),
    Value::Object(fields) => !fields.is_empty(),
  }
}

/// The quest data with every `dropId` removed from the events of its waves
/// (`waveData` and `waveEventData` become `[]` when they are missing).
fn without_drops(quest_data: &Map<String, Value>) -> Value {
  let waves = array(quest_data, "waveData")
    .iter()
    .map(|wave| {
      let Value::Object(wave) = wave else {
        return wave.clone();
      };
      let events = array(wave, "waveEventData")
        .iter()
        .map(|event| match event {
          Value::Object(fields) => Value::Object(
            fields
              .iter()
              .filter(|(key, _)| *key != "dropId")
              .map(|(key, value)| (key.clone(), value.clone()))
              .collect(),
          ),
          other => other.clone(),
        })
        .collect();
      let mut clean = wave.clone();
      clean.insert(
        "waveEventData".to_owned(),
        Value::Array(events),
      );
      Value::Object(clean)
    })
    .collect();
  let mut clean = quest_data.clone();
  clean.insert(
    "waveData".to_owned(),
    Value::Array(waves),
  );
  Value::Object(clean)
}

/// The array in a field, or none when it is missing or not an array.
fn array<'a>(object: &'a Map<String, Value>, name: &str) -> &'a [Value] {
  match object.get(name) {
    Some(Value::Array(items)) => items,
    _ => &[],
  }
}

#[cfg(test)]
mod tests {
  use super::*;
  use crate::bootstrap::tests::{python_available, run_python, server_dir};

  /// Write `content` to `root/name`, with its folders.
  fn put(root: &Path, name: &str, content: &[u8]) {
    let file = root.join(name);
    std::fs::create_dir_all(file.parent().unwrap()).unwrap();
    std::fs::write(file, content).unwrap();
  }

  /// A `battle/start` answer.
  fn answer(quest: &str, affiliation: &str) -> String {
    format!(
      r#"{{"x": 1, "battle": {{"questData": {quest}, "affiliationData": {affiliation}}}}}"#
    )
  }

  /// Both implementations on `captures` must write the same bytes and print
  /// the same line. `None` without a Python environment.
  fn assert_same_as_python(
    captures: &[PathBuf],
    scratch: &Path,
  ) -> Option<Summary> {
    if !python_available() {
      eprintln!("skipped: no Python environment");
      return None;
    }
    let script = "import sys\nfrom pathlib import Path\n\
                  from offline_server.prepare import battles\n\
                  battles.main([Path(a) for a in sys.argv[2:]], Path(sys.argv[1]))";
    let (rust_out, python_out) = (
      scratch.join("rust.json"),
      scratch.join("python.json"),
    );
    let args: Vec<&Path> = std::iter::once(python_out.as_path())
      .chain(captures.iter().map(PathBuf::as_path))
      .collect();
    let printed = run_python(script, &args);
    let summary = build(captures, &rust_out).unwrap();
    assert_eq!(format!("  {summary}\n"), printed);
    assert_eq!(
      std::fs::read(&rust_out).unwrap(),
      std::fs::read(&python_out).unwrap()
    );
    Some(summary)
  }

  /// Folders in mixed case (`a` before `B`), a quest in two files (the later
  /// one wins), drops, missing waves, an empty affiliation list after a good
  /// one, non-ASCII text and files that hold no battle.
  #[test]
  fn the_file_equals_the_python_one_on_awkward_captures() {
    let tmp = tempfile::tempdir().unwrap();
    let (one, two) = (
      tmp.path().join("one"),
      tmp.path().join("two"),
    );
    let waves = r#"{"questId": 424103, "name": "ロスト\n\"q\"", "waveData": [
      {"waveNo": 1, "waveEventData": [{"dropId": 5, "x": 1}, {"x": 2, "dropId": 6}]},
      {"waveNo": 2}]}"#;
    put(
      &one,
      "B/2.response.json",
      answer(waves, "[{\"id\": 1}]").as_bytes(),
    );
    put(
      &one,
      "a/deep/1.RESPONSE.JSON",
      answer(
        r#"{"questId": 424103, "waveData": [], "old": true}"#,
        "[{\"id\": 2}]",
      )
      .as_bytes(),
    );
    put(
      &one,
      "a/3.response.json",
      answer(r#"{"questId": 7}"#, "[]").as_bytes(),
    );
    put(
      &two,
      "9.response.json",
      answer(r#"{"questId": 2}"#, "null").as_bytes(),
    );
    put(&two, "bad.response.json", b"{not json");
    put(
      &two,
      "binary.response.json",
      b"\xff\xfe",
    );
    put(&two, "array.response.json", b"[1, 2]");
    put(
      &two,
      "string.response.json",
      br#"{"battle": "no"}"#,
    );
    put(
      &two,
      "noid.response.json",
      answer(r#"{"name": "x"}"#, "[1]").as_bytes(),
    );
    put(
      &two,
      "other.json",
      answer(r#"{"questId": 99}"#, "[1]").as_bytes(),
    );
    if let Some(summary) = assert_same_as_python(&[one, two], tmp.path()) {
      assert_eq!(summary, Summary(vec![2, 7, 424103]));
    }
  }

  /// The captures of this PC (read-only); the output goes to scratch.
  #[test]
  fn the_file_equals_the_python_one_on_the_real_captures() {
    let config =
      cgls_server_common::config::load(&server_dir().join("server.toml"));
    let Some(captures) = config.ok().map(|c| c.prepare.captures) else {
      eprintln!("skipped: no [prepare] captures");
      return;
    };
    if !captures.iter().any(|folder| folder.is_dir()) {
      eprintln!("skipped: no captures folder");
      return;
    }
    let tmp = tempfile::tempdir().unwrap();
    if let Some(summary) = assert_same_as_python(&captures, tmp.path()) {
      assert!(!summary.0.is_empty());
    }
  }
}
