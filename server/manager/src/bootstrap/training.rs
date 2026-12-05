//! Step `training`: game data for training that no master list holds.
//!
//! Writes one JSON file (`[content] training`) with:
//! - `rooms`: the `trainingRoom` objects (rewards, bonus levels and their
//!   costs, open conditions) from captured answers (any `*.response.json`
//!   under the capture folders; the last one seen per `trainingRoomId`
//!   wins). Only these objects are kept, no account data;
//! - `expArr`: card experience per level and rarity (`RARE_1` to `RARE_4`),
//!   from the web app's `CardUtil.js`;
//! - `growth`: stat growth per `growthType` (`NEAR`, `FAR`, `HP`, `DEF`),
//!   from the same file.
//!
//! Both tables exist only in the client code (`server/docs/42-training.md`).
//!
//! This is the port of `offline_server/prepare/training.py`, which stays the
//! reference: the tests below run both and compare the file and the printed
//! line. The file has `"\n"` line ends here; Python writes `"\r\n"` on
//! Windows, and the server reads both.

use std::collections::BTreeMap;
use std::fmt;
use std::path::{Path, PathBuf};

use serde_json::{Map, Value};

use super::python::py_str;
use super::{json, walk};

#[derive(Debug, thiserror::Error)]
pub enum Error {
  #[error("{}: {source}", .path.display())]
  Io {
    path: PathBuf,
    source: std::io::Error,
  },

  #[error("no trainingRoom found in {}", join(.0))]
  NoRoom(Vec<PathBuf>),

