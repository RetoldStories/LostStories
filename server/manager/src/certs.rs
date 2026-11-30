use std::fmt;
use std::net::IpAddr;
use std::path::{Path, PathBuf};
use std::process::{Command, ExitCode};
use std::str::FromStr;

use cgls_server_common::config;

const CA_DAYS: &str = "3650";

/// Chromium rejects server certificates valid for longer than 398 days.
const SERVER_DAYS: &str = "397";

/// Used instead of openssl's default config: the one in Git for Windows has a
/// broken v3_ca section. Every extension is passed on the command line.
const OPENSSL_CONFIG: &str =
  "[req]\ndistinguished_name = dn\nprompt = no\n[dn]\n";

#[derive(Debug, thiserror::Error)]
enum Error {
  #[error(transparent)]
  Config(#[from] config::Error),

  #[error("{}: set [server] cert and key first", .0.display())]
  NoTls(PathBuf),

  #[error("openssl not found on PATH")]
  NoOpenssl,

  #[error("{}: {source}", .path.display())]
  Io {
    path: PathBuf,
    source: std::io::Error,
  },

  #[error("openssl {command} failed:\n{stderr}")]
  Openssl { command: String, stderr: String },
}

/// A name the certificate is valid for: an IP address or a host name.
#[derive(Clone, Debug, PartialEq)]
pub enum Host {
  Ip(IpAddr),
  Dns(String),
}

#[derive(Debug, thiserror::Error)]
#[error("{0:?} is not a host name or IP address")]
pub struct InvalidHost(String);

impl FromStr for Host {
  type Err = InvalidHost;

  fn from_str(text: &str) -> Result<Self, Self::Err> {
    // If the given text is a valid IP, we can simply return it
    if let Ok(address) = text.parse() {
      return Ok(Host::Ip(address));
    }

    // The name goes into `/CN=...` and a comma separated list.
    let valid = !text.is_empty()
      && text
        .chars()
        .all(|c| c.is_ascii_graphic() && c != ',' && c != '/');

    if valid {
      Ok(Host::Dns(text.to_string()))
    } else {
      Err(InvalidHost(text.to_string()))
    }
  }
}

impl fmt::Display for Host {
  fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
    match self {
      Host::Ip(address) => write!(f, "{address}"),
      Host::Dns(name) => f.write_str(name),
    }
  }
}

impl Host {
  /// Whether the [`Host`]` is  localhost, a loopback or an unspecified address.
  fn is_local(&self) -> bool {
    match self {
      Host::Ip(address) => address.is_loopback() || address.is_unspecified(),
      Host::Dns(name) => name == "localhost",
    }
  }

  /// The entry in `subjectAltName`.
  fn alt_name(&self) -> String {
    match self {
      Host::Ip(address) => format!("IP:{address}"),
      Host::Dns(name) => format!("DNS:{name}"),
    }
  }
}

/// Make the certificate for `hosts` and return the exit code; an error is
/// printed and gives 2.
pub fn run(server_config: &Path, hosts: Vec<Host>) -> ExitCode {
  match create_certificate(server_config, hosts) {
    Ok(()) => ExitCode::SUCCESS,
    Err(error) => {
      eprintln!("error: certs: {error}");
      ExitCode::from(2)
    }
  }
}

/// Run `openssl` in `dir`, with the config of [`OPENSSL_CONFIG`].
///
/// # Arguments
/// - `dir`: The path to the working directory, from which relative paths are
///   resolved.
/// - `args`: The arguments to pass to OpenSSL.
fn openssl(dir: &Path, args: &[&str]) -> Result<(), Error> {
  let ssl_result = Command::new("openssl")
    .args(args)
    .current_dir(dir)
    .env("OPENSSL_CONF", dir.join("openssl.cnf"))
    .output()
    .map_err(|source| match source.kind() {
      std::io::ErrorKind::NotFound => Error::NoOpenssl,
      _ => Error::Io {
        path: "openssl".into(),
        source,
      },
    })?;

  if ssl_result.status.success() {
    Ok(())
  } else {
    Err(Error::Openssl {
      command: args.first().copied().unwrap_or_default().to_string(),
      stderr: String::from_utf8_lossy(&ssl_result.stderr).into_owned(),
    })
  }
}

