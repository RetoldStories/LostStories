"""Export a Lost Stories capture for sharing, without personal data.

Run (reads the file only, sends nothing):
  mitmdump -nr capture.flows -s export_capture.py --set export_dir=shared

Writes one pair of files per game call into export_dir:
  01_page_MyPage.request.json / .response.json, 02_training_start..., ...
Kept: request and answer bodies of app.lost-stories.net/api/ calls.
Dropped: all headers (login id, session and DMM tokens), static files,
and whole calls with other players' or payment data (SKIP).
Masked: account ids, player id, player name and comment, guild and chat
room ids (MASK), wherever they appear.
"""

import json
from pathlib import Path

from mitmproxy import ctx

# Calls left out completely: chat (other players), money (payments),
# friend and guild (other players), system (device reports).
SKIP = ("/api/chat/", "/api/money/", "/api/friend/", "/api/guild/", "/api/system/")
# Fields replaced by "MASKED" in every object.
MASK = {
  "snsUserId",
  "userId",
  "playerId",
  "viewerId",
  "guildId",
  "guildMemberId",
  "roomId",
}
# Fields masked only inside the account objects `user` and `gameUser`
# (elsewhere `name` and `comment` are game texts we need).
ACCOUNT_MASK = {"id", "name", "comment"}


def clean(value, account=False):
  if isinstance(value, dict):
    out = {}
    for k, v in value.items():
      if k in MASK or (account and k in ACCOUNT_MASK):
        out[k] = "MASKED"
      else:
        out[k] = clean(v, k in ("user", "gameUser"))
    return out
  if isinstance(value, list):
    return [clean(v) for v in value]
  return value


def body(message):
  try:
    return clean(json.loads(message.get_text() or "null"))
  except ValueError:
    return None


class LostStoriesExport:
  def __init__(self):
    self.count = 0

  def load(self, loader):
    loader.add_option("export_dir", str, "shared", "Folder for the export")

  def response(self, flow):
    path = flow.request.path.split("?")[0]
    if flow.request.pretty_host != "app.lost-stories.net" or not path.startswith("/api/"):
      return
    if path.startswith(SKIP):
      return
    self.count += 1
    out = Path(ctx.options.export_dir)
    out.mkdir(parents=True, exist_ok=True)
    name = f"{self.count:02d}_" + path[5:].replace("/", "_")
    query = flow.request.path.partition("?")[2]
    pairs = [("request", body(flow.request) if flow.request.content else None),
             ("response", body(flow.response))]
    for kind, data in pairs:
      if kind == "request" and data is None and not query:
        continue
      if kind == "request" and query:
        data = {"query": query, "body": data}
      (out / f"{name}.{kind}.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8"
      )


addons = [LostStoriesExport()]
