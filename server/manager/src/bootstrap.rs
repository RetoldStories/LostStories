//! `bootstrap`: build the data the server reads, from local copies only.
//!
//! It replaces `offline-server prepare` step by step. A step that is not
//! ported yet is skipped and logged, so the ported ones can be used already.

mod battles;
mod filelist;
mod json;
mod walk;
mod web_files;
mod webcache;

use std::path::{Path, PathBuf};
use std::process::ExitCode;

use cgls_server_common::config::{self, Config};
use clap::ValueEnum;

#[derive(Debug, thiserror::Error)]
enum Error {
  #[error(transparent)]
  Config(#[from] config::Error),

  #[error("filelist: {0}")]
  Filelist(#[from] filelist::Error),

  #[error("battles: {0}")]
  Battles(#[from] battles::Error),

  #[error("web-files: {0}")]
  WebFiles(#[from] web_files::Error),

  #[error("web-files: {}: {source}", .path.display())]
  CacheCopies {
    path: PathBuf,
    source: std::io::Error,
  },
}

/// The steps of `bootstrap`, in the order they run.
#[derive(Clone, Copy, Debug, PartialEq, Eq, ValueEnum)]
pub enum Step {
  Webapp,
  WebFiles,
  Quests,
  Battles,
  Training,
  Gacha,
  Filelist,
}

impl Step {
  const ALL: [Step; 7] = [
    Step::Webapp,
    Step::WebFiles,
    Step::Quests,
    Step::Battles,
    Step::Training,
    Step::Gacha,
    Step::Filelist,
  ];

  /// The name on the command line, the same as in `offline-server prepare`.
  fn name(self) -> &'static str {
    match self {
      Step::Webapp => "webapp",
      Step::WebFiles => "web-files",
      Step::Quests => "quests",
      Step::Battles => "battles",
      Step::Training => "training",
      Step::Gacha => "gacha",
      Step::Filelist => "filelist",
    }
  }
}

/// Run the requested steps (all if none) in their fixed order. An error is
/// printed and gives exit code 2; the steps after it do not run.
pub fn run(server_config: &Path, requested: &[Step]) -> ExitCode {
  match build(server_config, requested) {
    Ok(()) => ExitCode::SUCCESS,
    Err(error) => {
      eprintln!("error: bootstrap: {error}");
      ExitCode::from(2)
    }
  }
}

/// Load the server config and run the steps.
fn build(server_config: &Path, requested: &[Step]) -> Result<(), Error> {
  let config = config::load(server_config)?;
  Step::ALL
    .into_iter()
    .filter(|step| requested.is_empty() || requested.contains(step))
    .try_for_each(|step| {
      println!("{}:", step.name());
      run_step(step, &config)
    })
}

/// Run one step, or say that it is not ported yet.
fn run_step(step: Step, config: &Config) -> Result<(), Error> {
  match step {
    Step::WebFiles => run_web_files(config),
    Step::Battles => run_battles(config),
    Step::Filelist => run_filelist(config),
    other => {
      println!(
        "  skipped: not ported to Rust yet: use `offline-server prepare {}`",
        other.name()
      );
      Ok(())
    }
  }
}

/// The `web-files` step with the paths of `[prepare]`.
fn run_web_files(config: &Config) -> Result<(), Error> {
  let (Some(root), Some(out)) = (
    &config.prepare.cache_copies,
    &config.prepare.web_files,
  ) else {
    println!(
      "  skipped: no [prepare] cache_copies or web_files in server.toml"
    );
    return Ok(());
  };
  let copies = webcache::copies(root).map_err(|source| Error::CacheCopies {
    path: root.clone(),
    source,
  })?;
  web_files::build(&copies, out)?
    .iter()
    .for_each(|summary| println!("  {summary}"));
  Ok(())
}

/// The `battles` step with `[prepare] captures` and `[content] battles`.
fn run_battles(config: &Config) -> Result<(), Error> {
  let Some(out) = &config.content.battles else {
    println!("  skipped: no [content] battles in server.toml");
    return Ok(());
  };
  println!(
    "  {}",
    battles::build(&config.prepare.captures, out)?
  );
  Ok(())
}

/// The `filelist` step with the paths of `[content]`.
fn run_filelist(config: &Config) -> Result<(), Error> {
  let content = &config.content;
  let Some(root) = &content.raw_data else {
    println!("  skipped: no [content] raw_data in server.toml");
    return Ok(());
  };
  let Some(out) = &content.filelist else {
    println!("  skipped: no [content] filelist in server.toml");
    return Ok(());
  };
  println!("  {}", filelist::build(root, out)?);
  Ok(())
}

/// What the tests of the steps share: running the Python original.
#[cfg(test)]
pub(crate) mod tests {
  use std::path::{Path, PathBuf};
  use std::process::Command;

  /// The `server/` folder of the repository.
  pub fn server_dir() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("..")
  }

  /// The Python of the server's environment, if it exists.
  fn python() -> Option<PathBuf> {
    let env = server_dir().join("..").join(".venv").join("server");
    let python = if cfg!(windows) {
      env.join("Scripts").join("python.exe")
    } else {
      env.join("bin").join("python")
    };
    python.is_file().then_some(python)
  }

  /// Whether the Python originals can be run.
  pub fn python_available() -> bool {
    python().is_some()
  }

  /// Run `script` with `args` as `sys.argv[1..]` in the server's Python
  /// environment and return what it printed.
  pub fn run_python(script: &str, args: &[&Path]) -> String {
    let output = Command::new(python().expect("a Python environment"))
      .current_dir(server_dir())
      .env(
        "PYTHONPATH",
        server_dir().join("prototype").join("src"),
      )
      .args(["-X", "utf8", "-c", script])
      .args(args)
      .output()
      .unwrap();
    assert!(
      output.status.success(),
      "{}",
      String::from_utf8_lossy(&output.stderr)
    );
    // Python writes the console's line endings.
    String::from_utf8(output.stdout)
      .unwrap()
      .replace("\r\n", "\n")
  }
}
