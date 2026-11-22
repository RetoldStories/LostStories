//! The server's settings file (`server.toml`), as the Python server reads it
//! (config.py): unknown keys are refused, relative paths are taken from the
//! file's folder.

use std::path::{Path, PathBuf};

use serde::{Deserialize, Serialize};

#[derive(Debug, thiserror::Error)]
pub enum Error {
  #[error("{}: {source}", .path.display())]
  Read {
    path: PathBuf,
    source: std::io::Error,
  },
  #[error("{}: {source}", .path.display())]
  Parse {
    path: PathBuf,
    source: toml::de::Error,
  },
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Config {
  #[serde(default)]
  pub server: Server,
  #[serde(default)]
  pub database: Database,
  pub content: Content,
  #[serde(default)]
  pub prepare: Prepare,
  #[serde(default)]
  pub logging: Logging,
  /// Goes away with the Python server's seeding.
  #[serde(default)]
  pub login: Login,
}

/// `[server]`: where the server listens. `cert` and `key` come together or
/// not at all; with them the server speaks HTTPS.
#[derive(Debug, Deserialize, Serialize)]
#[serde(try_from = "RawServer")]
pub struct Server {
  pub host: String,
  pub port: u16,
  pub tls: Option<Tls>,
}

#[derive(Debug, Serialize)]
pub struct Tls {
  pub cert: PathBuf,
  pub key: PathBuf,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct RawServer {
  host: Option<String>,
  port: Option<u16>,
  cert: Option<PathBuf>,
  key: Option<PathBuf>,
}

impl TryFrom<RawServer> for Server {
  type Error = String;

  fn try_from(raw: RawServer) -> Result<Self, String> {
    let tls = match (raw.cert, raw.key) {
      (Some(cert), Some(key)) => Some(Tls {
        cert,
        key,
      }),
      (None, None) => None,
      _ => return Err("server.cert and server.key go together".into()),
    };
    Ok(Server {
      host: raw.host.unwrap_or_else(|| "127.0.0.1".into()),
      port: raw.port.unwrap_or(8080),
      tls,
    })
  }
}

impl Default for Server {
  fn default() -> Self {
    Server {
      host: "127.0.0.1".into(),
      port: 8080,
      tls: None,
    }
  }
}

/// `[database]`: the folder with the accounts and our changes to the rules.
#[derive(Debug, Deserialize, Serialize)]
#[serde(default, deny_unknown_fields)]
pub struct Database {
  pub kind: DatabaseKind,
  pub path: PathBuf,
}

/// One folder (the Python server's `database.py`).
#[derive(Debug, Default, Deserialize, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum DatabaseKind {
  #[default]
  Files,
}

impl Default for Database {
  fn default() -> Self {
    Database {
      kind: DatabaseKind::default(),
      path: "data".into(),
    }
  }
}

/// `[content]`: what the server reads. `prepare` writes the definition files.
#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Content {
  /// Web app folders, searched in order; the first is the web app.
  pub web: Vec<PathBuf>,
  pub master: PathBuf,
  pub addressables: Option<PathBuf>,
  pub filelist: Option<PathBuf>,
  pub raw_data: Option<PathBuf>,
  pub training: Option<PathBuf>,
  pub gacha: Option<PathBuf>,
  pub quests: Option<PathBuf>,
  pub battles: Option<PathBuf>,
  #[serde(default = "default_rules")]
  pub rules: PathBuf,
}

fn default_rules() -> PathBuf {
  "rules".into()
}

/// `[prepare]`: what `prepare` reads.
#[derive(Debug, Default, Deserialize, Serialize)]
#[serde(default, deny_unknown_fields)]
pub struct Prepare {
  /// Copies of the web view's Cache folder, one folder each with `Cache` in it.
  pub cache_copies: Option<PathBuf>,
  /// Folders of split captures; each subfolder is one capture.
  pub captures: Vec<PathBuf>,
  pub contributions: Option<PathBuf>,
  pub web_files: Option<PathBuf>,
}

/// `[logging]`. An empty `file` or `game_file` means none.
#[derive(Debug, Deserialize, Serialize)]
#[serde(default, deny_unknown_fields)]
pub struct Logging {
  pub file: Option<PathBuf>,
  pub console_level: String,
  pub file_level: String,
  pub rotation: String,
  pub retention: Retention,
  pub json_lines: bool,
  pub game_file: Option<PathBuf>,
}

