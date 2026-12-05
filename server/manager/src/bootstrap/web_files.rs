//! Step `web-files`: every `/web/` file of the game's host from the cache
//! copies.
//!
//! Writes `<out>/web/<path>` for each cached `/web/` file (images, fonts,
//! scripts, anything) and appends to `<out>/_manifest.tsv` (path, bytes,
//! created, the copy's folder name). A path already in the manifest is
//! written again only from a newer cache entry. Only `/web/` files are
//! written, never `/api/` answers: those hold account data and stay in the
//! cache copies. Query strings are never written or printed. The server
//! serves `<out>/web` after the web app.
//!
//! This is the port of `offline_server/prepare/web_files.py`, which stays the
//! reference: the tests below run both and compare every file and the
//! manifest byte for byte. One difference: the rows of a copy are appended to
//! the manifest when the copy is done, not one by one, so after an error the
//! files written so far are written again on the next run.

use std::collections::HashMap;
use std::fmt;
use std::io::Write;
use std::path::{Path, PathBuf};

use super::webcache::{self, Cache, Entry, MAX_BODY};

const MANIFEST: &str = "_manifest.tsv";
/// Images are stored as they are; everything else may be compressed.
const IMAGE_MAGIC: [&[u8]; 3] = [b"RIFF", b"GIF8", b"\x89PNG"];

#[derive(Debug, thiserror::Error)]
pub enum Error {
  #[error(transparent)]
  Cache(#[from] webcache::Error),

  #[error("{}: {source}", .path.display())]
  Io {
    path: PathBuf,
    source: std::io::Error,
  },

  #[error("{}: line {line} is not path, bytes, created, copy", .path.display())]
  Manifest { path: PathBuf, line: usize },
}

/// What one cache copy added.
#[derive(Debug, PartialEq)]
pub struct Summary {
  label: String,
  written: usize,
  skipped: usize,
}

impl fmt::Display for Summary {
  /// The line `offline-server prepare` prints for the copy.
  fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
    write!(
      f,
      "{}: written {}, skipped (older or same) {}",
      self.label, self.written, self.skipped
    )
  }
}

/// Write the new `/web/` files of the cache folders `copies`, in that order,
/// into `out`.
///
/// # Errors
///
/// When the manifest, a cache or a file to write cannot be read or written.
pub fn build(copies: &[PathBuf], out: &Path) -> Result<Vec<Summary>, Error> {
  std::fs::create_dir_all(out).map_err(|e| io_error(out, e))?;
  let mut known = read_manifest(&out.join(MANIFEST))?;
  copies
    .iter()
    .map(|folder| copy(folder, out, &mut known))
    .collect()
}

/// The files of one cache copy that are newer than the manifest's.
fn copy(
  folder: &Path,
  out: &Path,
  known: &mut HashMap<String, u64>,
) -> Result<Summary, Error> {
  let label = folder
    .parent()
    .and_then(Path::file_name)
    .map(|name| name.to_string_lossy().into_owned())
    .unwrap_or_default();
  let mut cache = Cache::new(folder);
  let mut summary = Summary {
    label,
    written: 0,
    skipped: 0,
  };
  let mut rows = String::new();
  for entry in cache.entries()? {
    let Some(path) = web_path(&entry) else {
      continue;
    };
    if known
      .get(path)
      .is_some_and(|&created| created >= entry.created)
    {
      summary.skipped += 1;
      continue;
    }
    // A body that cannot be read is left out, as in the original.
    let body = match body_of(&mut cache, &entry) {
      Ok(body) => body,
      Err(webcache::Error::Read {
        ..
      }) => continue,
      Err(error) => return Err(error.into()),
    };
    let target = path
      .split('/')
      .filter(|part| !part.is_empty())
      .fold(out.to_path_buf(), |target, part| {
        target.join(part)
      });
    write_file(&target, &body)?;
    known.insert(path.to_string(), entry.created);
    summary.written += 1;
    rows.push_str(&manifest_row(
      path,
      body.len(),
      entry.created,
      &summary.label,
    ));
  }
  append(&out.join(MANIFEST), &rows)?;
  Ok(summary)
}

/// The path of an entry under the game's host, if it is a `/web/` file the
/// step writes: not outside its folder, with a body of a readable size.
fn web_path(entry: &Entry) -> Option<&str> {
  webcache::host_path(&entry.url).filter(|path| {
    path.starts_with("web/")
      && !path.split('/').any(|part| part == "..")
      && (1..MAX_BODY).contains(&entry.sizes[1])
  })
}

/// The body of an entry: images as they are, anything else decoded.
fn body_of(
  cache: &mut Cache,
  entry: &Entry,
) -> Result<Vec<u8>, webcache::Error> {
  let size = usize::try_from(entry.sizes[1]).unwrap_or_default();
  let raw = cache.read(entry.addrs[1], size)?;
  let is_image = IMAGE_MAGIC.iter().any(|magic| raw.starts_with(magic));
  Ok(if is_image {
    raw
  } else {
    webcache::decode(&raw)
  })
}