/// Writes the contents to a file at the given path
///
/// # Arguments
/// - `path`: The path of the file, including filename, to write to.
/// - `content`: The contents to write to the file.
fn write_file<C: AsRef<[u8]>>(path: &Path, content: C) -> Result<(), Error> {
  std::fs::write(path, content).map_err(|source| Error::Io {
    path: path.to_path_buf(),
    source,
  })
}

/// Create a server certificate for `hosts` (the first is its common name; by
/// default `app.lost-stories.net` and the server's own host) at `[server] cert`
/// and `key`, signed by the CA in the certificate's folder (made if missing).
///
/// # Arguments
/// - `server_config`: The configuration for the offline server.
/// - `hosts`: The hosts to create the certificate for. If this is empty,
///   defaults to "app.lost-stories.net".
fn create_certificate(
  server_config: &Path,
  mut hosts: Vec<Host>,
) -> Result<(), Error> {
  let config = config::load(server_config)?;

  // We require TLS!
  let Some(tls) = config.server.tls else {
    return Err(Error::NoTls(
      server_config.to_path_buf(),
    ));
  };

  // Make sure that if nothing is passed, we're always using the default game
  // host address.
  if hosts.is_empty() {
    hosts.push(Host::Dns("app.lost-stories.net".into()));
    if let Ok(own) = config.server.host.parse::<Host>()
      && !own.is_local()
    {
      hosts.push(own);
    }
  }

  // Write the OpenSSL config, we can pass to the OpenSSL invocation later on.
  let out = tls.cert.parent().unwrap_or(Path::new("."));
  for folder in [Some(out), tls.key.parent()].into_iter().flatten() {
    std::fs::create_dir_all(folder).map_err(|source| Error::Io {
      path: folder.to_path_buf(),
      source,
    })?;
  }
  write_file(&out.join("openssl.cnf"), OPENSSL_CONFIG)?;

  if out.join("cgls-ca.key").is_file() {
    println!("reusing CA: cgls-ca.crt");
  } else {
    openssl(
      out,
      &[
        "req",
        "-x509",
        "-newkey",
        "rsa:2048",
        "-nodes",
        "-sha256",
        "-days",
        CA_DAYS,
        "-keyout",
        "cgls-ca.key",
        "-out",
        "cgls-ca.crt",
        "-subj",
        "/CN=CGLS local test CA",
        "-addext",
        "basicConstraints=critical,CA:TRUE",
        "-addext",
        "keyUsage=critical,keyCertSign,cRLSign",
      ],
    )?;
    println!("new CA: cgls-ca.crt (import it in the VM)");
  }

  let alt_names: Vec<String> = hosts.iter().map(Host::alt_name).collect();
  write_file(
    &out.join("server.ext"),
    format!(
      "basicConstraints=CA:FALSE\n\
       keyUsage=critical,digitalSignature,keyEncipherment\n\
       extendedKeyUsage=serverAuth\nsubjectAltName={}\n",
      alt_names.join(",")
    ),
  )?;
  let key = tls.key.display().to_string();
  let cert = tls.cert.display().to_string();
  openssl(
    out,
    &[
      "req",
      "-newkey",
      "rsa:2048",
      "-nodes",
      "-sha256",
      "-keyout",
      &key,
      "-out",
      "server.csr",
      "-subj",
      &format!("/CN={}", hosts[0]),
    ],
  )?;
  openssl(
    out,
    &[
      "x509",
      "-req",
      "-in",
      "server.csr",
      "-CA",
      "cgls-ca.crt",
      "-CAkey",
      "cgls-ca.key",
      "-CAcreateserial",
      "-days",
      SERVER_DAYS,
      "-sha256",
      "-extfile",
      "server.ext",
      "-out",
      &cert,
    ],
  )?;
  for temp in ["server.csr", "server.ext", "openssl.cnf", "cgls-ca.srl"] {
    let _ = std::fs::remove_file(out.join(temp));
  }

  let names: Vec<String> = hosts.iter().map(Host::to_string).collect();
  println!(
    "server certificate for {}: {}, {}",
    names.join(", "),
    tls.cert.display(),
    tls.key.display()
  );
  Ok(())
}

