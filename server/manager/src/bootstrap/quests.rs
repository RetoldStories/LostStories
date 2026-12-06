//! Step `quests`: the quest and chapter definitions the server embedded in
//! its answers (game data only).
//!
//! Every `userQuestList` row carries a full quest object (map, wave ids,
//! enemy ids, drops, story), every `userChapterList` row a chapter object
//! (part, title, number of stories and battles). Only those objects are
//! kept, never the account's progress fields around them (`questStatus`,
//! `clearedAt`, `maxDamage`, ...). Sources: the cache copies, the split
//! captures (`<folder>/*.response.json`) and the contributed quests. Where
//! two sources have one id, the object with more fields wins, then the later
//! source; a contributed one replaces ours only with more fields, since it
//! may be older than ours.
//!
//! Writes `<out>/quests.json` (questId -> quest), `<out>/quests.tsv` (one
//! summary row per quest) and `<out>/chapters.json` (chapterId -> chapter).
//!
//! This is the port of `offline_server/prepare/quests.py`, which stays the
//! reference: the tests below run both and compare the three files and the
//! printed line. An object whose id is not an integer is left out here;
//! Python would keep it under that key.

use std::collections::BTreeMap;
use std::fmt;
use std::path::{Path, PathBuf};

use serde_json::{Map, Value};

use super::json;
use super::python::py_text;
use super::webcache::{self, Cache};

/// The columns of `quests.tsv` that come from the quest itself.
const SUMMARY: [&str; 15] = [
  "questId",
  "questType",
  "eventId",
  "areaId",
  "locationId",
  "name",
  "startStoryNo",
  "mapDataNo",
  "fieldId",
  "enemyNum",
  "usedAtp",
  "recommendedStrength",
  "onlyStory",
  "requiredQuestId",
  "openDate",
];

/// The keys that make an object a quest, and a chapter.
const QUEST_KEYS: [&str; 2] = ["questId", "questType"];
const CHAPTER_KEYS: [&str; 3] = ["chapterId", "chapterType", "chapterNo"];

#[derive(Debug, thiserror::Error)]
pub enum Error {
  #[error("{}: {source}", .path.display())]
  Io {
    path: PathBuf,
    source: std::io::Error,
  },

