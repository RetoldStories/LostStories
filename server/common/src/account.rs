//! The account file: `accounts/<snsUserId>.json` in the database folder (kind
//! `files`), the layout of the Python store, as typed models. `models` holds
//! the object and row models.

mod models;

use std::io::Write;
use std::path::{Path, PathBuf};

use derive_more::{Display, FromStr};
use indexmap::IndexMap;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use serde_with::{DeserializeFromStr, SerializeDisplay};

use crate::{AccountId, RowId, now};
pub use models::*;

/// One table of an account: its rows by their key in the file.
pub type Table<K, V> = IndexMap<K, V>;

/// A row key that is a number in the file (`"101"`), as the game's own ids.
#[derive(
  Clone,
  Copy,
  Debug,
  PartialEq,
  Eq,
  PartialOrd,
  Ord,
  Hash,
  Display,
  FromStr,
  SerializeDisplay,
  DeserializeFromStr,
)]
pub struct IntKey(pub i64);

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
  #[error("{}: belongs to the account {found}", .path.display())]
  WrongId { path: PathBuf, found: AccountId },
}

/// An account as the file holds it.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Account {
  pub sns_user_id: AccountId,
  /// Always null so far, so the type is a guess.
  pub viewer_id: Option<String>,
  pub created_at: String,
  pub objects: Objects,
  pub rows: Rows,
}

/// The one-of-a-kind models of an account. Models the server made that are not
/// listed here land in `other`, untyped.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Objects {
  pub user: User,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_arena: Option<UserArena>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub game_user: Option<GameUser>,
  #[serde(flatten)]
  pub other: IndexMap<String, Value>,
}

/// Read an account; the file must hold the account it is named after.
pub fn read(data_dir: &Path, id: &AccountId) -> Result<Account, Error> {
  let path = {
    let id: &AccountId = id;
    data_dir.join("accounts").join(format!("{id}.json"))
  };
  let text = std::fs::read_to_string(&path).map_err(|source| Error::Io {
    path: path.clone(),
    source,
  })?;
  let account: Account =
    serde_json::from_str(&text).map_err(|source| Error::Json {
      path: path.clone(),
      source,
    })?;
  if account.sns_user_id != *id {
    return Err(Error::WrongId {
      path,
      found: account.sns_user_id,
    });
  }
  Ok(account)
}

/// A new account whose tutorial is finished, with only its `user` object
/// (store.py `create_user` with `tutorial_id=None`). The values the real
/// server would choose are unknown and guessed, as in Python.
pub fn new_account(id: &AccountId) -> Account {
  let created = now();
  let user = User {
    birth_day: String::new(),
    chapter_id: 1,
    created_at: created.clone(),
    external_platform: String::new(),
    id: RowId::default(),
    identity_provider: String::new(),
    model: String::new(),
    monthly_purchase: 0,
    os: String::new(),
    part_id: 1,
    platform: String::new(),
    purchase_at: String::new(),
    relink: Some(false),
    sns_user_id: Some(id.to_string()),
    start_dash_campaign_expired_at: String::new(),
    start_dash_gacha_expired_at: String::new(),
    start_dash_login_bonus_expired_at: String::new(),
    tutorial_id: None,
    total_purchase: 0,
    transfer_id: String::new(),
  };
  Account {
    sns_user_id: id.clone(),
    viewer_id: None,
    created_at: created,
    objects: Objects {
      user,
      user_arena: None,
      game_user: None,
      other: IndexMap::new(),
    },
    rows: Rows::default(),
  }
}

/// Write an account as the Python store does (UTF-8, indent 1), through a
/// temporary file so a reader never sees half of it.
pub fn write_account(
  data_dir: &Path,
  account: &Account,
) -> std::io::Result<PathBuf> {
  let file = {
    let id: &AccountId = &account.sns_user_id;
    data_dir.join("accounts").join(format!("{id}.json"))
  };
  std::fs::create_dir_all(data_dir.join("accounts"))?;
  let temp = file.with_extension("json.tmp");
  let mut text = Vec::new();
  let formatter = serde_json::ser::PrettyFormatter::with_indent(b" ");
  let mut serializer =
    serde_json::Serializer::with_formatter(&mut text, formatter);
  account
    .serialize(&mut serializer)
    .map_err(std::io::Error::other)?;
  let mut out = std::fs::File::create(&temp)?;
  out.write_all(&text)?;
  out.sync_all()?;
  std::fs::rename(&temp, &file)?;
  Ok(file)
}

#[cfg(test)]
mod tests {
  use serde_json::json;

  use super::*;

  #[test]
  fn a_new_account_is_consistent() {
    let id = AccountId::fixed();
    let account = new_account(&id);
    assert_eq!(account.sns_user_id, id);
    let user = &account.objects.user;
    assert_eq!(
      user.sns_user_id.as_deref(),
      Some(id.as_str())
    );
    assert_eq!(user.created_at, account.created_at);
    assert_eq!(user.tutorial_id, None);
  }

  #[test]
  fn writing_and_reading_lose_nothing_and_keep_japanese_text() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path().to_path_buf();
    let id: AccountId = "abc-1".parse().unwrap();
    let mut account = new_account(&id);
    account.objects.other.insert(
      "questResult".into(),
      json!({"name": "テスト"}),
    );
    account.rows.other.insert(
      "hiddenList".into(),
      IndexMap::from([("k".into(), json!(1))]),
    );
    let file = write_account(&dir, &account).unwrap();
    let text = std::fs::read_to_string(&file).unwrap();
    assert!(text.starts_with("{\n \"snsUserId\": \"abc-1\",\n"));
    assert!(text.contains("\"name\": \"テスト\""));
    assert!(!file.with_extension("json.tmp").exists());
    assert_eq!(read(&dir, &id).unwrap(), account);
  }

  #[test]
  fn a_file_must_hold_the_account_it_is_named_after() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path().to_path_buf();
    let (one, two): (AccountId, AccountId) = (
      "one".parse().unwrap(),
      "two".parse().unwrap(),
    );
    write_account(&dir, &new_account(&one)).unwrap();
    std::fs::rename(
      {
        let data_dir: &Path = &dir;
        let id: &AccountId = &one;
        data_dir.join("accounts").join(format!("{id}.json"))
      },
      {
        let data_dir: &Path = &dir;
        let id: &AccountId = &two;
        data_dir.join("accounts").join(format!("{id}.json"))
      },
    )
    .unwrap();
    assert!(matches!(
      read(&dir, &two),
      Err(Error::WrongId { .. })
    ));
  }
}