#[cfg(test)]
mod tests {
  use super::*;

  #[test]
  fn hosts_are_addresses_or_safe_names() {
    assert!(matches!(
      "192.168.250.1".parse(),
      Ok(Host::Ip(_))
    ));
    assert!(matches!("::1".parse(), Ok(Host::Ip(_))));
    assert!(matches!(
      "app.lost-stories.net".parse(),
      Ok(Host::Dns(_))
    ));
    for bad in ["", "a,b", "a/b", "a b"] {
      assert!(bad.parse::<Host>().is_err(), "{bad:?}");
    }
    for local in ["localhost", "127.0.0.1", "0.0.0.0", "::1"] {
      assert!(
        local.parse::<Host>().unwrap().is_local(),
        "{local}"
      );
    }
    assert!(!"192.168.250.1".parse::<Host>().unwrap().is_local());
  }

  /// What `openssl` says about a certificate, apart from keys, dates and
  /// serial numbers.
  fn describe(cert: &Path) -> String {
    let output = Command::new("openssl")
      .args(["x509", "-noout", "-subject", "-issuer", "-ext"])
      .arg("basicConstraints,keyUsage,extendedKeyUsage,subjectAltName")
      .arg("-in")
      .arg(cert)
      .output()
      .unwrap();
    assert!(output.status.success());
    String::from_utf8(output.stdout).unwrap()
  }

  /// Whether `cert` is still valid in `days` days.
  fn valid_for(cert: &Path, days: u32) -> bool {
    Command::new("openssl")
      .args(["x509", "-noout", "-checkend", &(days * 86400).to_string()])
      .arg("-in")
      .arg(cert)
      .output()
      .unwrap()
      .status
      .success()
  }

  /// The certificate and the CA must be what Python's `certs.main` makes.
  /// Skipped without `openssl` on PATH or the server's Python environment.
  #[test]
  fn the_certificates_equal_the_python_ones() {
    let server_dir = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("..");
    let env = server_dir.join("..").join(".venv").join("server");
    let python = if cfg!(windows) {
      env.join("Scripts").join("python.exe")
    } else {
      env.join("bin").join("python")
    };
    if !python.is_file()
      || Command::new("openssl").arg("version").output().is_err()
    {
      eprintln!("skipped: no Python environment or no openssl");
      return;
    }
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path().to_path_buf();
    let config = dir.join("server.toml");
    let toml = [
      "[server]",
      "host = \"192.168.250.1\"",
      "cert = \"rust/server.crt\"",
      "key = \"rust/server.key\"",
      "[content]",
      "web = []",
      "master = \"m\"",
    ];
    std::fs::write(
      &config,
      toml.join(
        "
",
      ),
    )
    .unwrap();
    create_certificate(&config, Vec::new()).unwrap();

    let script = [
      "import sys",
      "from pathlib import Path",
      "from offline_server import certs",
      "hosts = ['app.lost-stories.net', '192.168.250.1']",
      "certs.main(Path(sys.argv[1]), Path(sys.argv[2]), hosts)",
    ];
    let status = Command::new(&python)
      .current_dir(&server_dir)
      .env(
        "PYTHONPATH",
        server_dir.join("prototype").join("src"),
      )
      .args(["-X", "utf8", "-c"])
      .arg(script.join(
        "
",
      ))
      .arg(dir.join("python/server.crt"))
      .arg(dir.join("python/server.key"))
      .status()
      .unwrap();
    assert!(status.success());

    for file in ["server.crt", "cgls-ca.crt"] {
      assert_eq!(
        describe(&dir.join("rust").join(file)),
        describe(&dir.join("python").join(file)),
        "{file}"
      );
    }
    let cert = dir.join("rust/server.crt");
    assert!(valid_for(&cert, 396) && !valid_for(&cert, 398));
    assert!(!dir.join("rust/openssl.cnf").exists());
  }
}