  #[error("{}: {reason}", .path.display())]
  Contributed { path: PathBuf, reason: &'static str },

  #[error(transparent)]
  Cache(#[from] webcache::Error),

  #[error(transparent)]
  Json(#[from] serde_json::Error),
}

type Objects = BTreeMap<i64, Map<String, Value>>;

/// The quests and chapters found so far.
#[derive(Default)]
struct Found {
  quests: Objects,
  chapters: Objects,
}

/// The line `offline-server prepare` prints.
#[derive(Debug, PartialEq)]
pub struct Summary {
  quests: usize,
  chapters: usize,
}

impl fmt::Display for Summary {
  fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
    write!(
      f,
      "  quests {}, chapters {}",
      self.quests, self.chapters
    )
  }
}

/// Keep `object` under `id` unless it has fewer fields than what is there:
/// of two objects with one id, the one with more fields wins, then the later
/// one.
fn keep_largest(found: &mut Objects, id: i64, object: &Map<String, Value>) {
  if object.len() >= found.get(&id).map_or(0, Map::len) {
    found.insert(id, object.clone());
  }
}

/// Quest and chapter objects anywhere in an answer (only the objects, never
/// the rows around them).
fn collect_objects(value: &Value, found: &mut Found) {
  match value {
    Value::Object(object) => {
      for (keys, target, id_key) in [
        (
          &QUEST_KEYS[..],
          &mut found.quests,
          "questId",
        ),
        (
          &CHAPTER_KEYS[..],
          &mut found.chapters,
          "chapterId",
        ),
      ] {
        if keys.iter().all(|key| object.contains_key(*key))
          && let Some(id) = object.get(id_key).and_then(Value::as_i64)
        {
          keep_largest(target, id, object);
        }
      }
      // battle.questData has the quest's id and type but is not the quest
      // (the quest definitions of 48 quests lost their area to it).
      object
        .iter()
        .filter(|(key, _)| key.as_str() != "battle")
        .for_each(|(_, item)| collect_objects(item, found));
    }
    Value::Array(items) => {
      items.iter().for_each(|item| collect_objects(item, found));
    }
    _ => {}
  }
}

/// Every `/api/` answer in the cache copies that is JSON, in cache order.
pub(super) fn each_cache_answer(
  copies: &[PathBuf],
  mut visit: impl FnMut(&Value),
) -> Result<(), webcache::Error> {
  for folder in copies {
    let mut cache = Cache::new(folder);
    for entry in cache.entries()? {
      if !entry.url.contains("/api/") {
        continue;
      }
      let size = usize::try_from(entry.sizes[1]).unwrap_or_default();
      let raw = match cache.read(entry.addrs[1], size) {
        Ok(raw) => raw,
        Err(webcache::Error::Read {
          ..
        }) => continue,
        Err(error) => return Err(error),
      };
      if let Ok(answer) =
        serde_json::from_slice::<Value>(&webcache::decode(&raw))
      {
        visit(&answer);
      }
    }
  }
  Ok(())
}

/// Every capture: the subfolders of the capture roots, in Python's order.
pub fn capture_folders(roots: &[PathBuf]) -> Vec<PathBuf> {
  roots
    .iter()
    .flat_map(|root| {
      let mut folders: Vec<PathBuf> = std::fs::read_dir(root)
        .into_iter()
        .flatten()
        .filter_map(Result::ok)
        .map(|entry| entry.path())
        .filter(|path| path.is_dir())
        .collect();
      folders.sort_by_key(|path| sort_key(path));
      folders
    })
    .collect()
}

/// The order of the entries of one folder: by name without regard to case,
/// then by name.
pub(super) fn sort_key(path: &Path) -> (String, String) {
  let name = path
    .file_name()
    .map(|name| name.to_string_lossy().into_owned())
    .unwrap_or_default();
  (name.to_lowercase(), name)
}

/// Every `*.response.json` file directly in each capture folder that is
/// JSON, in Python's order.
pub(super) fn each_capture_answer(
  folders: &[PathBuf],
  mut visit: impl FnMut(&Value),
) {
  for folder in folders {
    let mut files: Vec<PathBuf> = std::fs::read_dir(folder)
      .into_iter()
      .flatten()
      .filter_map(Result::ok)
      .map(|entry| entry.path())
      .filter(|path| {
        path.is_file()
          && path.file_name().is_some_and(|name| {
            name
              .to_string_lossy()
              .to_lowercase()
              .ends_with(".response.json")
          })
      })
      .collect();
    files.sort_by_key(|path| sort_key(path));
    for path in files {
      if let Some(answer) = std::fs::read(&path)
        .ok()
        .and_then(|bytes| serde_json::from_slice::<Value>(&bytes).ok())
      {
        visit(&answer);
      }
    }
  }
}

/// The objects of a contributed `quests.json` or `chapters.json`; one
/// replaces ours only with more fields.
fn from_contributed(path: &Path, found: &mut Objects) -> Result<(), Error> {
  if !path.is_file() {
    return Ok(());
  }
  let bytes = std::fs::read(path).map_err(|source| Error::Io {
    path: path.to_path_buf(),
    source,
  })?;
  let Value::Object(objects) = serde_json::from_slice(&bytes)? else {
    return Err(Error::Contributed {
      path: path.to_path_buf(),
      reason: "not an object of objects",
    });
  };
  for (key, object) in objects {
    let (Ok(id), Value::Object(object)) = (key.parse::<i64>(), object) else {
      return Err(Error::Contributed {
        path: path.to_path_buf(),
        reason: "an entry with a key that is no integer or a value that is no object",
      });
    };
    if object.len() > found.get(&id).map_or(0, Map::len) {
      found.insert(id, object);
    }
  }
  Ok(())
}

/// The JSON text of the objects by id: Python's `json.dump(dict(sorted(...)))`.
fn objects_json(objects: &Objects) -> Result<String, Error> {
  Ok(json::to_string(
    &objects
      .iter()
      .map(|(id, object)| {
        (
          id.to_string(),
          Value::Object(object.clone()),
        )
      })
      .collect::<Map<String, Value>>(),
  )?)
}

/// The number of items of a field that Python counts with `len(x or [])`.
fn count(quest: &Map<String, Value>, name: &str) -> usize {
  match quest.get(name) {
    Some(Value::Array(items)) => items.len(),
    Some(Value::Object(fields)) => fields.len(),
    Some(Value::String(text)) => text.chars().count(),
    _ => 0,
  }
}

/// `quests.tsv`: a summary row per quest.
fn tsv(quests: &Objects) -> String {
  let mut text = format!(
    "{}\twaves\tunique_enemies\n",
    SUMMARY.join("\t")
  );
  for quest in quests.values() {
    let mut cells: Vec<String> = SUMMARY
      .iter()
      .map(|key| {
        quest
          .get(*key)
          .map(py_text)
          .unwrap_or_default()
          .replace(['\t', '\n'], " ")
      })
      .collect();
    cells.push(count(quest, "waveIds").to_string());
    cells.push(count(quest, "uniqueEnemyNpcIdList").to_string());
    text.push_str(&cells.join("\t"));
    text.push('\n');
  }
  text
}

/// Collect the quests and chapters from the cache `copies`, the `captures`
/// folders (each read without its subfolders) and the `contributed` folder
/// (with `quests.json` and `chapters.json`), and write them to `out`.
///
/// # Errors
///
/// When a cache cannot be read, a contributed file is not what it should be,
/// or the files cannot be written.
pub fn build(
  out: &Path,
  copies: &[PathBuf],
  captures: &[PathBuf],
  contributed: Option<&Path>,
) -> Result<Summary, Error> {
  let mut found = Found::default();
  each_cache_answer(copies, |answer| {
    collect_objects(answer, &mut found)
  })?;
  each_capture_answer(captures, |answer| {
    collect_objects(answer, &mut found)
  });
  if let Some(folder) = contributed {
    from_contributed(
      &folder.join("quests.json"),
      &mut found.quests,
    )?;
    from_contributed(
      &folder.join("chapters.json"),
      &mut found.chapters,
    )?;
  }
  let write = |path: &Path, text: String| {
    std::fs::write(path, text).map_err(|source| Error::Io {
      path: path.to_path_buf(),
      source,
    })
  };
  std::fs::create_dir_all(out).map_err(|source| Error::Io {
    path: out.to_path_buf(),
    source,
  })?;
  write(
    &out.join("quests.json"),
    objects_json(&found.quests)?,
  )?;
  write(
    &out.join("chapters.json"),
    objects_json(&found.chapters)?,
  )?;
  write(
    &out.join("quests.tsv"),
    tsv(&found.quests),
  )?;
  Ok(Summary {
    quests: found.quests.len(),
    chapters: found.chapters.len(),
  })
}

#[cfg(test)]
mod tests {
  use super::*;
  use crate::bootstrap::tests::{python_available, run_python, server_dir};
  use crate::bootstrap::web_files::tests::make_copy;

  /// Write `content` to `root/name`, with its folders.
  fn put(root: &Path, name: &str, content: &str) {
    let file = root.join(name);
    std::fs::create_dir_all(file.parent().unwrap()).unwrap();
    std::fs::write(file, content).unwrap();
  }

  /// Both implementations on the inputs must write the same three files and
  /// print the same line. `None` without Python.
  fn assert_same_as_python(
    copies: &[PathBuf],
    captures: &[PathBuf],
    contributed: Option<&Path>,
    scratch: &Path,
  ) -> Option<Summary> {
    if !python_available() {
      eprintln!("skipped: no Python environment");
      return None;
    }
    let script = "import sys\nfrom pathlib import Path\n\
                  from offline_server.prepare import quests\n\
                  out, kinds = Path(sys.argv[1]), sys.argv[2]\n\
                  paths = [Path(a) for a in sys.argv[3:]]\n\
                  n_copies, n_captures = map(int, kinds.split(','))\n\
                  copies = paths[:n_copies]\n\
                  captures = paths[n_copies:n_copies + n_captures]\n\
                  rest = paths[n_copies + n_captures:]\n\
                  quests.main(out, copies, captures, rest[0] if rest else None)";
    let (rust_out, python_out) = (
      scratch.join("rust"),
      scratch.join("python"),
    );
    let kinds = format!("{},{}", copies.len(), captures.len());
    let kinds_path = Path::new(&kinds);
    let args: Vec<&Path> = [python_out.as_path(), kinds_path]
      .into_iter()
      .chain(copies.iter().map(PathBuf::as_path))
      .chain(captures.iter().map(PathBuf::as_path))
      .chain(contributed)
      .collect();
    let printed = run_python(script, &args);
    let summary = build(&rust_out, copies, captures, contributed).unwrap();
    assert_eq!(format!("{summary}\n"), printed);
    for name in ["quests.json", "chapters.json", "quests.tsv"] {
      assert_eq!(
        std::fs::read(rust_out.join(name)).unwrap(),
        std::fs::read(python_out.join(name)).unwrap(),
        "{name}"
      );
    }
    Some(summary)
  }

  /// A quest as the answers carry it.
  fn quest(id: i64, extra: &str) -> String {
    format!(
      r#"{{"questId": {id}, "questType": "MAIN", "name": "ロ\tx\n{id}", "onlyStory": true,
        "waveIds": [1, 2], "uniqueEnemyNpcIdList": [], "recommendedStrength": 1.5{extra}}}"#
    )
  }

