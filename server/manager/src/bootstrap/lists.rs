//! The game list entries contributors sent, added to our master lists.
//!
//! `cgls contrib merge` stores every distinct entry of a list in the
//! contribution store (`lists/<name>.json`). This fills gaps and never
//! overwrites, since a contribution may be older than our data: entries
//! whose id the master list lacks are added. The id is the first field
//! unique in the list: `<name>Id`, `id`, the first field, or the first two
//! fields together. Entries that differ from ours under the same id, and
//! entries of lists without such an id, are listed in `<store>/differs.tsv`
//! for review.
//!
//! Port of `offline_server/prepare/lists.py`, which stays the reference.

use std::collections::{BTreeSet, HashMap, HashSet};
use std::fmt::Write as _;
use std::path::{Path, PathBuf};

use serde_json::{Map, Value};
use sha2::{Digest, Sha256};

use super::json;
use super::quests::sort_key;

#[derive(Debug, thiserror::Error)]
pub enum Error {
  #[error("{}: {source}", .path.display())]
  Io {
    path: PathBuf,
    source: std::io::Error,
  },

  #[error("{}: {source}", .path.display())]
  Json {
    path: PathBuf,
    source: serde_json::Error,
  },

  #[error("{}: not a list", .path.display())]
  NotAList { path: PathBuf },
}

/// A short checksum of a JSON value, independent of key order.
fn digest(value: &Value) -> String {
  let text = serde_json::to_string(&sorted_keys(value)).unwrap_or_default();
  let hash = Sha256::digest(text.as_bytes());
  hash.iter().take(8).fold(String::new(), |mut hex, byte| {
    let _ = write!(hex, "{byte:02x}");
    hex
  })
}

/// `value` with the keys of every object in order, as `sort_keys=True`.
fn sorted_keys(value: &Value) -> Value {
  match value {
    Value::Object(fields) => {
      let mut keys: Vec<&String> = fields.keys().collect();
      keys.sort();
      Value::Object(
        keys
          .into_iter()
          .map(|key| (key.clone(), sorted_keys(&fields[key])))
          .collect::<Map<String, Value>>(),
      )
    }
    Value::Array(items) => {
      Value::Array(items.iter().map(sorted_keys).collect())
    }
    other => other.clone(),
  }
}

/// The values of `fields` in `entry`, as the text that tells two entries
/// apart.
fn entry_key(entry: &Value, fields: &[String]) -> String {
  let values: Vec<Value> = fields
    .iter()
    .map(|field| entry.get(field).cloned().unwrap_or(Value::Null))
    .collect();
  json::to_string(&values).unwrap_or_default()
}

/// The first fields unique across the entries: `<name>Id`, `id`, the first
/// key, or the first two keys.
fn id_fields(name: &str, entries: &[Value]) -> Option<Vec<String>> {
  let rows: Vec<&Map<String, Value>> = entries
    .iter()
    .map(Value::as_object)
    .collect::<Option<_>>()?;
  let first = rows.first()?;
  let keys: Vec<String> = first.keys().cloned().collect();
  let stem: String = name
    .chars()
    .take(name.chars().count().saturating_sub(4))
    .collect();
  let mut candidates = vec![vec![format!("{stem}Id")], vec!["id".to_owned()]];
  candidates.extend(
    [1, 2]
      .into_iter()
      .filter(|&count| keys.len() >= count)
      .map(|count| keys[..count].to_vec()),
  );
  candidates.into_iter().find(|fields| {
    let keys: Vec<String> = entries
      .iter()
      .map(|entry| entry_key(entry, fields))
      .collect();
    rows
      .iter()
      .all(|row| fields.iter().all(|field| row.contains_key(field)))
      && keys.iter().collect::<HashSet<_>>().len() == keys.len()
  })
}

