//! CG: LS - Server Manager: the management command line of the offline
//! server. It replaces `offline-server serve | prepare | certs` step by step
//! (issue 058; `prepare` is called `bootstrap` here); a command that is not
//! ported yet only says so.

use std::path::PathBuf;
use std::process::ExitCode;

use clap::{Parser, Subcommand, ValueEnum};

mod certs;
mod serve;
mod settings;
mod user;

use settings::Settings;

/// The steps of `bootstrap`, in the order they run.
#[derive(Clone, Copy, Debug, ValueEnum)]
enum Step {
  Webapp,
  WebFiles,
  Quests,
  Battles,
  Training,
  Gacha,
  Filelist,
}

#[derive(Debug, Parser)]
#[command(
  name = "cgls-manager",
  about = "CG: LS - Server Manager: run the offline server and build what it needs",
  version
)]
struct Cli {
  /// The manager's own settings file; default: cgls-manager.toml here, if there is one
  #[arg(long, global = true)]
  config: Option<PathBuf>,

  /// The server's folder (server/); default: server here or the parent folder
  #[arg(long, global = true)]
  server_dir: Option<PathBuf>,

  /// The server's TOML settings file, see server.toml; default: server.toml in the server's folder
  #[arg(long, global = true)]
  server_config: Option<PathBuf>,

  #[command(subcommand)]
  command: Command,
}

#[derive(Debug, Subcommand)]
enum Command {
  /// Start the server with the settings from the server config
  Serve {
    /// Python of the server's environment; default: .venv/server in the repository root
    #[arg(long)]
    python: Option<PathBuf>,

    /// Listen address, overrides [server] host
    #[arg(long)]
    host: Option<String>,
    /// Port, overrides [server] port
    #[arg(long)]
    port: Option<u16>,

    /// Plain HTTP even if the config names cert and key
    #[arg(long)]
    http: bool,

    /// Log file, overrides [logging] file
    #[arg(long)]
    log: Option<PathBuf>,
  },

  /// Manage the accounts in the server's database
  User {
    #[command(subcommand)]
    action: user::UserAction,
  },

  /// Build the data the server reads, from local copies only
  Bootstrap {
    /// Only these steps (still in their order); without any, all of them
    steps: Vec<Step>,
  },

  /// Make a local CA (reused if present) and the server's TLS certificate
  Certs {
    /// Host names and IP addresses the certificate is valid for; the first
    /// is also its common name
    hosts: Vec<certs::Host>,
  },
}

impl Command {
  /// The subcommand's name, for the "not ported" message.
  fn name(&self) -> &'static str {
    match self {
      Command::Serve {
        ..
      } => "serve",
      Command::User {
        ..
      } => "user",
      Command::Bootstrap {
        ..
      } => "bootstrap",
      Command::Certs {
        ..
      } => "certs",
    }
  }

  /// The Python command this one replaces, for the "not ported" message.
  fn python_original(&self) -> &'static str {
    match self {
      Command::Bootstrap {
        ..
      } => "prepare",
      other => other.name(),
    }
  }
}

/// Load the settings, run the chosen command and return its exit code.
fn main() -> ExitCode {
  let cli = Cli::parse();
  let settings = match Settings::load(cli.config.as_deref()) {
    Ok(settings) => settings,
    Err(error) => {
      eprintln!("error: settings: {error}");
      return ExitCode::from(2);
    }
  };
  let server_dir = settings.server_dir(cli.server_dir);
  let server_config = settings.server_config(cli.server_config, &server_dir);
  match cli.command {
    Command::Serve {
      python,
      host,
      port,
      http,
      log,
    } => serve::run(serve::Options {
      server_dir,
      python: python.or(settings.python),
      server_config,
      host,
      port,
      http,
      log,
    }),
    Command::User {
      action,
    } => user::run(&server_config, action),
    Command::Certs {
      hosts,
    } => certs::run(&server_config, hosts),
    other => {
      let name = other.name();
      let original = other.python_original();
      eprintln!(
        "error: {name}: not ported to Rust yet: use `offline-server {original}`"
      );
      ExitCode::from(2)
    }
  }
}

#[cfg(test)]
mod tests {
  use clap::CommandFactory;

  use super::*;

  #[test]
  fn definition_is_consistent() {
    Cli::command().debug_assert();
  }
}