/// Write `body` to `target`, with its folders.
fn write_file(target: &Path, body: &[u8]) -> Result<(), Error> {
  if let Some(folder) = target.parent() {
    std::fs::create_dir_all(folder).map_err(|e| io_error(folder, e))?;
  }
  std::fs::write(target, body).map_err(|e| io_error(target, e))
}

/// The manifest's `path -> created` of earlier runs; empty without a file.
fn read_manifest(path: &Path) -> Result<HashMap<String, u64>, Error> {
  if !path.is_file() {
    return Ok(HashMap::new());
  }
  let text = std::fs::read_to_string(path).map_err(|e| io_error(path, e))?;
  text
    .lines()
    .enumerate()
    .filter(|(_, line)| !line.is_empty())
    .map(|(index, line)| {
      let fields = tab_fields(line);
      let created = fields.get(2).and_then(|field| field.parse().ok());
      match (fields.into_iter().next(), created) {
        (Some(path), Some(created)) => Ok((path, created)),
        _ => Err(Error::Manifest {
          path: path.to_path_buf(),
          line: index + 1,
        }),
      }
    })
    .collect()
}

/// The fields of a tab-separated line, with `"` quoting as Python's `csv`
/// module writes it (a quote inside a field is doubled).
fn tab_fields(line: &str) -> Vec<String> {
  let mut fields = vec![String::new()];
  let mut quoted = false;
  let mut chars = line.chars().peekable();
  while let Some(c) = chars.next() {
    match (c, quoted) {
      ('"', false) => quoted = true,
      ('"', true) if chars.peek() == Some(&'"') => {
        fields.last_mut().unwrap().push('"');
        chars.next();
      }
      ('"', true) => quoted = false,
      ('\t', false) => fields.push(String::new()),
      _ => fields.last_mut().unwrap().push(c),
    }
  }
  fields
}

/// One manifest line, quoted like Python's `csv.writer` does when a field
/// holds a tab, a quote or a line break.
fn manifest_row(path: &str, bytes: usize, created: u64, label: &str) -> String {
  let quote = |field: &str| {
    if field.contains(['\t', '"', '\n', '\r']) {
      format!("\"{}\"", field.replace('"', "\"\""))
    } else {
      field.to_string()
    }
  };
  format!(
    "{}\t{bytes}\t{created}\t{}\n",
    quote(path),
    quote(label)
  )
}

/// Append `rows` to the manifest; nothing, not even the file, when empty.
fn append(manifest: &Path, rows: &str) -> Result<(), Error> {
  if rows.is_empty() {
    return Ok(());
  }
  std::fs::OpenOptions::new()
    .create(true)
    .append(true)
    .open(manifest)
    .and_then(|mut file| file.write_all(rows.as_bytes()))
    .map_err(|e| io_error(manifest, e))
}

/// An I/O error for `path`.
fn io_error(path: &Path, source: std::io::Error) -> Error {
  Error::Io {
    path: path.to_path_buf(),
    source,
  }
}

#[cfg(test)]
pub(crate) mod tests {
  use std::collections::BTreeMap;
  use std::io::Write;

  use walkdir::WalkDir;

  use super::*;
  use crate::bootstrap::tests::{python_available, run_python, server_dir};

  /// A 256-byte index record of a cache entry whose body is in the external
  /// file `f_<file>` and whose key is stored inline.
  fn record(url: &str, created: u64, size: i32, file: u32) -> [u8; 256] {
    let mut raw = [0u8; 256];
    raw[24..32].copy_from_slice(&created.to_le_bytes());
    raw[32..36].copy_from_slice(&(url.len() as i32).to_le_bytes());
    raw[44..48].copy_from_slice(&size.to_le_bytes());
    raw[60..64].copy_from_slice(&(0x8000_0000 | file).to_le_bytes());
    raw[96..96 + url.len()].copy_from_slice(url.as_bytes());
    raw
  }

  /// A cache copy `<root>/<name>/Cache` with one `(url, created, body)` per
  /// entry; returns the `Cache` folder.
  pub(crate) fn make_copy(
    root: &Path,
    name: &str,
    entries: &[(&str, u64, &[u8])],
  ) -> PathBuf {
    let cache = root.join(name).join("Cache");
    std::fs::create_dir_all(&cache).unwrap();
    let mut index = vec![0u8; 8192];
    for (number, (url, created, body)) in entries.iter().enumerate() {
      let number = number as u32 + 1;
      index.extend(record(
        url,
        *created,
        body.len() as i32,
        number,
      ));
      std::fs::write(
        cache.join(format!("f_{number:06x}")),
        body,
      )
      .unwrap();
    }
    std::fs::write(cache.join("data_1"), index).unwrap();
    cache
  }