  /// Objects nested in rows, one id in several sources (more fields win, a
  /// tie goes to the later source), contributed objects that are fewer or
  /// more, folders in mixed case, files that are no JSON, a cache entry that
  /// is not an `/api/` answer.
  #[test]
  fn the_files_equal_the_python_ones_on_awkward_inputs() {
    let tmp = tempfile::tempdir().unwrap();
    let copies_root = tmp.path().join("copies");
    let answer = format!(
      r#"{{"userQuestList": [{{"clearedAt": 5, "quest": {a}}},
          {{"quest": {b}}}],
        "userChapterList": [{{"chapter": {{"chapterId": 4, "chapterType": "MAIN",
          "chapterNo": 2, "title": "T"}}}}]}}"#,
      a = quest(10, ""),
      b = quest(11, r#", "more": 1"#)
    );
    let copy = make_copy(
      &copies_root,
      "a",
      &[
        (
          "https://app.lost-stories.net/api/page/QuestTop",
          5,
          answer.as_bytes(),
        ),
        (
          "https://app.lost-stories.net/web/x.js",
          5,
          b"{\"questId\": 99}",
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
        r#"{{"x": [{}]}}"#,
        quest(10, r#", "extra": 2"#)
      ),
    );
    put(
      &captures,
      "a/2.RESPONSE.JSON",
      &format!(r#"{{"x": {}}}"#, quest(12, "")),
    );
    put(
      &captures,
      "a/3.response.json",
      &format!("[{}]", quest(11, "")),
    );
    put(
      &captures,
      "a/bad.response.json",
      "{nope",
    );
    put(
      &captures,
      "a/deep/4.response.json",
      &quest(77, ""),
    );
    let contributed = tmp.path().join("contributed");
    put(
      &contributed,
      "quests.json",
      &format!(
        r#"{{"11": {}, "13": {}}}"#,
        quest(11, ""),
        quest(13, "")
      ),
    );
    put(
      &contributed,
      "chapters.json",
      r#"{"4": {"chapterId": 4, "chapterType": "MAIN", "chapterNo": 2,
          "title": "T", "newer": 1}}"#,
    );
    let roots = vec![captures];
    let folders = capture_folders(&roots);
    if let Some(summary) = assert_same_as_python(
      &[copy],
      &folders,
      Some(&contributed),
      tmp.path(),
    ) {
      assert_eq!(
        summary.to_string(),
        "  quests 4, chapters 1"
      );
    }
  }

  /// A contributed file that is not an object of objects is an error.
  #[test]
  fn a_bad_contributed_file_is_an_error() {
    let tmp = tempfile::tempdir().unwrap();
    put(
      tmp.path(),
      "contributed/quests.json",
      "[1]",
    );
    let error = build(
      &tmp.path().join("out"),
      &[],
      &[],
      Some(&tmp.path().join("contributed")),
    )
    .unwrap_err();
    assert!(matches!(
      error,
      Error::Contributed { .. }
    ));
  }

  /// The cache copies, captures and contributions of this PC (read-only);
  /// the output goes to scratch.
  #[test]
  fn the_files_equal_the_python_ones_on_the_real_data() {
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
    let contributed = config
      .prepare
      .contributions
      .as_ref()
      .map(|store| store.join("quests"))
      .filter(|folder| folder.is_dir());
    if copies.is_empty() && folders.is_empty() {
      eprintln!("skipped: no cache copies and no captures");
      return;
    }
    let tmp = tempfile::tempdir().unwrap();
    if let Some(summary) = assert_same_as_python(
      &copies,
      &folders,
      contributed.as_deref(),
      tmp.path(),
    ) {
      assert!(summary.quests > 0);
    }
  }
}
