//! Copies of the web view's cache (Chromium's block-file cache) and the game
//! host's paths in it.
//!
//! This is the port of the cache reader in `offline_server/prepare/
//! webcache.py`, itself a copy of `contrib/collect_game_data.py`. The Python
//! copy stays the reference: the tests of the steps that use this module run
//! both and compare what they write.

use std::collections::HashMap;
use std::fs::File;
use std::io::Read;
use std::path::{Path, PathBuf};

/// The game's host, whose answers are the cache entries that matter.
const HOST: &str = "app.lost-stories.net";
/// Answers of this size or larger are not read.
pub const MAX_BODY: i32 = 64 * 1024 * 1024;
/// The size of the header of every block file and of the index.
const HEADER_SIZE: usize = 8192;
/// The size of an index entry in `data_1`.
const ENTRY_SIZE: usize = 256;
/// Where an entry's key starts, and the key size it can hold inline.
const KEY_START: usize = 96;

#[derive(Debug, thiserror::Error)]
pub enum Error {
  #[error("{}: {source}", .path.display())]
  Read {
    path: PathBuf,
    source: std::io::Error,
  },

  #[error("address {0:#010x} points into a block file of an unknown type")]
  UnknownBlock(u32),
}

/// One index entry: a cached URL with the sizes and addresses of its four
/// streams (stream 0 is the headers, stream 1 the body).
#[derive(Debug)]
pub struct Entry {
  pub url: String,
  pub created: u64,
  pub sizes: [i32; 4],
  pub addrs: [u32; 4],
}

/// Read-only access to one copy of the cache folder.
pub struct Cache {
  folder: PathBuf,
  /// Block files read so far, by their number.
  blocks: HashMap<u32, Vec<u8>>,
}

impl Cache {
  /// A reader for the cache folder `folder` (the one with `data_1` in it).
  pub fn new(folder: &Path) -> Self {
    Self {
      folder: folder.to_path_buf(),
      blocks: HashMap::new(),
    }
  }

  /// The first `size` bytes at `addr`: from an external file `f_NNNNNN` or
  /// from a block file. An address without the "in use" bit is empty.
  ///
  /// # Errors
  ///
  /// [`Error::Read`] when the file cannot be read, [`Error::UnknownBlock`] for
  /// a block file type this reader does not know.
  pub fn read(&mut self, addr: u32, size: usize) -> Result<Vec<u8>, Error> {
    if addr & 0x8000_0000 == 0 {
      return Ok(Vec::new());
    }
    let kind = (addr >> 28) & 7;
    if kind == 0 {
      let name = format!("f_{:06x}", addr & 0x0FFF_FFFF);
      return self.read_file(&name, size);
    }
    let block_size = match kind {
      2 => 256,
      3 => 1024,
      4 => 4096,
      _ => return Err(Error::UnknownBlock(addr)),
    };
    let number = (addr >> 16) & 0xFF;
    if !self.blocks.contains_key(&number) {
      let data = std::fs::read(self.folder.join(format!("data_{number}")))
        .map_err(|source| self.error(&format!("data_{number}"), source))?;
      self.blocks.insert(number, data);
    }
    let start = HEADER_SIZE + (addr & 0xFFFF) as usize * block_size;
    let data = self.blocks[&number].get(start..).unwrap_or_default();
    Ok(data[..size.min(data.len())].to_vec())
  }

  /// At most `size` bytes from the start of the file `name` in the folder.
  fn read_file(&self, name: &str, size: usize) -> Result<Vec<u8>, Error> {
    let mut bytes = Vec::new();
    File::open(self.folder.join(name))
      .and_then(|file| file.take(size as u64).read_to_end(&mut bytes))
      .map_err(|source| self.error(name, source))?;
    Ok(bytes)
  }

  /// A read error for the file `name` of this cache.
  fn error(&self, name: &str, source: std::io::Error) -> Error {
    Error::Read {
      path: self.folder.join(name),
      source,
    }
  }

  /// Every entry of the index that has a URL, in index order.
  ///
  /// # Errors
  ///
  /// When the index or the file of a long key cannot be read.
  pub fn entries(&mut self) -> Result<Vec<Entry>, Error> {
    let index = std::fs::read(self.folder.join("data_1"))
      .map_err(|source| self.error("data_1", source))?;
    let (records, _) = index
      .get(HEADER_SIZE..)
      .unwrap_or_default()
      .as_chunks::<ENTRY_SIZE>();
    records
      .iter()
      .filter_map(|raw| self.entry(raw).transpose())
      .collect()
  }

  /// The entry in one 256-byte index record, if it holds a URL.
  fn entry(&mut self, raw: &[u8; ENTRY_SIZE]) -> Result<Option<Entry>, Error> {
    let created = u64::from_le_bytes(le(raw, 24));
    let key_len = i32::from_le_bytes(le(raw, 32));
    let long_key = u32::from_le_bytes(le(raw, 36));
    let Ok(key_len) = usize::try_from(key_len) else {
      return Ok(None);
    };
    if created == 0 || key_len == 0 || key_len >= 8192 {
      return Ok(None);
    }
    let key = if long_key == 0 {
      raw[KEY_START..(KEY_START + key_len).min(ENTRY_SIZE)].to_vec()
    } else {
      self.read(long_key, key_len)?
    };
    Ok(find_url(&key).map(|url| Entry {
      url,
      created,
      sizes: std::array::from_fn(|i| i32::from_le_bytes(le(raw, 40 + 4 * i))),
      addrs: std::array::from_fn(|i| u32::from_le_bytes(le(raw, 56 + 4 * i))),
    }))
  }
}

