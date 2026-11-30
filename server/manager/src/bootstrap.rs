//! `bootstrap`: build the data the server reads, from local copies only.
//!
//! It replaces `offline-server prepare` step by step. A step that is not
//! ported yet is skipped and logged, so the ported ones can be used already.

mod filelist;

use std::path::Path;
use std::process::ExitCode;

use cgls_server_common::config::{self, Config};
use clap::ValueEnum;

#[derive(Debug, thiserror::Error)]
enum Error {
  #[error(transparent)]
  Config(#[from] config::Error),

  #[error("filelist: {0}")]
  Filelist(#[from] filelist::Error),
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
