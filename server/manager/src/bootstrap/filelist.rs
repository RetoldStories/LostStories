//! Step `filelist`: the game's on-demand file list from the local `.info`
//! files.
//!
//! Reads every `<path>.info` under `[content] raw_data` (read-only). Each
//! holds `type;hash;size;labels` (see
//! `Zero.Common.ResourceManagement.FileDataRecord`) and becomes one record of
//! `{"Records":[{"Type","Path","Hash","Size","Labels"}]}`, the shape Unity's
//! `JsonUtility` reads in `FileDataList`. Paths use `/` and have no `.info`
//! suffix. The result only lists files that exist on this PC. The file is
//! written to `[content] filelist`, which the server sends when the game
//! checks for downloads at start.
//!
//! This is the port of `offline_server/prepare/filelist.py`, which stays the
//! reference: the test below runs both and compares the files byte for byte.
//! Known differences, none of them in the real data: a number written with
//! non-ASCII digits, or too big for 64 bits, makes the file count as
//! unreadable here, where Python reads the first and keeps the second.

use std::cmp::Ordering;
use std::collections::BTreeMap;
use std::ffi::OsStr;
use std::fmt;
use std::path::{Path, PathBuf};
use std::str::FromStr;

use serde::Serialize;
use walkdir::{DirEntry, WalkDir};

const SUFFIX: &str = ".info";

#[derive(Debug, thiserror::Error)]
pub enum Error {
  #[error(transparent)]
  Walk(#[from] walkdir::Error),

  #[error("{}: {source}", .path.display())]
  Write {
    path: PathBuf,
    source: std::io::Error,
  },

  #[error(transparent)]
  Json(#[from] serde_json::Error),
}

/// What one `.info` file says.
#[derive(Debug, PartialEq)]
struct Info {
  kind: i64,
  hash: String,
  size: u64,
  labels: Vec<String>,
}

/// One entry of the file list, in the field order the game's JSON has.
#[derive(Debug, Serialize)]
#[serde(rename_all = "PascalCase")]
struct Record {
  #[serde(rename = "Type")]
  kind: i64,
  path: String,
  hash: String,
  size: u64,
  labels: Vec<String>,
}

/// The whole file: `{"Records":[...]}`.
#[derive(Serialize)]
#[serde(rename_all = "PascalCase")]
struct FileList<'a> {
  records: &'a [Record],
}

/// What the step found, for the line it prints.
#[derive(Debug, PartialEq)]
pub struct Summary {
  records: usize,
  unreadable: usize,
  types: BTreeMap<i64, usize>,
  labels: BTreeMap<String, usize>,
  total_bytes: u64,
}

impl Summary {
  /// Count what is in `records`; `unreadable` files were left out.
  fn of(records: &[Record], unreadable: usize) -> Summary {
    let types = records.iter().fold(BTreeMap::new(), |mut counts, record| {
      *counts.entry(record.kind).or_insert(0) += 1;
      counts
    });
    // A record without labels is counted under "(none)".
    let labels = records
      .iter()
      .flat_map(
        |record| match record.labels.as_slice() {
          [] => vec!["(none)".to_owned()],
          labels => labels.to_vec(),
        },
      )
      .fold(BTreeMap::new(), |mut counts, label| {
        *counts.entry(label).or_insert(0) += 1;
        counts
      });
    Summary {
      records: records.len(),
      unreadable,
      types,
      labels,
      total_bytes: records.iter().map(|record| record.size).sum(),
    }
  }
}

/// Write a map as `{key: count, ...}`.
fn counts<K: fmt::Display>(map: &BTreeMap<K, usize>) -> String {
  let items: Vec<String> =
    map.iter().map(|(k, n)| format!("{k}: {n}")).collect();
  format!("{{{}}}", items.join(", "))
}

impl fmt::Display for Summary {
  fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
    write!(
      f,
      "records {}, unreadable {}, types {}, labels {}, total bytes {}",
      self.records,
      self.unreadable,
      counts(&self.types),
      counts(&self.labels),
      self.total_bytes
    )
  }
}

