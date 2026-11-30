use std::path::{Path, PathBuf};
use std::process::{Command, ExitCode};

#[derive(Debug, thiserror::Error)]
enum Error {
  #[error("{}: {source}", .path.display())]
  Path {
    path: PathBuf,
    source: std::io::Error,
  },
  #[error("{} is not the server's folder (no prototype/src/offline_server); use --server-dir", .0.display())]
  NotServerDir(PathBuf),
  #[error("Python not found at {}; create the environment with hatch or use --python", .0.display())]
  NoPython(PathBuf),
  #[error("cannot handle Ctrl-C: {0}")]
  CtrlC(#[from] ctrlc::Error),
  #[error("cannot start {}: {source}", .python.display())]
  Start {
    python: PathBuf,
    source: std::io::Error,
  },
}

/// What the user gave `serve`; paths are as typed, relative to the current folder.
pub struct Options {
  pub server_dir: PathBuf,
  pub python: Option<PathBuf>,
  pub server_config: PathBuf,
  pub host: Option<String>,
  pub port: Option<u16>,
  pub http: bool,
  pub log: Option<PathBuf>,
}

/// The arguments of `python`: the core server's entry point and the options,
/// with every path made absolute because the server runs in its own folder.
fn python_args(
  opts: &Options,
  config: &Path,
  log: Option<&Path>,
) -> Vec<String> {
  let mut args: Vec<String> =
    ["-X", "utf8", "-m", "offline_server", "--config"]
      .map(String::from)
      .into();
  args.push(config.display().to_string());
  if let Some(host) = &opts.host {
    args.extend(["--host".into(), host.clone()]);
  }
  if let Some(port) = opts.port {
    args.extend(["--port".into(), port.to_string()]);
  }
  if opts.http {
    args.push("--http".into());
  }
  if let Some(log) = log {
    args.extend(["--log".into(), log.display().to_string()]);
  }
  args
}

/// The path made absolute against the current folder.
fn absolute(path: &Path) -> Result<PathBuf, Error> {
  std::path::absolute(path).map_err(|source| Error::Path {
    path: path.to_path_buf(),
    source,
  })
}

/// Start the server and return its exit code; an error is printed and gives 2.
pub fn run(opts: Options) -> ExitCode {
  match start(&opts) {
    Ok(code) => code,
    Err(error) => {
      eprintln!("error: serve: {error}");
      ExitCode::from(2)
    }
  }
}

/// Find Python and the config, then run the server in its folder until it ends.
fn start(opts: &Options) -> Result<ExitCode, Error> {
  let server_dir = absolute(&opts.server_dir)?;
  let source = server_dir.join("prototype").join("src");
  if !source.join("offline_server").is_dir() {
    return Err(Error::NotServerDir(server_dir));
  }
  let python = match &opts.python {
    Some(path) => absolute(path)?,
    None => {
      // The server's hatch environment, in .venv/ of the repository root.
      let env = server_dir.join("..").join(".venv").join("server");
      if cfg!(windows) {
        env.join("Scripts").join("python.exe")
      } else {
        env.join("bin").join("python")
      }
    }
  };
  if !python.is_file() {
    return Err(Error::NoPython(python));
  }
  let config = absolute(&opts.server_config)?;
  let log = opts.log.as_deref().map(absolute).transpose()?;
  let args = python_args(opts, &config, log.as_deref());
  // Ctrl-C goes to the server through the shared console; this program must
  // not end before it, so it ignores the signal and just waits.
  ctrlc::set_handler(|| {})?;
  let status = Command::new(&python)
    .args(&args)
    .current_dir(&server_dir)
    .env("PYTHONPATH", &source)
    .status()
    .map_err(|source| Error::Start {
      python: python.clone(),
      source,
    })?;
  Ok(match status.code() {
    Some(code) => ExitCode::from(u8::try_from(code).unwrap_or(1)),
    None => ExitCode::FAILURE,
  })
}

#[cfg(test)]
mod tests {
  use super::*;

  fn options() -> Options {
    Options {
      server_dir: "server".into(),
      python: None,
      server_config: "server/server.toml".into(),
      host: None,
      port: None,
      http: false,
      log: None,
    }
  }

  /// The flag names are the contract with `python -m offline_server`
  /// (`__main__.py`): they must match it.
  #[test]
  fn options_become_the_python_entry_points_flags() {
    let opts = Options {
      host: Some("127.0.0.1".into()),
      port: Some(18080),
      http: true,
      ..options()
    };
    let args = python_args(
      &opts,
      Path::new("c.toml"),
      Some(Path::new("s.log")),
    );
    assert_eq!(
      args,
      [
        "-X",
        "utf8",
        "-m",
        "offline_server",
        "--config",
        "c.toml",
        "--host",
        "127.0.0.1",
        "--port",
        "18080",
        "--http",
        "--log",
        "s.log"
      ]
    );
  }
}
