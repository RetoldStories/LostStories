use std::path::{Path, PathBuf};

use serde::Deserialize;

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

/// The file read when `--config` is not given; it may be missing.
pub const DEFAULT_FILE: &str = "cgls-manager.toml";

/// The manager's own settings (cgls-manager.toml). Flags override them.
#[derive(Debug, Default, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct Settings {
  /// The server's folder (offline-server/)
  pub server_dir: Option<PathBuf>,
  /// Python of the server's environment
  pub python: Option<PathBuf>,
  /// The server's settings file (server.toml)
  pub server_config: Option<PathBuf>,
}

impl Settings {
  /// Read `file`, or `cgls-manager.toml` in the current folder if there is
  /// one. Relative paths inside are taken from the file's folder.
  pub fn load(file: Option<&Path>) -> Result<Settings, Error> {
    let (path, required) = match file {
      Some(path) => (path, true),
      None => (Path::new(DEFAULT_FILE), false),
    };
    let text = match std::fs::read_to_string(path) {
      Ok(text) => text,
      Err(e) if e.kind() == std::io::ErrorKind::NotFound && !required => {
        return Ok(Settings::default());
      }
      Err(source) => {
        return Err(Error::Read {
          path: path.to_path_buf(),
          source,
        });
      }
    };
    let mut settings: Settings =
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
    let fields = [
      &mut settings.server_dir,
      &mut settings.python,
      &mut settings.server_config,
    ];
    for path in fields.into_iter().flatten() {
      *path = base.join(&*path);
    }
    Ok(settings)
  }

  /// The server's folder: the flag, else the settings file, else
  /// `offline-server/` in the current folder or next to it (when run from
  /// `server/manager/`).
  pub fn server_dir(&self, flag: Option<PathBuf>) -> PathBuf {
    flag.or_else(|| self.server_dir.clone()).unwrap_or_else(|| {
      let here = PathBuf::from("offline-server");
      if here.is_dir() {
        here
      } else {
        PathBuf::from("../offline-server")
      }
    })
  }

  /// The server's settings file: the flag, else the settings file, else
  /// `server.toml` in the server's folder.
  pub fn server_config(
    &self,
    flag: Option<PathBuf>,
    server_dir: &Path,
  ) -> PathBuf {
    flag
      .or_else(|| self.server_config.clone())
      .unwrap_or_else(|| server_dir.join("server.toml"))
  }
}

#[cfg(test)]
mod tests {
  use super::*;

  #[test]
  fn relative_paths_are_taken_from_the_files_folder() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path().to_path_buf();
    let file = dir.join("cgls-manager.toml");
    std::fs::write(
      &file,
      "server_dir = \"../x\"
server_config = \"s.toml\"
",
    )
    .unwrap();
    let settings = Settings::load(Some(&file)).unwrap();
    assert_eq!(
      settings.server_dir,
      Some(dir.join("../x"))
    );
    assert_eq!(
      settings.server_config,
      Some(dir.join("s.toml"))
    );
    assert_eq!(settings.python, None);
  }

  #[test]
  fn flags_beat_the_settings_file_which_beats_the_defaults() {
    let settings = Settings {
      server_dir: Some("from-file".into()),
      server_config: Some("file.toml".into()),
      ..Settings::default()
    };
    let server_dir = Path::new("srv");
    assert_eq!(
      settings.server_dir(Some("flag".into())),
      PathBuf::from("flag")
    );
    assert_eq!(
      settings.server_dir(None),
      PathBuf::from("from-file")
    );
    assert_eq!(
      settings.server_config(Some("flag.toml".into()), server_dir),
      PathBuf::from("flag.toml")
    );
    assert_eq!(
      settings.server_config(None, server_dir),
      PathBuf::from("file.toml")
    );
    assert_eq!(
      Settings::default().server_config(None, server_dir),
      server_dir.join("server.toml")
    );
  }

  #[test]
  fn a_misspelled_key_is_refused() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path().to_path_buf();
    let file = dir.join("cgls-manager.toml");
    std::fs::write(
      &file,
      "serverdir = \"x\"
",
    )
    .unwrap();
    assert!(Settings::load(Some(&file)).is_err());
  }
}