/// A field that is a number when it is made of ASCII digits (after any
/// leading minus signs, if `signed`) and 0 otherwise, as in the Python
/// original. `None` when it looks like a number but does not parse.
fn number<T: FromStr + Default>(field: &str, signed: bool) -> Option<T> {
  let digits = if signed {
    field.trim_start_matches('-')
  } else {
    field
  };
  if digits.is_empty() || !digits.chars().all(|c| c.is_ascii_digit()) {
    Some(T::default())
  } else {
    field.parse().ok()
  }
}

/// Parse the text of an `.info` file: `type;hash;size;labels`, where every
/// part but the first may be missing. `None` when the file is unreadable.
fn parse(text: &str) -> Option<Info> {
  let mut parts = text.trim().split(';');
  let kind = number(parts.next().unwrap_or_default(), true)?;
  let hash = parts.next().unwrap_or_default().to_owned();
  let size = number(parts.next().unwrap_or_default(), false)?;
  let labels = parts
    .next()
    .filter(|labels| !labels.is_empty())
    .map(|labels| labels.split(',').map(str::to_owned).collect())
    .unwrap_or_default();
  Some(Info {
    kind,
    hash,
    size,
    labels,
  })
}

/// Whether a file name ends in `.info`, in any case (as the file system
/// matches it on Windows).
fn is_info(name: &OsStr) -> bool {
  name.to_string_lossy().to_lowercase().ends_with(SUFFIX)
}

/// The order of the entries of one folder: by name without regard to case,
/// which is how Python sorts paths on Windows. Walking folder by folder in
/// this order gives the same sequence as sorting the whole paths part by part.
fn by_name(a: &DirEntry, b: &DirEntry) -> Ordering {
  let lower =
    |entry: &DirEntry| entry.file_name().to_string_lossy().to_lowercase();
  lower(a)
    .cmp(&lower(b))
    .then_with(|| a.file_name().cmp(b.file_name()))
}

/// The record of one `.info` file; `None` when it cannot be read or parsed.
fn read_record(root: &Path, file: &Path) -> Option<Record> {
  let text = String::from_utf8(std::fs::read(file).ok()?).ok()?;
  let info = parse(&text)?;
  let relative = file.strip_prefix(root).ok()?;
  let mut path = relative
    .components()
    .map(|part| part.as_os_str().to_string_lossy())
    .collect::<Vec<_>>()
    .join("/");
  path.truncate(path.len() - SUFFIX.len());
  Some(Record {
    kind: info.kind,
    path,
    hash: info.hash,
    size: info.size,
    labels: info.labels,
  })
}

/// Read the `.info` files under `root` and write the file list to `out`.
///
/// # Errors
/// A folder under `root` cannot be walked, or `out` cannot be written.
pub fn build(root: &Path, out: &Path) -> Result<Summary, Error> {
  let files = WalkDir::new(root)
    .sort_by(by_name)
    .into_iter()
    .filter(|entry| entry.as_ref().map_or(true, |e| is_info(e.file_name())))
    .collect::<Result<Vec<_>, _>>()?;
  let read: Vec<Option<Record>> = files
    .iter()
    .map(|entry| read_record(root, entry.path()))
    .collect();
  let unreadable = read.iter().filter(|record| record.is_none()).count();
  let records: Vec<Record> = read.into_iter().flatten().collect();

  let json = serde_json::to_string(&FileList {
    records: &records,
  })?;
  let write = |source| Error::Write {
    path: out.to_path_buf(),
    source,
  };
  if let Some(folder) = out.parent() {
    std::fs::create_dir_all(folder).map_err(write)?;
  }
  std::fs::write(out, json).map_err(write)?;
  Ok(Summary::of(&records, unreadable))
}

#[cfg(test)]
mod tests {
  use std::process::Command;

  use super::*;

  #[test]
  fn parts_are_optional_and_junk_counts_as_zero() {
    let info = |kind, hash: &str, size, labels: &[&str]| Info {
      kind,
      hash: hash.to_owned(),
      size,
      labels: labels.iter().map(|l| (*l).to_owned()).collect(),
    };
    assert_eq!(
      parse("1;abc;42;movie"),
      Some(info(1, "abc", 42, &["movie"]))
    );
    assert_eq!(
      parse("\n2;h;7;\r\n"),
      Some(info(2, "h", 7, &[]))
    );
    assert_eq!(parse("3;h"), Some(info(3, "h", 0, &[])));
    assert_eq!(
      parse("x;h;y;a,,b"),
      Some(info(0, "h", 0, &["a", "", "b"]))
    );
    assert_eq!(
      parse("-1;h;1;l"),
      Some(info(-1, "h", 1, &["l"]))
    );
    assert_eq!(parse(""), Some(info(0, "", 0, &[])));
  }