  #[error("{}: {reason}", .path.display())]
  Source { path: PathBuf, reason: &'static str },

  #[error(transparent)]
  Json(#[from] serde_json::Error),
}

/// The paths as one comma-separated text.
fn join(paths: &[PathBuf]) -> String {
  paths
    .iter()
    .map(|path| path.display().to_string())
    .collect::<Vec<_>>()
    .join(", ")
}

/// The line `offline-server prepare` prints.
#[derive(Debug, PartialEq)]
pub struct Summary(String);

impl fmt::Display for Summary {
  fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
    write!(f, "  {}", self.0)
  }
}

/// A character that can be part of a name (`\w` of Python's `re`).
fn is_word(c: char) -> bool {
  c.is_alphanumeric() || c == '_'
}

/// Put the bare keys after `{` or `,` in double quotes.
fn quote_keys(text: &str) -> String {
  let chars: Vec<char> = text.chars().collect();
  let mut out = String::with_capacity(text.len() + 16);
  let mut i = 0;
  while i < chars.len() {
    if matches!(chars[i], '{' | ',') {
      let name_end = chars
        .get(i + 1)
        .filter(|c| c.is_ascii_alphabetic() || **c == '_')
        .map(|_| {
          (i + 2..chars.len())
            .find(|&j| !is_word(chars[j]))
            .unwrap_or(chars.len())
        });
      if let Some(end) = name_end.filter(|&end| chars.get(end) == Some(&':')) {
        out.push(chars[i]);
        out.push('"');
        out.extend(&chars[i + 1..end]);
        out.push_str("\":");
        i = end + 1;
        continue;
      }
    }
    out.push(chars[i]);
    i += 1;
  }
  out
}

/// Write a number that starts with a dot (`.5`) with a leading zero.
fn leading_zeros(text: &str) -> String {
  let chars: Vec<char> = text.chars().collect();
  let mut out = String::with_capacity(text.len() + 8);
  let mut i = 0;
  while i < chars.len() {
    if matches!(chars[i], ':' | ',' | '[') && chars.get(i + 1) == Some(&'.') {
      out.push(chars[i]);
      out.push_str("0.");
      i += 2;
    } else {
      out.push(chars[i]);
      i += 1;
    }
  }
  out
}

/// Write numbers with an exponent (`1e3`, `2.5e1`) as integers, cut at the
/// decimal point as Python's `int(float(...))` does. `None` when a number
/// is too large for a float.
fn whole_exponents(text: &str) -> Option<String> {
  let chars: Vec<char> = text.chars().collect();
  let digits_from = |from: usize| {
    (from..chars.len())
      .find(|&j| !chars[j].is_ascii_digit())
      .unwrap_or(chars.len())
  };
  let mut out = String::with_capacity(text.len());
  let mut i = 0;
  while i < chars.len() {
    if chars[i].is_ascii_digit() {
      let mut end = digits_from(i);
      if chars.get(end) == Some(&'.')
        && chars.get(end + 1).is_some_and(char::is_ascii_digit)
      {
        end = digits_from(end + 1);
      }
      if chars.get(end) == Some(&'e')
        && chars.get(end + 1).is_some_and(char::is_ascii_digit)
      {
        let stop = digits_from(end + 1);
        let value: f64 =
          chars[i..stop].iter().collect::<String>().parse().ok()?;
        if !value.is_finite() {
          return None;
        }
        out.push_str(&format!("{:.0}", value.trunc()));
        i = stop;
        continue;
      }
    }
    out.push(chars[i]);
    i += 1;
  }
  Some(out)
}

/// The JS object literal that starts with the `{` at `src[start]`, as JSON
/// data (keys bare, numbers like `.5`).
fn js_object(src: &str, start: usize, path: &Path) -> Result<Value, Error> {
  let mut depth = 0_i32;
  let mut end = src.len();
  for (offset, c) in src[start..].char_indices() {
    depth += match c {
      '{' => 1,
      '}' => -1,
      _ => 0,
    };
    if depth == 0 {
      end = start + offset + c.len_utf8();
      break;
    }
  }
  let text = whole_exponents(&leading_zeros(&quote_keys(
    &src[start..end],
  )))
  .ok_or_else(|| Error::Source {
    path: path.to_path_buf(),
    reason: "a number with an exponent is too large",
  })?;
  Ok(serde_json::from_str(&text)?)
}

/// The experience table (levels as integers) and the growth table of
/// `CardUtil.js`.
fn card_tables(card_util: &Path) -> Result<(Map<String, Value>, Value), Error> {
  let src = std::fs::read_to_string(card_util).map_err(|source| Error::Io {
    path: card_util.to_path_buf(),
    source,
  })?;
  let missing = |reason| Error::Source {
    path: card_util.to_path_buf(),
    reason,
  };
  let exp_at = src
    .find("expArr:{")
    .ok_or_else(|| missing("no expArr:{ found"))?
    + "expArr:".len();
  let balance = src
    .find("BALANCE_BALANCE:{NEAR")
    .ok_or_else(|| missing("no BALANCE_BALANCE:{NEAR found"))?;
  let growth_at = src[..balance]
    .rfind("={")
    .ok_or_else(|| missing("no ={ before BALANCE_BALANCE"))?
    + 1;
  let Value::Object(exp) = js_object(&src, exp_at, card_util)? else {
    return Err(missing("expArr is not an object"));
  };
  let growth = js_object(&src, growth_at, card_util)?;
  let exp = exp
    .into_iter()
    .map(|(name, row)| {
      let Value::Array(levels) = row else {
        return Err(missing("an expArr row is not a list"));
      };
      let levels = levels
        .iter()
        .map(|level| {
          level
            .as_i64()
            .or_else(|| level.as_f64().map(|float| float.trunc() as i64))
            .map(Value::from)
            .ok_or_else(|| missing("an expArr level is not a number"))
        })
        .collect::<Result<Vec<_>, _>>()?;
      Ok((name, Value::Array(levels)))
    })
    .collect::<Result<_, Error>>()?;
  Ok((exp, growth))
}

/// The `trainingRoom` objects of the captured answers, by room id (the last
/// one seen wins), in the order of the ids.
fn rooms(captures: &[PathBuf]) -> Result<Vec<(i64, Value)>, Error> {
  let found = captures
    .iter()
    .flat_map(|root| {
      walk::sorted(root)
        .into_iter()
        .filter_map(Result::ok)
        .filter(|entry| {
          entry.file_type().is_file()
            && entry
              .file_name()
              .to_string_lossy()
              .to_lowercase()
              .ends_with(".response.json")
        })
    })
    .try_fold(BTreeMap::new(), |mut found, entry| {
      let bytes = std::fs::read(entry.path()).map_err(|source| Error::Io {
        path: entry.path().to_path_buf(),
        source,
      })?;
      let Ok(Value::Object(answer)) = serde_json::from_slice(&bytes) else {
        return Ok(found);
      };
      let Some(Value::Array(rows)) = answer.get("userTrainingList") else {
        return Ok(found);
      };
      for row in rows.iter().filter_map(Value::as_object) {
        let Some(room) = row.get("trainingRoom").filter(|room| match room {
          Value::Object(fields) => !fields.is_empty(),
          Value::Array(items) => !items.is_empty(),
          Value::String(text) => !text.is_empty(),
          Value::Number(number) => number.as_f64() != Some(0.0),
          Value::Bool(flag) => *flag,
          Value::Null => false,
        }) else {
          continue;
        };
        let id = row
          .get("trainingRoomId")
          .and_then(Value::as_i64)
          .ok_or_else(|| Error::Source {
            path: entry.path().to_path_buf(),
            reason: "a training row without a numeric trainingRoomId",
          })?;
        found.insert(id, room.clone());
      }
      Ok::<_, Error>(found)
    })?;
  Ok(found.into_iter().collect())
}

/// Collect the training rooms under the `captures` folders, the tables of
/// `card_util` (`CardUtil.js`) and write them to `out`.
///
/// # Errors
///
/// When `card_util` or a capture file cannot be read or understood, no room
/// is found, or `out` cannot be written.
pub fn build(
  captures: &[PathBuf],
  card_util: &Path,
  out: &Path,
) -> Result<Summary, Error> {
  let (exp, growth) = card_tables(card_util)?;
  let rooms = rooms(captures)?;
  if rooms.is_empty() {
    return Err(Error::NoRoom(captures.to_vec()));
  }
  let ids = rooms
    .iter()
    .map(|(_, room)| {
      room
        .get("trainingRoomId")
        .and_then(Value::as_i64)
        .ok_or_else(|| Error::Source {
          path: captures.first().cloned().unwrap_or_default(),
          reason: "a trainingRoom without a numeric trainingRoomId",
        })
    })
    .collect::<Result<Vec<i64>, _>>()?;
  let levels = exp.values().next().map_or(0, |row| match row {
    Value::Array(items) => items.len(),
    _ => 0,
  });
  let mut names: Vec<&String> = exp.keys().collect();
  names.sort();
  let names = names
    .iter()
    .map(|name| py_str(name))
    .collect::<Vec<_>>()
    .join(", ");
  let growth_types = growth.as_object().map_or(0, Map::len);
  let room_count = rooms.len();
  let text = json::to_string_indented(&Map::from_iter([
    (
      "rooms".to_owned(),
      Value::Array(rooms.into_iter().map(|(_, room)| room).collect()),
    ),
    ("expArr".to_owned(), Value::Object(exp)),
    ("growth".to_owned(), growth),
  ]))?;
  let write = |source| Error::Io {
    path: out.to_path_buf(),
    source,
  };
  if let Some(folder) = out.parent() {
    std::fs::create_dir_all(folder).map_err(write)?;
  }
  std::fs::write(out, text).map_err(write)?;
  Ok(Summary(format!(
    "{room_count} rooms (ids {ids:?}), expArr [{names}] x {levels} levels, \
     {growth_types} growth types"
  )))
}

#[cfg(test)]
mod tests {
  use super::*;
  use crate::bootstrap::tests::{python_available, run_python, server_dir};

