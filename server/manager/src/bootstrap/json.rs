//! JSON text as Python writes it with `json.dumps(..., ensure_ascii=False)`,
//! so the files of the steps equal the ones of their Python originals.

use std::io;

use serde::Serialize;
use serde_json::ser::{Formatter, PrettyFormatter, Serializer};

/// Compact like `serde_json`, but with the `", "` and `": "` separators of
/// Python.
struct PythonFormat;

impl Formatter for PythonFormat {
  fn begin_array_value<W>(&mut self, w: &mut W, first: bool) -> io::Result<()>
  where
    W: ?Sized + io::Write,
  {
    if first { Ok(()) } else { w.write_all(b", ") }
  }

  fn begin_object_key<W>(&mut self, w: &mut W, first: bool) -> io::Result<()>
  where
    W: ?Sized + io::Write,
  {
    if first { Ok(()) } else { w.write_all(b", ") }
  }

  fn begin_object_value<W>(&mut self, w: &mut W) -> io::Result<()>
  where
    W: ?Sized + io::Write,
  {
    w.write_all(b": ")
  }
}

/// The JSON text of `value` in the style of Python.
///
/// # Errors
///
/// When `value` cannot be serialized (a map with keys that are not strings).
pub fn to_string<T: Serialize>(value: &T) -> serde_json::Result<String> {
  let mut out = Vec::new();
  value.serialize(&mut Serializer::with_formatter(
    &mut out,
    PythonFormat,
  ))?;
  Ok(String::from_utf8(out).expect("serde_json writes UTF-8"))
}

/// The JSON text of `value` as `json.dumps(value, ensure_ascii=False,
/// indent=1)` writes it: one space per level, `","` at the end of a line,
/// `"[]"` and `"{}"` for empty containers. Line ends are LF (Python on
/// Windows writes CRLF through `write_text`; the readers accept both).
///
/// # Errors
///
/// When `value` cannot be serialized (a map with keys that are not strings).
pub fn to_string_indented<T: Serialize>(
  value: &T,
) -> serde_json::Result<String> {
  let mut out = Vec::new();
  value.serialize(&mut Serializer::with_formatter(
    &mut out,
    PrettyFormatter::with_indent(b" "),
  ))?;
  Ok(String::from_utf8(out).expect("serde_json writes UTF-8"))
}

/// The JSON text of `value` as `json.dump(value, ensure_ascii=False,
/// indent=0)` writes it: a new line per item without any indent. Line ends
/// are LF.
///
/// # Errors
///
/// When `value` cannot be serialized (a map with keys that are not strings).
pub fn to_string_unindented<T: Serialize>(
  value: &T,
) -> serde_json::Result<String> {
  let mut out = Vec::new();
  value.serialize(&mut Serializer::with_formatter(
    &mut out,
    PrettyFormatter::with_indent(b""),
  ))?;
  Ok(String::from_utf8(out).expect("serde_json writes UTF-8"))
}

#[cfg(test)]
mod tests {
  use serde_json::json;

  use super::*;

  #[test]
  fn separators_are_those_of_python_and_non_ascii_stays() {
    let value = json!({"a": [1, 2, {}], "b": {"c": "ロ\"\n"}, "d": []});
    assert_eq!(
      to_string(&value).unwrap(),
      "{\"a\": [1, 2, {}], \"b\": {\"c\": \"ロ\\\"\\n\"}, \"d\": []}"
    );
  }
}
