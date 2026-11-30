//! The typed account must lose nothing: every account file of the server's
//! database folder is read into the models and written back to JSON, and the
//! JSON must be what the file holds (the order of keys apart). Skipped when
//! the folder is missing.

use std::path::{Path, PathBuf};

use cgls_server_common::AccountId;
use cgls_server_common::account::{self};
use serde_json::Value;

#[test]
fn every_account_of_the_database_folder_reads_and_writes_back_unchanged() {
  let data_dir =
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../offline-server/data");
  let Ok(entries) = std::fs::read_dir(data_dir.join("accounts")) else {
    eprintln!(
      "skipped: no accounts in {}",
      data_dir.display()
    );
    return;
  };
  let mut checked = 0;
  for path in entries.flatten().map(|entry| entry.path()) {
    let Some(id) = path
      .file_stem()
      .and_then(|stem| stem.to_str())
      .and_then(|stem| stem.parse::<AccountId>().ok())
      .filter(|_| path.extension().is_some_and(|ext| ext == "json"))
    else {
      continue;
    };
    let file: Value = serde_json::from_slice(
      &std::fs::read({
        let data_dir: &Path = &data_dir;
        let id: &AccountId = &id;
        data_dir.join("accounts").join(format!("{id}.json"))
      })
      .unwrap(),
    )
    .unwrap();
    let typed = account::read(&data_dir, &id)
      .unwrap_or_else(|error| panic!("{id}: {error}"));
    assert_eq!(
      serde_json::to_value(&typed).unwrap(),
      file,
      "{id}"
    );
    checked += 1;
  }
  eprintln!("{checked} accounts");
}
