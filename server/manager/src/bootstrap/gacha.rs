//! Step `gacha`: pools and rates from the captured rates popups.
//!
//! Reads the answers of `POST gacha/probability` that sit next to their
//! requests in the split capture folders (`NN_gacha_probability.request.json`
//! and `.response.json`) and writes one JSON file (`[content] gacha`):
//! - `banners`: per `gachaScheduleId` the `pool` (card ids by rarity 1 to 4,
//!   from `gachaDrawList`), the `lotteries` (`displayName` and `lotteryMap`,
//!   per mille) and the `pickupRate` (percent per pick-up pilot: the 4-star
//!   rate above the others', or null);
//! - `standard`: the schedule whose pool is the standard one (1001 if
//!   captured);
//! - `bonusKmf`: per `cardId` the bonus KMF's fields as the answers give
//!   them, for the pilots that bring one.
//!
//! Only card ids, rarities and rates are kept: the answers hold no account
//! data, but the capture folders do, so they stay private. The last capture
//! of a banner wins.
//!
//! This is the port of `offline_server/prepare/gacha.py`, which stays the
//! reference: the tests below run both and compare the file and the printed
//! lines. The file has `"\n"` line ends here; Python writes `"\r\n"` on
//! Windows, and the server reads both.

use std::collections::BTreeMap;
use std::fmt;
use std::path::{Path, PathBuf};

use serde_json::{Map, Number, Value};

use super::python::py_str;
use super::{json, walk};

/// The schedule of the standard pool.
const STANDARD: i64 = 1001;

/// The fields of a bonus KMF that are kept.
const KMF_FIELDS: [&str; 6] = [
  "knightmareFrameId",
  "knightmareFrameJpName",
  "knightmareFrameEnName",
  "firstKnightmareFrameCustomizeId",
  "firstKnightmareFrameCustomizeFieldId",
  "firstKnightmareFrameCustomizeFieldTypeNo",
];

#[derive(Debug, thiserror::Error)]
pub enum Error {
  #[error("{}: {source}", .path.display())]
  Io {
    path: PathBuf,
    source: std::io::Error,
  },

  #[error("no gacha/probability answers found in {}", join(.0))]
  NoGacha(Vec<PathBuf>),

  #[error("{}: {reason}", .path.display())]
  Answer { path: PathBuf, reason: &'static str },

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

/// One banner as it is written, and what is printed about it.
struct Banner {
  body: Value,
  line: String,
}

/// The lines `offline-server prepare` prints.
#[derive(Debug, PartialEq)]
pub struct Summary {
  lines: Vec<String>,
}

impl fmt::Display for Summary {
  fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
    write!(f, "{}", self.lines.join("\n"))
  }
}

/// The files under the `captures` folders whose name ends with `suffix`
/// (without regard to case), folder by folder in Python's order.
fn captured<'a>(
  captures: &'a [PathBuf],
  suffix: &'static str,
) -> impl Iterator<Item = PathBuf> + 'a {
  captures.iter().flat_map(move |root| {
    walk::sorted(root)
      .into_iter()
      .filter_map(Result::ok)
      .filter(move |entry| {
        entry.file_type().is_file()
          && entry
            .file_name()
            .to_string_lossy()
            .to_lowercase()
            .ends_with(suffix)
      })
      .map(walkdir::DirEntry::into_path)
  })
}

/// A file read as JSON; none if it cannot be read or is not JSON.
fn read_json(path: &Path) -> Option<Value> {
  serde_json::from_slice(&std::fs::read(path).ok()?).ok()
}

/// The array in a field, or none when it is missing, null or not an array
/// (Python: `answer.get(name) or []`).
fn array<'a>(object: &'a Map<String, Value>, name: &str) -> &'a [Value] {
  match object.get(name) {
    Some(Value::Array(items)) => items,
    _ => &[],
  }
}

/// The text a Python `float()` reads: a number or a numeric string.
fn float(value: &Value) -> Option<f64> {
  match value {
    Value::Number(number) => number.as_f64(),
    Value::String(text) => text.trim().parse().ok(),
    _ => None,
  }
}

