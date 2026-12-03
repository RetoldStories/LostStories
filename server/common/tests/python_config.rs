//! The server config must be read as the Python server reads it. Loads the
//! `server/server.example.toml` with both and compares every value,
//! apart from how a path is spelled. Skipped when the server's Python
//! environment is missing.

use std::path::PathBuf;
use std::process::Command;

use cgls_server_common::config;
use serde_json::Value;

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

/// A path as comparable text: one separator, no `.` or `..`, and no case on
/// Windows.
fn spelled(text: &str) -> String {
  let mut parts: Vec<&str> = Vec::new();
  for part in text.split(['/', '\\']) {
    match part {
      "." => {}
      ".." => {
        parts.pop();
      }
      part => parts.push(part),
    }
  }
  let joined = parts.join("/");
  if cfg!(windows) {
    joined.to_lowercase()
  } else {
    joined
  }
}

/// Every string that holds a path, spelled the same way.
fn normalise(value: &mut Value) {
  match value {
    Value::String(text) if text.contains(['/', '\\']) => *text = spelled(text),
    Value::Array(list) => list.iter_mut().for_each(normalise),
    Value::Object(map) => map.values_mut().for_each(normalise),
    _ => {}
  }
}

#[test]
fn the_example_server_toml_is_read_as_python_reads_it() {
  if !python().is_file() {
    eprintln!(
      "skipped: no Python environment at {}",
      python().display()
    );
    return;
  }
  let file =
    std::path::absolute(server_dir().join("server.example.toml")).unwrap();
  let output = Command::new(python())
    .current_dir(server_dir())
    .args(["-X", "utf8", "-c"])
    .arg(
      "import json, sys\n\
       from offline_server import config\n\
       print(json.dumps(config.load(sys.argv[1]).model_dump(mode='json')))",
    )
    .arg(&file)
    .output()
    .unwrap();
  assert!(
    output.status.success(),
    "{}",
    String::from_utf8_lossy(&output.stderr)
  );
  let mut python: Value = serde_json::from_slice(&output.stdout).unwrap();

  let mut rust = serde_json::to_value(config::load(&file).unwrap()).unwrap();
  // Rust keeps cert and key together as `tls`; Python has them apart.
  let server = rust["server"].as_object_mut().unwrap();
  let tls = server.remove("tls").unwrap_or(Value::Null);
  server.insert(
    "cert".into(),
    tls.get("cert").cloned().unwrap_or(Value::Null),
  );
  server.insert(
    "key".into(),
    tls.get("key").cloned().unwrap_or(Value::Null),
  );

  normalise(&mut python);
  normalise(&mut rust);
  assert_eq!(rust, python);
}