/// The entries of a JSON list file.
fn load_list(path: &Path) -> Result<Vec<Value>, Error> {
  let bytes = std::fs::read(path).map_err(|source| Error::Io {
    path: path.to_path_buf(),
    source,
  })?;
  match serde_json::from_slice(&bytes).map_err(|source| Error::Json {
    path: path.to_path_buf(),
    source,
  })? {
    Value::Array(entries) => Ok(entries),
    _ => Err(Error::NotAList {
      path: path.to_path_buf(),
    }),
  }
}

/// The path as Python prints it: with the separators of the system.
fn native(path: &Path) -> String {
  let text = path.display().to_string();
  if cfg!(windows) {
    text.replace('/', "\\")
  } else {
    text
  }
}

/// The `*.json` files of `<store>/lists` in the order Python sorts them.
fn list_files(store: &Path) -> Vec<PathBuf> {
  let mut files: Vec<PathBuf> = std::fs::read_dir(store.join("lists"))
    .into_iter()
    .flatten()
    .filter_map(Result::ok)
    .map(|entry| entry.path())
    .filter(|path| {
      path.is_file()
        && path.file_name().is_some_and(|name| {
          name.to_string_lossy().to_lowercase().ends_with(".json")
        })
    })
    .collect();
  files.sort_by_key(|path| sort_key(path));
  files
}

/// Add the stored list entries the master lists in `master` lack. Returns
/// the lines to print.
///
/// # Errors
///
/// When a list or the report cannot be read or written, or a list file is
/// not a JSON list.
pub fn apply(store: &Path, master: &Path) -> Result<Vec<String>, Error> {
  let mut lines = Vec::new();
  let mut differs: BTreeSet<String> = BTreeSet::new();
  for path in list_files(store) {
    let name = path
      .file_stem()
      .map(|stem| stem.to_string_lossy().into_owned())
      .unwrap_or_default();
    let entries = load_list(&path)?;
    let target = master.join(format!("{name}.json"));
    let current = if target.is_file() {
      load_list(&target)?
    } else {
      Vec::new()
    };
    let Some(fields) = id_fields(
      &name,
      if current.is_empty() {
        &entries
      } else {
        &current
      },
    ) else {
      let have: HashSet<String> = current.iter().map(digest).collect();
      let review: Vec<String> = entries
        .iter()
        .map(digest)
        .filter(|checksum| !have.contains(checksum))
        .collect();
      differs.extend(
        review
          .iter()
          .map(|checksum| format!("{name}\t(no id)\t{checksum}")),
      );
      lines.push(format!(
        "    {name}: no id field, {} entries left for review",
        review.len()
      ));
      continue;
    };
    let id_name = fields.join("+");
    let mut ours: HashMap<String, &Value> = current
      .iter()
      .map(|entry| (entry_key(entry, &fields), entry))
      .collect();
    let mut fresh: Vec<&Value> = Vec::new();
    for entry in &entries {
      let key = entry_key(entry, &fields);
      match ours.get(&key) {
        None => {
          ours.insert(key, entry);
          fresh.push(entry);
        }
        Some(&existing) if existing != entry => {
          differs.insert(format!("{name}\t{id_name}\t{key}"));
        }
        Some(_) => {}
      }
    }
    if !fresh.is_empty() {
      let all: Vec<&Value> =
        current.iter().chain(fresh.iter().copied()).collect();
      let text = json::to_string(&all).map_err(|source| Error::Json {
        path: target.clone(),
        source,
      })?;
      std::fs::write(&target, text).map_err(|source| Error::Io {
        path: target.clone(),
        source,
      })?;
    }
    lines.push(format!(
      "    {name}: {} added (by {id_name})",
      fresh.len()
    ));
  }
  if !differs.is_empty() {
    let report = store.join("differs.tsv");
    let rows = differs.iter().cloned().collect::<Vec<_>>().join("\n");
    std::fs::write(
      &report,
      format!("list\tid fields\tid\n{rows}\n"),
    )
    .map_err(|source| Error::Io {
      path: report.clone(),
      source,
    })?;
    lines.push(format!(
      "    {} entries differ from ours or have no id, not applied: {}",
      differs.len(),
      native(&report)
    ));
  }
  Ok(lines)
}