/// The rate of the 4-star pick-ups, if some 4 stars have a higher rate than
/// the rest.
fn pickup_rate(
  answer: &Map<String, Value>,
  path: &Path,
) -> Result<Option<f64>, Error> {
  let bad = |reason| Error::Answer {
    path: path.to_path_buf(),
    reason,
  };
  let entries = match array(answer, "gachaProbabilityList").first() {
    Some(Value::Object(first)) => array(first, "cardProbabilityList"),
    _ => &[],
  };
  let mut rates = entries
    .iter()
    .map(|entry| {
      let rarity = entry
        .pointer("/gachaResult/rarity")
        .ok_or_else(|| bad("a probability entry without gachaResult.rarity"))?;
      if rarity.as_f64() != Some(4.0) {
        return Ok(None);
      }
      entry
        .get("probability")
        .and_then(float)
        .map(Some)
        .ok_or_else(|| bad("a 4-star entry without a numeric probability"))
    })
    .collect::<Result<Vec<_>, Error>>()?
    .into_iter()
    .flatten()
    .collect::<Vec<f64>>();
  rates.sort_by(f64::total_cmp);
  rates.dedup();
  Ok(match rates.as_slice() {
    [_, .., highest] => Some(*highest),
    _ => None,
  })
}

/// The bonus KMF fields of every card that brings one, from every captured
/// rates answer; the last one per card wins.
fn bonus_kmfs(captures: &[PathBuf]) -> Result<BTreeMap<i64, Value>, Error> {
  captured(
    captures,
    "_gacha_probability.response.json",
  )
  .filter_map(|path| match read_json(&path)? {
    Value::Object(answer) => Some((path, answer)),
    _ => None,
  })
  .try_fold(
    BTreeMap::new(),
    |mut found, (path, answer)| {
      for card in array(&answer, "gachaDrawList") {
        let Value::Object(card) = card else {
          continue;
        };
        if !card.get("knightmareFrameId").is_some_and(truthy) {
          continue;
        }
        let id =
          card.get("cardId").and_then(Value::as_i64).ok_or_else(|| {
            Error::Answer {
              path: path.clone(),
              reason: "a bonus KMF card without a cardId",
            }
          })?;
        found.insert(
          id,
          Value::Object(
            KMF_FIELDS
              .iter()
              .filter_map(|name| {
                card
                  .get(*name)
                  .map(|value| ((*name).to_owned(), value.clone()))
              })
              .collect(),
          ),
        );
      }
      Ok(found)
    },
  )
}

/// The truth value as in Python: empty, zero, false and null are false.
fn truthy(value: &Value) -> bool {
  match value {
    Value::Null => false,
    Value::Bool(flag) => *flag,
    Value::Number(number) => number.as_f64() != Some(0.0),
    Value::String(text) => !text.is_empty(),
    Value::Array(items) => !items.is_empty(),
    Value::Object(fields) => !fields.is_empty(),
  }
}

/// One captured banner: the pool, the lotteries and the pick-up rate.
fn banner(
  schedule: i64,
  answer: &Map<String, Value>,
  path: &Path,
) -> Result<Banner, Error> {
  let bad = |reason| Error::Answer {
    path: path.to_path_buf(),
    reason,
  };
  let mut pool: BTreeMap<i64, Vec<i64>> =
    (1..=4).map(|rarity| (rarity, Vec::new())).collect();
  for card in array(answer, "gachaDrawList") {
    let (Some(rarity), Some(id)) = (
      card.get("rarity").and_then(Value::as_i64),
      card.get("cardId").and_then(Value::as_i64),
    ) else {
      return Err(bad(
        "a card without a numeric rarity and cardId",
      ));
    };
    pool
      .get_mut(&rarity)
      .ok_or_else(|| bad("a card with a rarity other than 1 to 4"))?
      .push(id);
  }
  pool.values_mut().for_each(|ids| ids.sort_unstable());
  let lotteries = array(answer, "gachaProbabilityList")
    .iter()
    .map(|lottery| {
      let (Some(name), Some(map)) = (
        lottery.get("displayName"),
        lottery.get("lotteryMap"),
      ) else {
        return Err(bad(
          "a lottery without displayName and lotteryMap",
        ));
      };
      Ok((name.clone(), map.clone()))
    })
    .collect::<Result<Vec<_>, Error>>()?;
  let rate = pickup_rate(answer, path)?;

  let sizes = pool
    .iter()
    .map(|(rarity, ids)| format!("'{rarity}': {}", ids.len()))
    .collect::<Vec<_>>()
    .join(", ");
  let names = lotteries
    .iter()
    .map(|(name, _)| match name {
      Value::String(text) => py_str(text),
      other => other.to_string(),
    })
    .collect::<Vec<_>>()
    .join(", ");
  let line = format!(
    "  banner {schedule}: pool {{{sizes}}}, lotteries [{names}], pick-up rate {}",
    rate.map_or_else(
      || "None".to_owned(),
      |rate| format!("{rate:?}")
    )
  );
  let body = Value::Object(Map::from_iter([
    (
      "pool".to_owned(),
      Value::Object(
        pool
          .into_iter()
          .map(|(rarity, ids)| {
            (
              rarity.to_string(),
              Value::Array(ids.into_iter().map(Value::from).collect()),
            )
          })
          .collect(),
      ),
    ),
    (
      "pickupRate".to_owned(),
      rate
        .and_then(Number::from_f64)
        .map_or(Value::Null, Value::Number),
    ),
    (
      "lotteries".to_owned(),
      Value::Array(
        lotteries
          .into_iter()
          .map(|(name, map)| {
            Value::Object(Map::from_iter([
              ("displayName".to_owned(), name),
              ("lotteryMap".to_owned(), map),
            ]))
          })
          .collect(),
      ),
    ),
  ]));
  Ok(Banner {
    body,
    line,
  })
}