/// `N` bytes of `bytes` from `at`; the callers stay inside the index record.
fn le<const N: usize>(bytes: &[u8], at: usize) -> [u8; N] {
  bytes[at..at + N].try_into().expect("a slice of N bytes")
}

/// The first `http(s)://` URL in a key: it runs to the next white space or
/// NUL byte, and bytes outside ASCII are dropped.
fn find_url(key: &[u8]) -> Option<String> {
  // `\s` of a Python bytes pattern also holds the vertical tab.
  let ends_url = |b: &u8| b.is_ascii_whitespace() || matches!(b, 0 | 0x0B);
  (0..key.len()).find_map(|start| {
    let rest = &key[start..];
    let scheme = [&b"http://"[..], b"https://"]
      .into_iter()
      .find(|scheme| rest.starts_with(scheme))?;
    let len = rest.iter().position(ends_url).unwrap_or(rest.len());
    // The URL needs at least one character after the scheme.
    (len > scheme.len()).then(|| {
      rest[..len]
        .iter()
        .filter(|b| b.is_ascii())
        .map(|&b| char::from(b))
        .collect()
    })
  })
}

/// The cache folders in `root`: `<name>/Cache` with a `data_1` in it, in name
/// order. Name the copies by date.
///
/// # Errors
///
/// When `root` cannot be read.
pub fn copies(root: &Path) -> std::io::Result<Vec<PathBuf>> {
  let mut folders: Vec<PathBuf> = std::fs::read_dir(root)?
    .filter_map(Result::ok)
    .map(|entry| entry.path().join("Cache"))
    .filter(|cache| cache.join("data_1").is_file())
    .collect();
  // Python sorts paths without regard to case on Windows.
  folders.sort_by_key(|folder| folder.to_string_lossy().to_lowercase());
  Ok(folders)
}

/// The path after the game's host, without the query; `None` for another host.
pub fn host_path(url: &str) -> Option<&str> {
  let clean = url.split('?').next().unwrap_or(url);
  clean.split_once(&format!("{HOST}/")).map(|(_, path)| path)
}

/// The body as the server meant it: brotli, gzip or deflate undone, the
/// first that reads it; a body none of them reads is returned as it is.
pub fn decode(body: &[u8]) -> Vec<u8> {
  brotli(body)
    .or_else(|| gzip(body))
    .or_else(|| zlib(body))
    .unwrap_or_else(|| body.to_vec())
}

/// The body read as brotli, if it is one.
fn brotli(body: &[u8]) -> Option<Vec<u8>> {
  let mut out = Vec::new();
  brotli_decompressor::BrotliDecompress(&mut &body[..], &mut out).ok()?;
  Some(out)
}

/// The body read as gzip (one or more members), if it is one.
fn gzip(body: &[u8]) -> Option<Vec<u8>> {
  let mut out = Vec::new();
  flate2::read::MultiGzDecoder::new(body)
    .read_to_end(&mut out)
    .ok()?;
  Some(out)
}

/// The body read as zlib-wrapped deflate, if it is one.
fn zlib(body: &[u8]) -> Option<Vec<u8>> {
  let mut out = Vec::new();
  flate2::read::ZlibDecoder::new(body)
    .read_to_end(&mut out)
    .ok()?;
  Some(out)
}

#[cfg(test)]
mod tests {
  use std::io::Write;

  use super::*;

  #[test]
  fn the_url_is_the_first_one_up_to_white_space() {
    assert_eq!(
      find_url(b"1/0/_dk_ https://app.lost-stories.net/web/a.js?x=1 \x00 tail"),
      Some("https://app.lost-stories.net/web/a.js?x=1".into())
    );
    assert_eq!(find_url(b"http://"), None);
    assert_eq!(find_url(b"no url"), None);
  }

  #[test]
  fn only_the_game_hosts_paths_are_kept_without_the_query() {
    assert_eq!(
      host_path("https://app.lost-stories.net/web/a.js?x=1"),
      Some("web/a.js")
    );
    assert_eq!(
      host_path("https://example.com/web/a.js"),
      None
    );
  }

  #[test]
  fn decode_undoes_gzip_and_deflate_and_leaves_other_bodies() {
    let text = b"hello hello hello";
    let mut gz =
      flate2::write::GzEncoder::new(Vec::new(), flate2::Compression::fast());
    gz.write_all(text).unwrap();
    let mut z =
      flate2::write::ZlibEncoder::new(Vec::new(), flate2::Compression::fast());
    z.write_all(text).unwrap();
    assert_eq!(decode(&gz.finish().unwrap()), text);
    assert_eq!(decode(&z.finish().unwrap()), text);
    assert_eq!(
      decode(b"{\"plain\":true}"),
      b"{\"plain\":true}"
    );
  }
}
