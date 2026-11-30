"""offline-server certs: a local CA and the server's TLS certificate.

The game only talks HTTPS to app.lost-stories.net, so our server needs a
certificate for that name, signed by a CA the game's PC trusts (imported into
its Windows certificate store; today only the test VM's). Uses the openssl on
PATH (Git for Windows ships one). Writes [server] cert and key, and next to
them the CA:
  cgls-ca.key, cgls-ca.crt   the CA; only cgls-ca.crt goes into the VM's root
                             store
An existing CA is reused, so a new server certificate needs no new import.
Keys stay under local/work/ (private, not in git). Never import the CA on this PC;
on players' PCs it is a risk until I-032 is solved (docs/30-replacing-the-
server.md).
"""

import ipaddress
import os
import shutil
import subprocess
from pathlib import Path

CA_DAYS = 3650
# Chromium rejects server certificates valid for longer than 398 days.
SERVER_DAYS = 397
# Used instead of openssl's default config: the one in Git for Windows has a
# broken v3_ca section. Every extension is passed on the command line.
CONFIG = "[req]\ndistinguished_name = dn\nprompt = no\n[dn]\n"


def run(*args: str, cwd: Path) -> None:
  env = {**os.environ, "OPENSSL_CONF": str(cwd / "openssl.cnf")}
  done = subprocess.run(
    ["openssl", *args],
    cwd=cwd,
    env=env,
    capture_output=True,
    text=True,
    check=False,  # the error output is reported below
  )
  if done.returncode:
    raise SystemExit(f"openssl {args[0]} failed:\n{done.stderr}")


def kind(host: str) -> str:
  try:
    ipaddress.ip_address(host)
    return "IP"
  except ValueError:
    return "DNS"


def main(cert: Path, key: Path, hosts: list[str]) -> None:
  """A server certificate for hosts (the first is its common name) at cert
  and key, signed by the CA in cert's folder (made if missing)."""
  if not shutil.which("openssl"):
    raise SystemExit("openssl not found on PATH")
  out = cert.parent
  out.mkdir(parents=True, exist_ok=True)
  key.parent.mkdir(parents=True, exist_ok=True)
  (out / "openssl.cnf").write_text(CONFIG, encoding="ascii")
  if not (out / "cgls-ca.key").is_file():
    run(
      *("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-sha256"),
      *("-days", str(CA_DAYS), "-keyout", "cgls-ca.key", "-out", "cgls-ca.crt"),
      *("-subj", "/CN=CGLS local test CA"),
      *("-addext", "basicConstraints=critical,CA:TRUE"),
      *("-addext", "keyUsage=critical,keyCertSign,cRLSign"),
      cwd=out,
    )
    print("new CA: cgls-ca.crt (import it in the VM)")
  else:
    print("reusing CA: cgls-ca.crt")
  san = ",".join(f"{kind(h)}:{h}" for h in hosts)
  (out / "server.ext").write_text(
    "basicConstraints=CA:FALSE\n"
    "keyUsage=critical,digitalSignature,keyEncipherment\n"
    f"extendedKeyUsage=serverAuth\nsubjectAltName={san}\n",
    encoding="ascii",
  )
  run(
    *("req", "-newkey", "rsa:2048", "-nodes", "-sha256"),
    *("-keyout", str(key), "-out", "server.csr", "-subj", f"/CN={hosts[0]}"),
    cwd=out,
  )
  run(
    *("x509", "-req", "-in", "server.csr", "-CA", "cgls-ca.crt"),
    *("-CAkey", "cgls-ca.key", "-CAcreateserial", "-days", str(SERVER_DAYS)),
    *("-sha256", "-extfile", "server.ext", "-out", str(cert)),
    cwd=out,
  )
  for temp in ("server.csr", "server.ext", "openssl.cnf", "cgls-ca.srl"):
    (out / temp).unlink(missing_ok=True)
  print(f"server certificate for {', '.join(hosts)}: {cert}, {key}")
