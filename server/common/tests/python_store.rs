//! The account file must be what the Python store writes. Makes the same new
//! account with both and compares them, apart from the row id and the times.
//! Skipped when the server's Python environment is missing.

use std::path::PathBuf;
use std::process::Command;

use cgls_server_common::AccountId;
use cgls_server_common::account::{new_account, write_account};
use serde_json::Value;

const ID: &str = "00000000-0000-4000-8000-0000000000aa";

/// The server's folder, next to this workspace.
fn server_dir() -> PathBuf {
  PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../offline-server")
}

/// Python of the server's hatch environment (it may not exist).
fn python() -> PathBuf {
  let env = server_dir().join(".venv").join("default");
  if cfg!(windows) {
    env.join("Scripts").join("python.exe")
  } else {
    env.join("bin").join("python")
  }
}

/// The account with its row id and times blanked, as text in key order.
fn normalised(data_dir: &std::path::Path, id: &AccountId) -> String {
  let text = std::fs::read_to_string({
    let id: &AccountId = id;
    data_dir.join("accounts").join(format!("{id}.json"))
  })
  .unwrap();
  let mut account: Value = serde_json::from_str(&text).unwrap();
  account["createdAt"] = "T".into();
  account["objects"]["user"]["createdAt"] = "T".into();
  account["objects"]["user"]["id"] = "ID".into();
  serde_json::to_string_pretty(&account).unwrap()
}

#[test]
fn a_new_account_equals_the_python_stores() {
  if !python().is_file() {
    eprintln!(
      "skipped: no Python environment at {}",
      python().display()
    );
    return;
  }
  let tmp = tempfile::tempdir().unwrap();
  let root = tmp.path().to_path_buf();
  let (rust_dir, python_dir) = (root.join("rust"), root.join("python"));
  let id: AccountId = ID.parse().unwrap();
  write_account(&rust_dir, &new_account(&id)).unwrap();
  let status = Command::new(python())
    .current_dir(server_dir())
    .args(["-X", "utf8", "-c"])
    .arg(
      "import sys\n\
             from offline_server.store import Store\n\
             Store(sys.argv[1] + '/accounts').create_user(\
             sns_user_id=sys.argv[2], tutorial_id=None)",
    )
    .arg(&python_dir)
    .arg(ID)
    .status()
    .unwrap();
  assert!(status.success());
  assert_eq!(
    normalised(&rust_dir, &id),
    normalised(&python_dir, &id)
  );
}
