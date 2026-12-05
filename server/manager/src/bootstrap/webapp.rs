//! Step `webapp`: the web app and the game data lists from the cache copies.
//!
//! Writes the web app's code and layouts (`/web/` files ending `.js`,
//! `.html`, `.json`, `.css`) into the first web folder of `[content] web`,
//! and the lists of the page answers (`/api/page/`) into `[content] master`,
//! one `<list>.json` each, plus `_pages.json` (which pages carry which
//! list). Of every file and list the newest cached version wins, across all
//! copies. Lists holding account data are dropped before anything is
//! written; query strings are never written or printed. Afterwards the list
//! entries contributors sent are added again ([`super::lists`]), since the
//! lists were written from scratch.
//!
//! Port of `offline_server/prepare/webapp.py`, which stays the reference.
//! An answer that is JSON but no object is skipped here; Python would stop
//! with an error.

use std::collections::{BTreeSet, HashMap};
use std::path::{Path, PathBuf};

use serde_json::{Map, Value};

use super::python::py_str;
use super::webcache::{self, Cache, MAX_BODY};
use super::{json, lists};

/// File name endings of the web app's own files.
const APP_FILES: [&str; 4] = [".js", ".html", ".json", ".css"];

/// Names that start the keys of lists holding account data (case ignored).
const ACCOUNT_DATA: [&str; 11] = [
  "user",
  "closeduser",
  "gameuser",
  "guild",
  "unapproved",
  "deleted",
  "floating",
  "present",
  "room",
  "itemrequest",
  "received",
];

/// Fields that mark an entry as account data.
const ACCOUNT_FIELD: [&str; 9] = [
  "guildMemberId",
  "memberId",
  "userId",
  "gameUserId",
  "viewerId",
  "friendId",
  "playerName",
  "myPageCard",
  "ownFlag",
];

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

  #[error("contributed lists: {0}")]
  Lists(#[from] lists::Error),
}

/// The lines `offline-server prepare` prints.
#[derive(Debug, PartialEq)]
pub struct Summary {
  pub lines: Vec<String>,
}

impl std::fmt::Display for Summary {
  fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
    write!(f, "{}", self.lines.join("\n"))
  }
}

/// Everything the copies hold that the step keeps.
#[derive(Default)]
struct Newest {
  files: HashMap<String, (u64, Vec<u8>)>,
  lists: Map<String, Value>,
  list_created: HashMap<String, u64>,
  /// Which pages carry which list, in the order the lists were first seen.
  list_pages: Vec<(String, BTreeSet<String>)>,
  /// Answers per page, in the order the pages were first seen.
  pages: Vec<(String, usize)>,
  dropped: usize,
}

/// Whether a list under `key` holds account data: by its name, or by a
/// field of one of its entries.
fn is_account_data(key: &str, value: &Value) -> bool {
  let lower = key.to_lowercase();
  ACCOUNT_DATA.iter().any(|start| lower.starts_with(start))
    || (value.is_array()
      && serde_json::to_string(value).is_ok_and(|text| {
        ACCOUNT_FIELD
          .iter()
          .any(|field| text.contains(&format!("\"{field}\"")))
      }))
}

impl Newest {
  /// Take the page answer `body` created at `created` from page `page`.
  fn add_page(&mut self, page: &str, created: u64, body: &[u8]) {
    match self.pages.iter_mut().find(|(name, _)| name == page) {
      Some((_, count)) => *count += 1,
      None => self.pages.push((page.to_owned(), 1)),
    }
    let Ok(Value::Object(data)) = serde_json::from_slice::<Value>(body) else {
      return;
    };
    for (key, value) in data {
      if is_account_data(&key, &value) {
        self.dropped += 1;
      } else if value.as_array().is_some_and(|items| !items.is_empty()) {
        match self.list_pages.iter_mut().find(|(name, _)| *name == key) {
          Some((_, pages)) => {
            pages.insert(page.to_owned());
          }
          None => self.list_pages.push((
            key.clone(),
            BTreeSet::from([page.to_owned()]),
          )),
        }
        if self
          .list_created
          .get(&key)
          .is_none_or(|&seen| created > seen)
        {
          self.list_created.insert(key.clone(), created);
          self.lists.insert(key, value);
        }
      }
    }
  }

  /// Read every entry of one cache copy.
  fn add_copy(&mut self, folder: &Path) -> Result<(), Error> {
    let mut cache = Cache::new(folder);
    for entry in cache.entries()? {
      let Some(path) = webcache::host_path(&entry.url) else {
        continue;
      };
      if !(1..MAX_BODY).contains(&entry.sizes[1]) {
        continue;
      }
      let is_app = path.starts_with("web/")
        && APP_FILES.iter().any(|ending| path.ends_with(ending));
      if !is_app && !path.starts_with("api/page/") {
        continue;
      }
      let size = usize::try_from(entry.sizes[1]).unwrap_or_default();
      let body = match cache.read(entry.addrs[1], size) {
        Ok(raw) => webcache::decode(&raw),
        Err(webcache::Error::Read {
          ..
        }) => continue,
        Err(error) => return Err(error.into()),
      };
      if is_app {
        let newer = self
          .files
          .get(path)
          .is_none_or(|(created, _)| entry.created > *created);
        if !path.split('/').any(|part| part == "..") && newer {
          self.files.insert(path.to_owned(), (entry.created, body));
        }
      } else {
        let page = path.split('/').nth(2).unwrap_or_default();
        self.add_page(page, entry.created, &body);
      }
    }
    Ok(())
  }
}