  /// Write `content` to `root/name`, with its folders.
  fn put(root: &Path, name: &str, content: &str) {
    let file = root.join(name);
    std::fs::create_dir_all(file.parent().unwrap()).unwrap();
    std::fs::write(file, content).unwrap();
  }

  /// Both implementations on the inputs must write the same file (apart from
  /// the line ends) and print the same line. `None` without Python.
  fn assert_same_as_python(
    captures: &[PathBuf],
    card_util: &Path,
    scratch: &Path,
  ) -> Option<Summary> {
    if !python_available() {
      eprintln!("skipped: no Python environment");
      return None;
    }
    let script = "import sys\nfrom pathlib import Path\n\
                  from offline_server.prepare import training\n\
                  training.main([Path(a) for a in sys.argv[3:]], \
                  Path(sys.argv[2]), Path(sys.argv[1]))";
    let (rust_out, python_out) = (
      scratch.join("rust.json"),
      scratch.join("python.json"),
    );
    let args: Vec<&Path> = [python_out.as_path(), card_util]
      .into_iter()
      .chain(captures.iter().map(PathBuf::as_path))
      .collect();
    let printed = run_python(script, &args);
    let summary = build(captures, card_util, &rust_out).unwrap();
    assert_eq!(format!("{summary}\n"), printed);
    let python_text = std::fs::read_to_string(&python_out)
      .unwrap()
      .replace("\r\n", "\n");
    assert_eq!(
      std::fs::read_to_string(&rust_out).unwrap(),
      python_text
    );
    Some(summary)
  }

  /// The tables as `CardUtil.js` writes them: bare keys, numbers like `.5`
  /// and `2.5e1`, braces and names in text around them.
  const CARD_UTIL: &str = "define([],(function(){let e={before:{x:1},\
    expArr:{RARE_1:[0,6,24,1e3,2.5e1],RARE_2:[0,12,48,1.5e2,300]},\
    other:{a:1}},t={},n=t={NEAR_ATTACK:{NEAR:1.5,FAR:.5,HP2:.8,DEF:1},\
    BALANCE_BALANCE:{NEAR:1.1,FAR:1.1,HP:1.1,DEF:1.1}},r={HP:\"hp\"};})";