  #[test]
  fn a_number_that_does_not_parse_makes_the_file_unreadable() {
    assert_eq!(parse("--5;h;1;l"), None);
    assert_eq!(
      parse("1;h;99999999999999999999;l"),
      None
    );
  }

  /// The manager's folder of the repository: `server/`.
  fn server_dir() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("..")
  }

  /// Run the Python original on `root`, writing `out`. `false` when the
  /// server's Python environment is missing.
  fn run_python(root: &Path, out: &Path) -> bool {
    let env = server_dir().join("..").join(".venv").join("server");
    let python = if cfg!(windows) {
      env.join("Scripts").join("python.exe")
    } else {
      env.join("bin").join("python")
    };
    if !python.is_file() {
      return false;
    }
    let script = "import sys\nfrom pathlib import Path\n\
                  from offline_server.prepare import filelist\n\
                  filelist.main(Path(sys.argv[1]), Path(sys.argv[2]))";
    let status = Command::new(&python)
      .current_dir(server_dir())
      .env(
        "PYTHONPATH",
        server_dir().join("prototype").join("src"),
      )
      .args(["-X", "utf8", "-c", script])
      .arg(root)
      .arg(out)
      .output()
      .unwrap()
      .status;
    assert!(status.success());
    true
  }

  /// Both implementations on `root` must write the same bytes.
  fn assert_same_as_python(root: &Path, scratch: &Path) -> Option<Summary> {
    let rust_out = scratch.join("rust.json");
    let python_out = scratch.join("python.json");
    if !run_python(root, &python_out) {
      eprintln!("skipped: no Python environment");
      return None;
    }
    let summary = build(root, &rust_out).unwrap();
    assert_eq!(
      std::fs::read(&rust_out).unwrap(),
      std::fs::read(&python_out).unwrap()
    );
    Some(summary)
  }

  /// Folders in mixed case, a folder next to a file with the same stem, an
  /// empty file, labels, a minus sign, a bad number and a file that is not
  /// UTF-8, to check the order and the reading.
  #[test]
  fn the_list_equals_the_python_one_on_awkward_files() {
    let tmp = tempfile::tempdir().unwrap();
    let root = tmp.path().join("raw_data");
    let files: [(&str, &[u8]); 11] = [
      ("movie/a.usm.info", b"1;abc;42;movie"),
      ("Zed/x.info", b"2;h;7;"),
      ("apple/y.info", b"3;h2;9;a,b,,c"),
      ("apple.info", b"4;h3"),
      ("Apple2/z.info", b"x;h;y;l"),
      (
        "deep/er/er.bin.info",
        b"-1;h;1;\xe3\x83\xad\xe3\x82\xb9",
      ),
      ("empty.info", b""),
      ("space.info", b"\n5;h;6;l\r\n"),
      ("bad/utf8.info", b"\xff\xfe"),
      ("bad/minus.info", b"--5;h;1;l"),
      ("bad/ignored.txt", b"7;h;1;l"),
    ];
    for (name, content) in files {
      let file = root.join(name);
      std::fs::create_dir_all(file.parent().unwrap()).unwrap();
      std::fs::write(file, content).unwrap();
    }
    if let Some(summary) = assert_same_as_python(&root, tmp.path()) {
      assert_eq!(
        (summary.records, summary.unreadable),
        (8, 2)
      );
    }
  }

  /// The game's own `raw_data` on this PC (read-only), if there is one.
  #[test]
  fn the_list_equals_the_python_one_on_the_real_raw_data() {
    let config =
      cgls_server_common::config::load(&server_dir().join("server.toml"));
    let Some(root) = config.ok().and_then(|c| c.content.raw_data) else {
      eprintln!("skipped: no [content] raw_data");
      return;
    };
    if !root.is_dir() {
      eprintln!("skipped: no raw_data folder");
      return;
    }
    let tmp = tempfile::tempdir().unwrap();
    if let Some(summary) = assert_same_as_python(&root, tmp.path()) {
      assert!(summary.records > 0);
      assert_eq!(summary.unreadable, 0);
    }
  }
}
