//! Code shared by the manager (`server/manager/`) and a later Rust server: the ids
//! and times the game uses, the account file (`account`) and the server's
//! settings file (`config`).

pub mod account;
pub mod config;

use jiff::ZonedDateTime;
use jiff::tz::{Offset, TimeZone};
use nutype::nutype;
use uuid::Uuid;

const CROCKFORD: &[u8; 32] = b"0123456789ABCDEFGHJKMNPQRSTVWXYZ";

// Ids ------------------------------------------------------------------------

/// The id of one row, the format of the game's row ids (store.py
/// `new_row_id`): 26 characters, 48 bits of milliseconds since 1970, then 80
/// random bits, in Crockford base 32 (so ids sort by time). Not the id of an
/// account: that is an [`AccountId`].
///
/// ```
/// use cgls_server_common::RowId;
///
/// assert!(RowId::default().to_string().parse::<RowId>().is_ok());
/// assert!("not-a-row-id".parse::<RowId>().is_err());
/// ```
#[nutype(
  validate(with = check_row_id, error = InvalidRowId),
  derive(
    Debug, Clone, PartialEq, Eq, PartialOrd, Ord, Hash, Display, FromStr,
    AsRef, Serialize, Deserialize
  )
)]
pub struct RowId(String);

#[derive(Debug, thiserror::Error)]
#[error(
  "{0:?} is not a row id: 26 characters of 0-9 and A-Z without I, L, O, U"
)]
pub struct InvalidRowId(String);

/// The check behind [`RowId`].
fn check_row_id(text: &str) -> Result<(), InvalidRowId> {
  if text.len() == 26 && text.bytes().all(|b| CROCKFORD.contains(&b)) {
    Ok(())
  } else {
    Err(InvalidRowId(text.to_string()))
  }
}

impl RowId {
  /// The id as text.
  pub fn as_str(&self) -> &str {
    self.as_ref()
  }
}

impl Default for RowId {
  fn default() -> Self {
    let millis =
      u128::try_from(jiff::Timestamp::now().as_millisecond()).unwrap_or(0);
    // 80 random bits from a v4 UUID: its version and variant bits are
    // bytes 6 and 8, so leave those out.
    let uuid = Uuid::new_v4();
    let bytes = uuid.as_bytes();
    let random = [&bytes[0..6], &bytes[9..13]]
      .concat()
      .iter()
      .fold(0u128, |acc, byte| {
        (acc << 8) | u128::from(*byte)
      });
    let value = (millis << 80) | random;
    let text: String = (0..26)
      .rev()
      .map(|i| char::from(CROCKFORD[((value >> (5 * i)) & 31) as usize]))
      .collect();
    Self::try_new(text).expect("26 characters of the alphabet")
  }
}

/// The id of an account (`snsUserId`, also the name of its file, so it must
/// not be able to point outside the database folder): 1 to 64 letters, digits
/// and hyphens, as the Python store accepts. It can only be made by parsing.
///
/// ```
/// use cgls_server_common::AccountId;
///
/// assert!("abc-1".parse::<AccountId>().is_ok());
/// assert!("../x".parse::<AccountId>().is_err());
/// assert!("".parse::<AccountId>().is_err());
/// assert!("a".repeat(65).parse::<AccountId>().is_err());
/// ```
#[nutype(
  validate(with = check_account_id, error = InvalidAccountId),
  derive(
    Debug, Clone, PartialEq, Eq, PartialOrd, Ord, Hash, Display, FromStr,
    AsRef, Serialize, Deserialize
  )
)]
pub struct AccountId(String);

#[derive(Debug, thiserror::Error)]
#[error("{0:?} is not an account id: use 1 to 64 letters, digits and hyphens")]
pub struct InvalidAccountId(String);

/// The check behind [`AccountId`].
fn check_account_id(text: &str) -> Result<(), InvalidAccountId> {
  let valid = (1..=64).contains(&text.len())
    && text.chars().all(|c| c.is_ascii_alphanumeric() || c == '-');
  if valid {
    Ok(())
  } else {
    Err(InvalidAccountId(text.to_string()))
  }
}

impl AccountId {
  /// The account of `[login] fixed_user` (store.py FIXED_SNS_USER_ID).
  pub fn fixed() -> Self {
    Self::try_new("00000000-0000-4000-8000-000000000001")
      .expect("a valid account id")
  }

  /// A new random UUID.
  pub fn random() -> Self {
    Self::try_new(Uuid::new_v4().to_string()).expect("a UUID is an account id")
  }

  /// The id as text.
  pub fn as_str(&self) -> &str {
    self.as_ref()
  }
}

// Times ----------------------------------------------------------------------

/// Microsecond precision with the offset, e.g. `2026-11-20T12:00:00.123456+09:00`.
const TIME_FORMAT: &str = "%Y-%m-%dT%H:%M:%S.%6f%:z";

/// Japan Standard Time, +09:00 all year.
fn japan() -> TimeZone {
  TimeZone::fixed(Offset::constant(9))
}

/// Now in Japan time, as the server writes times (store.py `now`).
pub fn now() -> String {
  let time: &ZonedDateTime = &ZonedDateTime::now().with_time_zone(japan());
  time.strftime(TIME_FORMAT).to_string()
}

/// Midnight of the day before today in Japan time, as Python's
/// `isoformat()` writes it (`2026-12-05T00:00:00+09:00`).
pub fn yesterday() -> String {
  let today = ZonedDateTime::now().with_time_zone(japan());
  let midnight = japan()
    .to_zoned_datetime(
      today
        .date()
        .yesterday()
        .expect("a day before today")
        .at(0, 0, 0, 0),
    )
    .expect("midnight exists in Japan time");
  midnight.strftime("%Y-%m-%dT%H:%M:%S%:z").to_string()
}

#[cfg(test)]
mod tests {
  use super::*;

  #[test]
  fn row_ids_have_the_games_shape_and_sort_by_time() {
    let first = RowId::default();
    assert_eq!(first.as_str().len(), 26);
    assert!(first.as_str().bytes().all(|b| CROCKFORD.contains(&b)));
    assert_ne!(first, RowId::default());
    std::thread::sleep(std::time::Duration::from_millis(2));
    assert!(first < RowId::default());
  }
}