/// A number of rotated files, or an age such as `1 week`.
#[derive(Debug, Deserialize, Serialize)]
#[serde(untagged)]
pub enum Retention {
  Count(u32),
  Age(String),
}

impl Default for Logging {
  fn default() -> Self {
    Logging {
      file: Some("data/server.log".into()),
      console_level: "INFO".into(),
      file_level: "DEBUG".into(),
      rotation: "10 MB".into(),
      retention: Retention::Count(10),
      json_lines: false,
      game_file: Some("data/game.log".into()),
    }
  }
}

#[derive(Debug, Default, Deserialize, Serialize)]
#[serde(default, deny_unknown_fields)]
pub struct Login {
  pub fixed_user: bool,
}

/// Read `path`. Relative paths inside are taken from its folder.
pub fn load(path: &Path) -> Result<Config, Error> {
  let text = std::fs::read_to_string(path).map_err(|source| Error::Read {
    path: path.to_path_buf(),
    source,
  })?;
  let mut config: Config =
    toml::from_str(&text).map_err(|source| Error::Parse {
      path: path.to_path_buf(),
      source,
    })?;
  let base = std::path::absolute(path)
    .map_err(|source| Error::Read {
      path: path.to_path_buf(),
      source,
    })?
    .parent()
    .map(Path::to_path_buf)
    .unwrap_or_default();
  config.resolve(&base);
  Ok(config)
}

impl Config {
  fn resolve(&mut self, base: &Path) {
    let logging = &mut self.logging;
    for file in [&mut logging.file, &mut logging.game_file] {
      if file.as_deref().is_some_and(|p| p.as_os_str().is_empty()) {
        *file = None;
      }
    }
    let content = &mut self.content;
    let optional = [
      &mut content.addressables,
      &mut content.filelist,
      &mut content.raw_data,
      &mut content.training,
      &mut content.gacha,
      &mut content.quests,
      &mut content.battles,
      &mut self.prepare.cache_copies,
      &mut self.prepare.contributions,
      &mut self.prepare.web_files,
      &mut logging.file,
      &mut logging.game_file,
    ];
    let required = [
      &mut content.master,
      &mut content.rules,
      &mut self.database.path,
    ];
    let lists = [&mut content.web, &mut self.prepare.captures];
    let tls = self
      .server
      .tls
      .iter_mut()
      .flat_map(|tls| [&mut tls.cert, &mut tls.key]);
    let paths = optional
      .into_iter()
      .flatten()
      .chain(required)
      .chain(lists.into_iter().flatten())
      .chain(tls);
    for path in paths {
      if path.is_relative() {
        *path = base.join(&*path);
      }
    }
  }
}

#[cfg(test)]
mod tests {
  use super::*;

  fn parse(text: &str) -> Result<Config, toml::de::Error> {
    toml::from_str(text)
  }

  #[test]
  fn relative_paths_follow_the_files_folder_and_defaults_apply() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path().to_path_buf();
    let file = dir.join("server.toml");
    std::fs::write(
      &file,
      "[content]\nweb = [\"w1\", \"w2\"]\nmaster = \"m\"\n\
       [logging]\nfile = \"\"\n[server]\ncert = \"c\"\nkey = \"k\"\n",
    )
    .unwrap();
    let config = load(&file).unwrap();
    assert_eq!(
      config.content.web,
      [dir.join("w1"), dir.join("w2")]
    );
    assert_eq!(config.content.rules, dir.join("rules"));
    assert_eq!(config.database.path, dir.join("data"));
    assert_eq!(config.logging.file, None);
    assert_eq!(
      config.logging.game_file,
      Some(dir.join("data/game.log"))
    );
    assert_eq!(config.server.port, 8080);
    assert_eq!(
      config.server.tls.unwrap().key,
      dir.join("k")
    );
  }

  #[test]
  fn what_the_python_server_refuses_is_refused() {
    let content = "[content]\nweb = []\nmaster = \"m\"\n";
    assert!(
      parse(&format!(
        "{content}[server]\ncert = \"c\"\n"
      ))
      .is_err()
    );
    assert!(
      parse(&format!(
        "{content}[server]\nhots = \"x\"\n"
      ))
      .is_err()
    );
    assert!(parse(&format!("{content}[nonsense]\n")).is_err());
    assert!(
      parse(&format!(
        "{content}[database]\nkind = \"sql\"\n"
      ))
      .is_err()
    );
  }
}
