use std::path::{Path, PathBuf};
use std::process::ExitCode;

use cgls_server_common::account::{self, new_account, write_account};
use cgls_server_common::config::Config;
use cgls_server_common::{AccountId, config};
use clap::Subcommand;
use comfy_table::Table;
use comfy_table::presets::ASCII_FULL_CONDENSED;

use crate::seed;

#[derive(Debug, thiserror::Error)]
pub enum Error {
  #[error("{} exists; pass --force to replace it", .0.display())]
  Exists(PathBuf),

  #[error("{} does not exist", .0.display())]
  Missing(PathBuf),

  #[error(
    "`manage` is not built yet (it will be the interactive account menu)"
  )]
  NotBuilt,

  #[error(transparent)]
  Config(#[from] config::Error),

  #[error("{}: {source}", .path.display())]
  Io {
    path: PathBuf,
    source: std::io::Error,
  },

  #[error(transparent)]
  Account(#[from] account::Error),

  #[error(transparent)]
  Seed(#[from] seed::Error),
}

#[derive(Debug, Subcommand)]
pub enum UserAction {
  /// Make a new account with a finished tutorial. An id can be passed so that
  /// users can faithfully recrate their account. If no id is given, a random id
  /// is generated.
  Create {
    /// The account's snsUserId; default: a new random UUID
    account: Option<AccountId>,
  },

  /// Delete an account from the database
  Delete {
    /// The account's snsUserId
    account: AccountId,
  },

  /// Make the test account again from scratch: the seeded one the server
  /// made on its first request (the fixed user by default). Replaces the
  /// account if it exists; stop the server first.
  Reset {
    /// The account's snsUserId; default: the fixed user
    account: Option<AccountId>,
  },

  /// List all accounts with their name and snsUserId
  List,

  /// Show one account (the fixed user by default)
  Show {
    /// The account's snsUserId; default: the fixed user
    account: Option<AccountId>,
  },

  /// Edit accounts interactively
  Manage,
}

/// Run one `user` subcommand on the database folder of the server config; an
/// error is printed and gives exit code 2.
pub fn run(server_config: &Path, action: UserAction) -> ExitCode {
  let result =
    config::load(server_config)
      .map_err(Error::from)
      .and_then(|config| {
        let data_dir = config.database.path.as_path();
        match action {
          UserAction::Create {
            account,
          } => {
            let id = account.unwrap_or(AccountId::random());
            create(data_dir, id)
          }
          UserAction::Delete {
            account,
          } => delete(data_dir, account),
          UserAction::Reset {
            account,
          } => reset(
            &config,
            account.unwrap_or(AccountId::fixed()),
          ),
          UserAction::List => list(data_dir),
          UserAction::Show {
            account,
          } => details(data_dir, account),
          UserAction::Manage => Err(Error::NotBuilt),
        }
      });

  match result {
    Ok(()) => ExitCode::SUCCESS,
    Err(error) => {
      eprintln!("error: user: {error}");
      ExitCode::from(2)
    }
  }
}

/// An `Error::Io` for `path`, to pass to `map_err`.
fn io_error(path: &Path) -> impl FnOnce(std::io::Error) -> Error {
  move |source| Error::Io {
    path: path.to_path_buf(),
    source,
  }
}

/// Creates a new account with the given id.
///
/// # Arguments
/// `data_dir`: The directory where the server data is located.
/// `id`: The id for the new account.
fn create(data_dir: &Path, id: AccountId) -> Result<(), Error> {
  let existing = {
    let id: &AccountId = &id;
    data_dir.join("accounts").join(format!("{id}.json"))
  };
  if existing.exists() {
    return Err(Error::Exists(existing));
  }

  let file =
    write_account(data_dir, &new_account(&id)).map_err(io_error(&existing))?;

  println!("Made account {id}: {}", file.display());

  Ok(())
}

/// Make the seeded test account `id`, replacing the account of that id. The
/// account is built first, so a broken rules file or master list leaves the
/// old one in place.
fn reset(config: &Config, id: AccountId) -> Result<(), Error> {
  let data_dir = config.database.path.as_path();
  let account = seed::fixed_account(
    &id,
    &seed::Inputs {
      master: &config.content.master,
      rules: &config.content.rules,
      database: data_dir,
      quests: config.content.quests.as_deref(),
    },
  )?;
  let file = write_account(data_dir, &account).map_err(io_error(data_dir))?;
  println!("Made account {id}: {}", file.display());
  Ok(())
}

/// Delete an account from the database
///
/// # Arguments
/// `data_dir`: The directory where the server data is located.
/// `id`: The id for the account to delete
fn delete(data_dir: &Path, id: AccountId) -> Result<(), Error> {
  let file = {
    let id: &AccountId = &id;
    data_dir.join("accounts").join(format!("{id}.json"))
  };
  if !file.exists() {
    println!(
      "Nothing to delete: {} does not exist.",
      file.display()
    );
    return Ok(());
  }

  std::fs::remove_file(&file).map_err(io_error(&file))?;

  println!("Deleted {}.", file.display());

  Ok(())
}

/// Print the accounts as a table of name and id.
fn list(data_dir: &Path) -> Result<(), Error> {
  let rows = read_account_files(data_dir)?;
  if rows.is_empty() {
    println!(
      "No accounts in {}.",
      data_dir.join("accounts").display()
    );
    return Ok(());
  }

  let mut table = Table::new();
  table
    .load_style(ASCII_FULL_CONDENSED)
    .set_header(["NAME", "ID"]);
  for (name, id) in rows {
    table.add_row([name, id.to_string()]);
  }
  println!("{table}");

  Ok(())
}

/// Read the accounts directory and returns a list of all accounts
///
/// # Arguments
/// `data_dir`: The directory where the server data is located.
fn read_account_files(
  data_dir: &Path,
) -> Result<Vec<(String, AccountId)>, Error> {
  let dir = data_dir.join("accounts");
  let dir = dir.as_path();
  let entries = match std::fs::read_dir(dir) {
    Ok(entries) => entries,
    Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(Vec::new()),
    Err(e) => return Err(io_error(dir)(e)),
  };

  let mut rows = Vec::new();
  for path in entries.flatten().map(|entry| entry.path()) {
    if path.extension().is_none_or(|ext| ext != "json") {
      continue;
    }

    let Some(id) = path
      .file_stem()
      .and_then(|stem| stem.to_str())
      .and_then(|stem| stem.parse::<AccountId>().ok())
    else {
      continue;
    };

    let name = match account::read(data_dir, &id) {
      Ok(account) => account
        .objects
        .game_user
        .map(|game_user| game_user.name)
        .filter(|name| !name.is_empty())
        .unwrap_or_else(|| "-".to_string()),
      Err(_) => "(unreadable)".to_string(),
    };

    rows.push((name, id));
  }

  rows.sort();

  Ok(rows)
}

/// Prints the details of a single account.
///
/// TODO: Find a better representation of the details.
///
/// # Arguments
/// - `dir`: The directory where the server data is stored.
/// - `account`: The account's id.
fn details(data_dir: &Path, account: Option<AccountId>) -> Result<(), Error> {
  let id = account.unwrap_or(AccountId::fixed());

  let file = {
    let id: &AccountId = &id;
    data_dir.join("accounts").join(format!("{id}.json"))
  };
  if !file.is_file() {
    return Err(Error::Missing(file));
  }

  let account = account::read(data_dir, &id)?;
  let objects = &account.objects;

  println!("snsUserId: {id}");
  println!("File:      {}", file.display());
  println!("Created:   {}", account.created_at);
  println!(
    "Name:      {}",
    objects
      .game_user
      .as_ref()
      .map_or("-", |game_user| game_user.name.as_str())
  );
  println!(
    "Tutorial:  {}",
    objects.user.tutorial_id.as_deref().unwrap_or("finished")
  );

  let mut names = vec!["user"];
  names.extend(objects.user_arena.as_ref().map(|_| "userArena"));
  names.extend(objects.game_user.as_ref().map(|_| "gameUser"));
  names.extend(objects.other.keys().map(String::as_str));
  println!("Objects:   {}", names.join(", "));

  let counts = account.rows.counts();
  println!(
    "Rows:      {}",
    if counts.is_empty() {
      "none"
    } else {
      "per table:"
    }
  );
  for (table, count) in counts {
    println!("  {table}: {count}");
  }

  Ok(())
}