/// Write `bytes` to `path`.
fn write(path: &Path, bytes: &[u8]) -> Result<(), Error> {
  std::fs::write(path, bytes).map_err(|source| Error::Io {
    path: path.to_path_buf(),
    source,
  })
}

/// Python's `Counter.most_common()` as it prints: by count, the first seen
/// first among equal counts.
fn most_common(pages: &[(String, usize)]) -> String {
  let mut sorted: Vec<&(String, usize)> = pages.iter().collect();
  sorted.sort_by_key(|page| std::cmp::Reverse(page.1));
  format!(
    "[{}]",
    sorted
      .iter()
      .map(|(page, count)| format!("({}, {count})", py_str(page)))
      .collect::<Vec<_>>()
      .join(", ")
  )
}

/// Write the web app into `app` and the lists into `master` from the cache
/// `copies`, then add the lists contributed to the `store`.
///
/// # Errors
///
/// When a cache cannot be read, a file cannot be written, or a contributed
/// list is not a JSON list.
pub fn build(
  copies: &[PathBuf],
  app: &Path,
  master: &Path,
  store: Option<&Path>,
) -> Result<Summary, Error> {
  let mut newest = Newest::default();
  for folder in copies {
    newest.add_copy(folder)?;
  }
  for (path, (_, body)) in &newest.files {
    let target = path
      .split('/')
      .skip(1)
      .filter(|part| !part.is_empty())
      .fold(app.to_path_buf(), |target, part| {
        target.join(part)
      });
    if let Some(folder) = target.parent() {
      std::fs::create_dir_all(folder).map_err(|source| Error::Io {
        path: folder.to_path_buf(),
        source,
      })?;
    }
    write(&target, body)?;
  }
  std::fs::create_dir_all(master).map_err(|source| Error::Io {
    path: master.to_path_buf(),
    source,
  })?;
  for (key, value) in &newest.lists {
    write(
      &master.join(format!("{key}.json")),
      json::to_string(value)?.as_bytes(),
    )?;
  }
  let pages: Map<String, Value> = newest
    .list_pages
    .iter()
    .map(|(key, pages)| {
      (
        key.clone(),
        Value::Array(pages.iter().cloned().map(Value::String).collect()),
      )
    })
    .collect();
  write(
    &master.join("_pages.json"),
    json::to_string_unindented(&pages)?.as_bytes(),
  )?;
  let mut lines = vec![
    format!(
      "  {} cache copies: app files {}, master lists {}, account fields \
       dropped {}",
      copies.len(),
      newest.files.len(),
      newest.lists.len(),
      newest.dropped
    ),
    format!(
      "  api responses per page: {}",
      most_common(&newest.pages)
    ),
  ];
  if let Some(store) = store.filter(|store| store.join("lists").is_dir()) {
    lines.push("  contributed list entries:".to_owned());
    lines.extend(lists::apply(store, master)?);
  }
  Ok(Summary {
    lines,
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

  /// Every file under `dir` with its content, line ends as LF.
  fn tree(dir: &Path) -> std::collections::BTreeMap<PathBuf, Vec<u8>> {
    walkdir::WalkDir::new(dir)
      .into_iter()
      .map(Result::unwrap)
      .filter(|entry| entry.file_type().is_file())
      .map(|entry| {
        let bytes = std::fs::read(entry.path()).unwrap();
        let bytes = if entry.file_name() == "_pages.json" {
          String::from_utf8(bytes)
            .unwrap()
            .replace("\r\n", "\n")
            .into_bytes()
        } else {
          bytes
        };
        (
          entry.path().strip_prefix(dir).unwrap().to_path_buf(),
          bytes,
        )
      })
      .collect()
  }

  /// Run both implementations; the web app folder, the master lists, the
  /// report of the contributed lists and the printed lines must be equal.
  fn assert_same_as_python(
    copies: &[PathBuf],
    store: Option<&Path>,
    scratch: &Path,
  ) -> Option<Summary> {
    if !python_available() {
      eprintln!("skipped: no Python environment");
      return None;
    }
    let script = "import sys\nfrom pathlib import Path\n\
                  from offline_server.prepare import webapp\n\
                  app, master = Path(sys.argv[1]), Path(sys.argv[2])\n\
                  store = Path(sys.argv[3]) if sys.argv[3] != '-' else None\n\
                  webapp.main([Path(a) for a in sys.argv[4:]], app, master, store)";
    let dash = PathBuf::from("-");
    let dirs = |name: &str| {
      (
        scratch.join(name).join("app"),
        scratch.join(name).join("master"),
      )
    };
    let (python_app, python_master) = dirs("python");
    let (rust_app, rust_master) = dirs("rust");
    let args: Vec<&Path> = [
      python_app.as_path(),
      python_master.as_path(),
      store.unwrap_or(&dash),
    ]
    .into_iter()
    .chain(copies.iter().map(PathBuf::as_path))
    .collect();
    let printed = run_python(script, &args);
    // The report lands in the store: keep Python's and let Rust write its own.
    let report = store.map(|store| store.join("differs.tsv"));
    let python_report =
      report.as_ref().and_then(|path| std::fs::read(path).ok());
    if let Some(path) = &report {
      let _ = std::fs::remove_file(path);
    }
    let summary = build(copies, &rust_app, &rust_master, store).unwrap();
    assert_eq!(format!("{summary}\n"), printed);
    assert_eq!(tree(&rust_app), tree(&python_app));
    assert_eq!(tree(&rust_master), tree(&python_master));
    assert_eq!(
      report.as_ref().and_then(|path| std::fs::read(path).ok()),
      python_report
    );
    Some(summary)
  }

  /// Newest copy wins for files and lists, `..` and query strings, account
  /// lists dropped, answers that are no JSON, contributed lists with and
  /// without ids, entries that differ.
  #[test]
  fn the_files_equal_the_python_ones_on_awkward_inputs() {
    let tmp = tempfile::tempdir().unwrap();
    let root = tmp.path().join("copies");
    let host = "https://app.lost-stories.net";
    let top =
      r#"{"itemList": [{"itemId": 1, "n": "a"}], "userList": [{"x": 1}],
      "cardList": [{"cardId": 1, "memberId": 3}], "emptyList": [], "numList": 5,
      "mailList": [{"mailId": 1}], "ReceivedX": [1], "tagList": [{"t": "ロ"}]}"#
        .as_bytes();
    let other = br#"{"itemList": [{"itemId": 1, "n": "b"}, {"itemId": 2}],
      "mailList": [{"mailId": 9}]}"#;
    let a = make_copy(
      &root,
      "a",
      &[
        (
          &format!("{host}/web/js/a.js?x=1"),
          5,
          b"old",
        ),
        (&format!("{host}/api/page/Top"), 5, top),
        (
          &format!("{host}/web/img/x.png"),
          5,
          b"png",
        ),
      ],
    );
    let b = make_copy(
      &root,
      "b",
      &[
        (
          &format!("{host}/web/js/a.js"),
          9,
          b"new",
        ),
        (
          &format!("{host}/web/../evil.js"),
          9,
          b"evil",
        ),
        (
          &format!("{host}/web/css/s.css"),
          9,
          b"c",
        ),
        (
          &format!("{host}/api/page/Other"),
          9,
          other,
        ),
        (
          &format!("{host}/api/page/Top"),
          3,
          other,
        ),
        (
          &format!("{host}/api/page/Bad"),
          9,
          b"nope",
        ),
        (
          &format!("{host}/api/user/get"),
          9,
          other,
        ),
      ],
    );
    let store = tmp.path().join("store");
    put(
      &store,
      "lists/itemList.json",
      r#"[{"itemId": 2, "n": "x"}, {"itemId": 3}]"#,
    );
    put(
      &store,
      "lists/mailList.json",
      r#"[{"mailId": 1}, {"mailId": 5}]"#,
    );
    put(
      &store,
      "lists/pairList.json",
      r#"[{"a": 1, "b": 2}, {"a": 1, "b": 3}]"#,
    );
    put(
      &store,
      "lists/noIdList.json",
      r#"[{"a": 1}, {"a": 1, "z": "ロ"}]"#,
    );
    put(
      &store,
      "lists/plain.json",
      r#"["x", "y"]"#,
    );
    if let Some(summary) =
      assert_same_as_python(&[a, b], Some(&store), tmp.path())
    {
      assert!(summary.lines.len() > 3);
    }
  }

  /// The cache copies and contributions of this PC (read-only); the output
  /// goes to scratch.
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
    if copies.is_empty() {
      eprintln!("skipped: no cache copies");
      return;
    }
    let tmp = tempfile::tempdir().unwrap();
    // The store is copied: the step writes a report into it.
    let store = config.prepare.contributions.as_ref().map(|store| {
      let copy = tmp.path().join("store");
      walkdir::WalkDir::new(store.join("lists"))
        .into_iter()
        .filter_map(Result::ok)
        .filter(|entry| entry.file_type().is_file())
        .for_each(|entry| {
          let relative = entry.path().strip_prefix(store).unwrap();
          put(
            &copy,
            &relative.to_string_lossy(),
            &std::fs::read_to_string(entry.path()).unwrap(),
          );
        });
      copy
    });
    if let Some(summary) =
      assert_same_as_python(&copies, store.as_deref(), tmp.path())
    {
      assert!(summary.lines[0].contains("app files"));
    }
  }
}