  /// Every file under `dir` with its content, by relative path.
  fn tree(dir: &Path) -> BTreeMap<PathBuf, Vec<u8>> {
    WalkDir::new(dir)
      .into_iter()
      .map(Result::unwrap)
      .filter(|entry| entry.file_type().is_file())
      .map(|entry| {
        let relative = entry.path().strip_prefix(dir).unwrap().to_path_buf();
        (
          relative,
          std::fs::read(entry.path()).unwrap(),
        )
      })
      .collect()
  }

  /// Run the Python step and this one on `copies`, twice (the second run
  /// skips what is in the manifest), and compare the files, the manifest and
  /// the printed summaries. `None` without a Python environment.
  fn assert_same_as_python(
    copies: &[PathBuf],
    scratch: &Path,
  ) -> Option<Vec<Summary>> {
    if !python_available() {
      eprintln!("skipped: no Python environment");
      return None;
    }
    let script = "import sys\nfrom pathlib import Path\n\
                  from offline_server.prepare import web_files\n\
                  web_files.main([Path(a) for a in sys.argv[2:]], Path(sys.argv[1]))";
    let (rust_out, python_out) = (
      scratch.join("rust"),
      scratch.join("python"),
    );
    let mut first = None;
    for _ in 0..2 {
      let args: Vec<&Path> = std::iter::once(python_out.as_path())
        .chain(copies.iter().map(PathBuf::as_path))
        .collect();
      let printed = run_python(script, &args);
      let summaries = build(copies, &rust_out).unwrap();
      let lines: String =
        summaries.iter().map(|s| format!("  {s}\n")).collect();
      assert_eq!(lines, printed);
      first.get_or_insert(summaries);
    }
    assert_eq!(tree(&rust_out), tree(&python_out));
    first
  }

  #[test]
  fn manifest_rows_survive_quoting() {
    let row = manifest_row("web/a\"b.png", 3, 7, "copy");
    assert_eq!(row, "\"web/a\"\"b.png\"\t3\t7\tcopy\n");
    assert_eq!(
      tab_fields(row.trim_end()),
      ["web/a\"b.png", "3", "7", "copy"]
    );
  }

  /// Two copies with the same path (the newer one wins, the older one is
  /// skipped), an `/api/` answer, a path with `..`, another host, a gzip
  /// body, an image and an empty body.
  #[test]
  fn the_files_equal_the_python_ones_on_awkward_entries() {
    let mut gz =
      flate2::write::GzEncoder::new(Vec::new(), flate2::Compression::fast());
    gz.write_all(b"console.log(1)").unwrap();
    let gz = gz.finish().unwrap();
    let host = "https://app.lost-stories.net/";
    let url = |path: &str| format!("{host}{path}");
    let tmp = tempfile::tempdir().unwrap();
    let old = make_copy(
      tmp.path(),
      "2026-01-01",
      &[
        (&url("web/a.txt?v=1"), 10, b"old"),
        (
          &url("api/user/get"),
          10,
          b"account data",
        ),
        (&url("web/../escape.txt"), 10, b"no"),
        (
          "https://example.com/web/other.txt",
          10,
          b"other",
        ),
        (&url("web/app.js"), 10, &gz),
        (
          &url("web/img/x.png"),
          10,
          b"\x89PNG not compressed",
        ),
        (&url("web/empty.txt"), 10, b""),
      ],
    );
    let new = make_copy(
      tmp.path(),
      "2026-02-01",
      &[
        (&url("web/a.txt"), 20, b"new"),
        (
          &url("web/app.js"),
          10,
          b"same time, skipped",
        ),
      ],
    );
    if let Some(summaries) = assert_same_as_python(&[old, new], tmp.path()) {
      assert_eq!(
        summaries
          .iter()
          .map(|s| (s.written, s.skipped))
          .collect::<Vec<_>>(),
        [(3, 0), (1, 1)]
      );
    }
  }

  /// The cache copies of this PC (read-only); the output goes to scratch.
  #[test]
  fn the_files_equal_the_python_ones_on_the_real_cache_copies() {
    let config =
      cgls_server_common::config::load(&server_dir().join("server.toml"));
    let Some(root) = config.ok().and_then(|c| c.prepare.cache_copies) else {
      eprintln!("skipped: no [prepare] cache_copies");
      return;
    };
    let Ok(copies) = webcache::copies(&root) else {
      eprintln!("skipped: no cache copies folder");
      return;
    };
    let tmp = tempfile::tempdir().unwrap();
    if let Some(summaries) = assert_same_as_python(&copies, tmp.path()) {
      assert!(summaries.iter().any(|summary| summary.written > 0));
    }
  }
}