  /// Rooms in two files and two folders (the later answer of a room wins),
  /// rows that are not rooms, files that are no JSON, an upper-case name.
  #[test]
  fn the_file_equals_the_python_one_on_awkward_inputs() {
    let tmp = tempfile::tempdir().unwrap();
    let (one, two) = (
      tmp.path().join("one"),
      tmp.path().join("two"),
    );
    put(
      &one,
      "b/2.response.json",
      r#"{"userTrainingList": [
        {"trainingRoomId": 20, "trainingRoom": {"trainingRoomId": 20, "name": "ロ", "v": 1.5}},
        {"trainingRoomId": 3, "trainingRoom": {"trainingRoomId": 3, "old": true}},
        {"trainingRoomId": 4, "trainingRoom": {}},
        {"trainingRoomId": 5}, 7, "x"]}"#,
    );
    put(
      &one,
      "A/1.RESPONSE.JSON",
      r#"{"userTrainingList": [
        {"trainingRoomId": 3, "trainingRoom": {"trainingRoomId": 3, "old": false}}]}"#,
    );
    put(&two, "bad.response.json", "{not json");
    put(
      &two,
      "none.response.json",
      r#"{"userTrainingList": null}"#,
    );
    put(
      &two,
      "other.json",
      r#"{"userTrainingList": [{"trainingRoomId": 9, "trainingRoom": {"trainingRoomId": 9}}]}"#,
    );
    let card_util = tmp.path().join("CardUtil.js");
    std::fs::write(&card_util, CARD_UTIL).unwrap();
    if let Some(summary) =
      assert_same_as_python(&[one, two], &card_util, tmp.path())
    {
      assert_eq!(
        summary.to_string(),
        "  2 rooms (ids [3, 20]), expArr ['RARE_1', 'RARE_2'] x 5 levels, \
         2 growth types"
      );
    }
  }

  #[test]
  fn no_room_is_an_error() {
    let tmp = tempfile::tempdir().unwrap();
    let card_util = tmp.path().join("CardUtil.js");
    std::fs::write(&card_util, CARD_UTIL).unwrap();
    let error = build(
      &[tmp.path().to_path_buf()],
      &card_util,
      &tmp.path().join("o.json"),
    )
    .unwrap_err();
    assert!(matches!(error, Error::NoRoom(_)));
  }

  #[test]
  fn a_card_util_without_the_tables_is_an_error() {
    let tmp = tempfile::tempdir().unwrap();
    let card_util = tmp.path().join("CardUtil.js");
    std::fs::write(&card_util, "define([],{})").unwrap();
    let error = build(
      &[],
      &card_util,
      &tmp.path().join("o.json"),
    )
    .unwrap_err();
    assert!(matches!(error, Error::Source { .. }));
  }

  #[test]
  fn js_numbers_become_json_numbers() {
    assert_eq!(
      quote_keys("{a:1,b_2:{c:[1,2]}}"),
      r#"{"a":1,"b_2":{"c":[1,2]}}"#
    );
    assert_eq!(
      leading_zeros("[.5,:.25,x.5]"),
      "[0.5,:0.25,x.5]"
    );
    assert_eq!(
      whole_exponents("1e3,2.5e1,7.9e0,12,1.5").unwrap(),
      "1000,25,7,12,1.5"
    );
    assert_eq!(whole_exponents("1e999"), None);
  }

  /// The captures and `CardUtil.js` of this PC (read-only); the output goes
  /// to scratch.
  #[test]
  fn the_file_equals_the_python_one_on_the_real_data() {
    let Ok(config) =
      cgls_server_common::config::load(&server_dir().join("server.toml"))
    else {
      eprintln!("skipped: no server.toml");
      return;
    };
    let card_util = config
      .content
      .web
      .iter()
      .map(|root| root.join("js/util/CardUtil.js"))
      .find(|path| path.is_file());
    let Some(card_util) = card_util else {
      eprintln!("skipped: no CardUtil.js");
      return;
    };
    let tmp = tempfile::tempdir().unwrap();
    if let Some(summary) = assert_same_as_python(
      &config.prepare.captures,
      &card_util,
      tmp.path(),
    ) {
      assert!(summary.to_string().contains("rooms"));
    }
  }
}
