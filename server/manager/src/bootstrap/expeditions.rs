//! Step `expeditions`: the expedition area definitions the server embedded
//! in its answers (game data only).
//!
//! Every row of `userExpeditionAreaList` carries the full `area` object
//! (name, comment, schedule, event). Only those objects are kept, never the
//! account's state around them (`status`, `startedAt`, `clearedAt`).
//! Sources: the cache copies and the split captures
//! (`<folder>/*.response.json`). Where two sources have one area, the
//! object with more fields wins, then the later source.
//!
//! Writes `<out>/expedition_areas.json` (`{areaId: area}`).
//!
//! This is the port of `offline_server/prepare/expeditions.py`, which stays
//! the reference: the tests below run both and compare the file and the
//! printed line. An area whose id is not an integer is left out here;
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

/// The areas by id.
type Found = BTreeMap<i64, Map<String, Value>>;

/// The line `offline-server prepare` prints.
#[derive(Debug, PartialEq)]
pub struct Summary {
  areas: usize,
}

impl fmt::Display for Summary {
  fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
    write!(f, "  areas {}", self.areas)
  }
}

/// Add the areas of one answer: of two with one id, the one with more
/// fields wins, then the later one.
fn collect(answer: &Value, found: &mut Found) {
  let Some(Value::Array(rows)) = answer.get("userExpeditionAreaList") else {
    return;
  };
  for row in rows {
    let Some(Value::Object(area)) = row.get("area") else {
      continue;
    };
    let Some(id) = area.get("areaId").and_then(Value::as_i64) else {
      continue;
    };
    if area.len() >= found.get(&id).map_or(0, Map::len) {
      found.insert(id, area.clone());
    }
  }
}

/// Collect the areas from the cache `copies` and the `captures` folders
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
    .map(|(id, area)| {
      (
        id.to_string(),
        Value::Object(area.clone()),
      )
    })
    .collect();
  let path = out.join("expedition_areas.json");
  std::fs::write(&path, json::to_string(&ordered)?).map_err(|source| {
    Error::Io {
      path,
      source,
    }
  })?;
  Ok(Summary {
    areas: found.len(),
  })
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
                  from offline_server.prepare import expeditions\n\
                  out, n_copies = Path(sys.argv[1]), int(sys.argv[2])\n\
                  paths = [Path(a) for a in sys.argv[3:]]\n\
                  expeditions.main(out, paths[:n_copies], paths[n_copies:])";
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
      std::fs::read(rust_out.join("expedition_areas.json")).unwrap(),
      std::fs::read(python_out.join("expedition_areas.json")).unwrap(),
    );
    Some(summary)
  }

  /// A row as the answers carry it: state around an area.
  fn row(id: i64, extra: &str) -> String {
    format!(
      r#"{{"areaId": {id}, "status": "OPEN", "area": {{"areaId": {id}, "name": "エ\t{id}"{extra}}}}}"#
    )
  }

  /// One area in several sources (more fields win, a tie goes to the later
  /// source), rows without a usable area, answers without the list, folders
  /// in mixed case, files that are no JSON, a cache entry that is not an
  /// `/api/` answer.
  #[test]
  fn the_file_equals_the_python_one_on_awkward_inputs() {
    let tmp = tempfile::tempdir().unwrap();
    let copies_root = tmp.path().join("copies");
    let answer = format!(
      r#"{{"userExpeditionAreaList": [{a}, {b}, {{"areaId": 9}},
          {{"area": {{}}}}, {{"area": {{"name": "no id"}}}}],
        "userCardList": [{a}]}}"#,
      a = row(183, ""),
      b = row(184, r#", "event": 7"#)
    );
    let copy = make_copy(
      &copies_root,
      "a",
      &[
        (
          "https://app.lost-stories.net/api/page/ExpeditionTop",
          5,
          answer.as_bytes(),
        ),
        (
          "https://app.lost-stories.net/web/x.js",
          5,
          b"{\"userExpeditionAreaList\": []}",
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
        r#"{{"userExpeditionAreaList": [{}]}}"#,
        row(183, r#", "extra": 2"#)
      ),
    );
    put(
      &captures,
      "a/2.RESPONSE.JSON",
      &format!(
        r#"{{"userExpeditionAreaList": [{}]}}"#,
        row(185, "")
      ),
    );
    put(
      &captures,
      "a/3.response.json",
      &format!(
        r#"[{{"userExpeditionAreaList": [{}]}}]"#,
        row(186, "")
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
        r#"{{"userExpeditionAreaList": [{}]}}"#,
        row(77, "")
      ),
    );
    let folders = capture_folders(&[captures]);
    if let Some(summary) = assert_same_as_python(&[copy], &folders, tmp.path())
    {
      assert_eq!(summary.to_string(), "  areas 3");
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
      assert!(summary.areas > 0);
    }
  }
}
