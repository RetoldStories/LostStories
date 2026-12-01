//! Walking folders in the order Python sorts paths on Windows.

use std::cmp::Ordering;
use std::path::Path;

use walkdir::{DirEntry, WalkDir};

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

/// A walk of everything under `root` in the order of `sorted(root.rglob(...))`
/// in Python on Windows.
pub fn sorted(root: &Path) -> WalkDir {
  WalkDir::new(root).sort_by(by_name)
}
