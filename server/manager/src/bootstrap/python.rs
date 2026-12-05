//! Text as Python prints it, for the lines the steps print (the tests compare
//! them with the lines of the Python originals).

use serde_json::Value;

/// Python's `repr` of a string: single quotes unless the text holds a single
/// quote and no double quote.
pub fn py_str(text: &str) -> String {
  let quote = if text.contains('\'') && !text.contains('"') {
    '"'
  } else {
    '\''
  };
  let body: String = text
    .chars()
    .flat_map(|c| match c {
      '\\' => "\\\\".chars().collect::<Vec<_>>(),
      '\n' => "\\n".chars().collect(),
      '\r' => "\\r".chars().collect(),
      '\t' => "\\t".chars().collect(),
      c if c == quote => vec!['\\', c],
      c if c.is_control() => {
        format!("\\x{:02x}", u32::from(c)).chars().collect()
      }
      c => vec![c],
    })
    .collect();
  format!("{quote}{body}{quote}")
}

/// Python's `repr` of a JSON value (`None`, `True`, `'text'`, `{'a': 1}`).
pub fn py_repr(value: &Value) -> String {
  match value {
    Value::Null => "None".to_owned(),
    Value::Bool(flag) => if *flag { "True" } else { "False" }.to_owned(),
    Value::Number(number) => number
      .as_i64()
      .map(|int| int.to_string())
      .or_else(|| number.as_u64().map(|int| int.to_string()))
      .or_else(|| number.as_f64().map(|float| format!("{float:?}")))
      .unwrap_or_default(),
    Value::String(text) => py_str(text),
    Value::Array(items) => format!(
      "[{}]",
      items.iter().map(py_repr).collect::<Vec<_>>().join(", ")
    ),
    Value::Object(fields) => format!(
      "{{{}}}",
      fields
        .iter()
        .map(|(key, value)| format!("{}: {}", py_str(key), py_repr(value)))
        .collect::<Vec<_>>()
        .join(", ")
    ),
  }
}

/// Python's `str` of a JSON value: a string as it is, anything else as its
/// `repr`.
pub fn py_text(value: &Value) -> String {
  match value {
    Value::String(text) => text.clone(),
    other => py_repr(other),
  }
}

#[cfg(test)]
mod tests {
  use serde_json::json;

  use super::*;

  #[test]
  fn values_print_as_python_prints_them() {
    let value = json!({"a": [1, 2.5, null, true], "b": "it's"});
    assert_eq!(
      py_repr(&value),
      "{'a': [1, 2.5, None, True], 'b': \"it's\"}"
    );
    assert_eq!(py_text(&json!("x")), "x");
    assert_eq!(py_text(&json!(false)), "False");
  }

  #[test]
  fn python_strings_use_single_quotes_unless_needed() {
    assert_eq!(py_str("a"), "'a'");
    assert_eq!(py_str("it's"), "\"it's\"");
    assert_eq!(py_str("it's \"x\""), "'it\\'s \"x\"'");
    assert_eq!(py_str("a\\b\n"), "'a\\\\b\\n'");
  }
}