/// The banners of every captured request that has a readable answer; the
/// last capture of a schedule wins.
fn banners(captures: &[PathBuf]) -> Result<BTreeMap<i64, Banner>, Error> {
  captured(
    captures,
    "_gacha_probability.request.json",
  )
  .try_fold(BTreeMap::new(), |mut found, request| {
    let response = request.with_file_name(
      request
        .file_name()
        .map(|name| name.to_string_lossy().replace(".request.", ".response."))
        .unwrap_or_default(),
    );
    let (Some(schedule), Some(Value::Object(answer))) = (
      read_json(&request)
        .and_then(|body| body.get("gachaScheduleId")?.as_i64()),
      read_json(&response),
    ) else {
      return Ok(found);
    };
    found.insert(
      schedule,
      banner(schedule, &answer, &response)?,
    );
    Ok(found)
  })
}

/// Collect the rates popups under the `captures` folders and write the pools
/// to `out`.
///
/// # Errors
///
/// When no answer is found, an answer lacks fields the server needs, or
/// `out` cannot be written.
pub fn build(captures: &[PathBuf], out: &Path) -> Result<Summary, Error> {
  let found = banners(captures)?;
  let Some(lowest) = found.keys().next().copied() else {
    return Err(Error::NoGacha(captures.to_vec()));
  };
  let standard = if found.contains_key(&STANDARD) {
    STANDARD
  } else {
    lowest
  };
  let kmfs = bonus_kmfs(captures)?;
  let text = json::to_string_indented(&Map::from_iter([
    (
      "banners".to_owned(),
      Value::Object(
        found
          .iter()
          .map(|(schedule, banner)| {
            (
              schedule.to_string(),
              banner.body.clone(),
            )
          })
          .collect(),
      ),
    ),
    (
      "standard".to_owned(),
      Value::from(standard),
    ),
    (
      "bonusKmf".to_owned(),
      Value::Object(
        kmfs
          .iter()
          .map(|(card, fields)| (card.to_string(), fields.clone()))
          .collect(),
      ),
    ),
  ]))?;
  let write = |source| Error::Io {
    path: out.to_path_buf(),
    source,
  };
  if let Some(folder) = out.parent() {
    std::fs::create_dir_all(folder).map_err(write)?;
  }
  std::fs::write(out, text).map_err(write)?;
  let mut lines: Vec<String> =
    found.values().map(|banner| banner.line.clone()).collect();
  lines.push(format!(
    "  {} banners, standard pool from {standard}, {} pilots with a bonus KMF",
    found.len(),
    kmfs.len()
  ));
  Ok(Summary {
    lines,
  })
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

  /// A request and its answer of the rates popup of `schedule`.
  fn popup(root: &Path, name: &str, schedule: i64, answer: &str) {
    put(
      root,
      &format!("{name}_gacha_probability.request.json"),
      &format!(r#"{{"gachaScheduleId": {schedule}}}"#),
    );
    put(
      root,
      &format!("{name}_gacha_probability.response.json"),
      answer,
    );
  }

  /// Both implementations on `captures` must write the same file (apart from
  /// the line ends) and print the same lines. `None` without Python.
  fn assert_same_as_python(
    captures: &[PathBuf],
    scratch: &Path,
  ) -> Option<Summary> {
    if !python_available() {
      eprintln!("skipped: no Python environment");
      return None;
    }
    let script = "import sys\nfrom pathlib import Path\n\
                  from offline_server.prepare import gacha\n\
                  gacha.main([Path(a) for a in sys.argv[2:]], Path(sys.argv[1]))";
    let (rust_out, python_out) = (
      scratch.join("rust.json"),
      scratch.join("python.json"),
    );
    let args: Vec<&Path> = std::iter::once(python_out.as_path())
      .chain(captures.iter().map(PathBuf::as_path))
      .collect();
    let printed = run_python(script, &args);
    let summary = build(captures, &rust_out).unwrap();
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

  /// A later capture of a banner replaces the earlier one, 4-star rates that
  /// differ or not, a quote in a name, text that is no JSON, a request
  /// without an answer, an answer without a request (for the bonus KMFs),
  /// folders in mixed case.
  #[test]
  fn the_file_equals_the_python_one_on_awkward_captures() {
    let tmp = tempfile::tempdir().unwrap();
    let (one, two) = (
      tmp.path().join("one"),
      tmp.path().join("two"),
    );
    popup(
      &one,
      "b/10",
      1001,
      r#"{"gachaDrawList": [
        {"cardId": 9, "rarity": 3}, {"cardId": 2, "rarity": 3},
        {"cardId": 5, "rarity": 1}, {"cardId": 7, "rarity": 4}],
       "gachaProbabilityList": [{"displayName": "通常",
         "lotteryMap": {"1": 40, "3": 60},
         "cardProbabilityList": [
           {"gachaResult": {"rarity": 4}, "probability": 1.5},
           {"gachaResult": {"rarity": 4}, "probability": "0.75"},
           {"gachaResult": {"rarity": 3}, "probability": 9}]}]}"#,
    );
    popup(
      &one,
      "A/20",
      1001,
      r#"{"gachaDrawList": [{"cardId": 1, "rarity": 2}],
          "gachaProbabilityList": [{"displayName": "it's \"x\"",
            "lotteryMap": {"2": 100},
            "cardProbabilityList": [
              {"gachaResult": {"rarity": 4}, "probability": 0.5},
              {"gachaResult": {"rarity": 4}, "probability": 0.5}]},
            {"displayName": "★3以上確定時", "lotteryMap": {"3": 100}}]}"#,
    );
    popup(
      &two,
      "30",
      42,
      r#"{"gachaDrawList": [
        {"cardId": 11, "rarity": 4, "knightmareFrameId": 2820,
         "knightmareFrameJpName": "ボールス", "ignored": 1,
         "firstKnightmareFrameCustomizeId": 5},
        {"cardId": 12, "rarity": 4, "knightmareFrameId": 0}]}"#,
    );
    put(
      &two,
      "31_gacha_probability.request.json",
      r#"{"gachaScheduleId": 77}"#,
    );
    put(
      &two,
      "32_gacha_probability.request.json",
      "{not json",
    );
    put(
      &two,
      "32_gacha_probability.response.json",
      "{}",
    );
    put(
      &two,
      "only/33_gacha_probability.response.json",
      r#"{"gachaDrawList": [{"cardId": 13, "rarity": 1,
          "knightmareFrameId": 99, "knightmareFrameEnName": "K"}]}"#,
    );
    if let Some(summary) = assert_same_as_python(&[one, two], tmp.path()) {
      assert_eq!(summary.lines.len(), 3);
    }
  }

  /// With no 1001 banner the lowest schedule is the standard one.
  #[test]
  fn the_lowest_schedule_is_standard_without_1001() {
    let tmp = tempfile::tempdir().unwrap();
    let root = tmp.path().join("c");
    popup(
      &root,
      "1",
      30,
      r#"{"gachaDrawList": []}"#,
    );
    popup(
      &root,
      "2",
      5,
      r#"{"gachaProbabilityList": []}"#,
    );
    let summary = assert_same_as_python(&[root], tmp.path());
    if let Some(summary) = summary {
      assert!(summary.to_string().contains("standard pool from 5,"));
    }
  }

  /// Nothing captured is an error, as in Python (`SystemExit`).
  #[test]
  fn no_answer_is_an_error() {
    let tmp = tempfile::tempdir().unwrap();
    let error = build(
      &[tmp.path().to_path_buf()],
      &tmp.path().join("o.json"),
    )
    .unwrap_err();
    assert!(matches!(error, Error::NoGacha(_)));
  }

  /// The captures of this PC (read-only); the output goes to scratch.
  #[test]
  fn the_file_equals_the_python_one_on_the_real_captures() {
    let config =
      cgls_server_common::config::load(&server_dir().join("server.toml"));
    let Some(captures) = config.ok().map(|c| c.prepare.captures) else {
      eprintln!("skipped: no [prepare] captures");
      return;
    };
    if !captures.iter().any(|folder| folder.is_dir()) {
      eprintln!("skipped: no captures folder");
      return;
    }
    let tmp = tempfile::tempdir().unwrap();
    if let Some(summary) = assert_same_as_python(&captures, tmp.path()) {
      assert!(summary.lines.len() > 1);
    }
  }
}
