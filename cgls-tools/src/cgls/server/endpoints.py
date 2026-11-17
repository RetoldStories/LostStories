"""Build endpoint and page tables from the extracted web app (static analysis, no network).

Command: cgls server endpoints <js dir> <out dir>
Reads: system/apiPathMapping.js, common/storageKey.js and all other .js files.
Writes: <out>/endpoints.tsv, pages.tsv, models.tsv, web_modules.tsv, commands.tsv, page_commands.tsv.
The JS is minified, so the results are heuristic: payload and response fields are
guesses from names used near the call. Verify before relying on them.
"""
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Call:
    """What the web app does with one endpoint."""

    files: set[str] = field(default_factory=set[str])
    pay: set[str] = field(default_factory=set[str])
    resp: set[str] = field(default_factory=set[str])
    method: set[str] = field(default_factory=set[str])


def balanced(s: str, i: int, open_c: str, close_c: str) -> int:
    """Return index after the bracket that closes the one at s[i]. Skips strings."""
    depth = 0
    n = len(s)
    q: str | None = None
    while i < n:
        c = s[i]
        if q:
            if c == "\\":
                i += 1
            elif c == q:
                q = None
        elif c in "\"'`":
            q = c
        elif c == open_c:
            depth += 1
        elif c == close_c:
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return n


def split_top(s: str) -> list[str]:
    """Split a string on top-level commas."""
    parts: list[str] = []
    depth = 0
    q: str | None = None
    cur: list[str] = []
    i = 0
    while i < len(s):
        c = s[i]
        if q:
            cur.append(c)
            if c == "\\":
                i += 1
                cur.append(s[i])
            elif c == q:
                q = None
        elif c in "\"'`":
            q = c
            cur.append(c)
        elif c in "([{":
            depth += 1
            cur.append(c)
        elif c in ")]}":
            depth -= 1
            cur.append(c)
        elif c == "," and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    parts.append("".join(cur))
    return parts


def object_keys(expr: str) -> list[str] | None:
    """Top-level keys of an object literal expression."""
    expr = expr.strip()
    if not expr.startswith("{"):
        return None
    inner = expr[1:-1]
    keys: list[str] = []
    for p in split_top(inner):
        m = re.match(r"\s*[\"']?([A-Za-z_$][\w$]*)[\"']?\s*:", p)
        if m:
            keys.append(m.group(1))
        elif re.match(r"\s*([A-Za-z_$][\w$]*)\s*$", p):
            keys.append(p.strip())
    return keys


def func_body(s: str, name: str) -> tuple[str, str] | tuple[None, None]:
    """Find the body of a function called name: 'name=(..)=>{', 'name=function(..){', 'name:function(..){'."""
    pats = [
        r"(?:[,;{\s]|^)(?:const |let |var )?%s\s*=\s*(?:async\s*)?(?:\(([^)]*)\)|([\w$]+))\s*=>\s*\{",
        r"(?:[,;{\s]|^)(?:const |let |var )?%s\s*=\s*(?:async\s+)?function\s*\w*\s*\(([^)]*)\)\s*\{",
        r"(?:[,;{\s])%s\s*:\s*(?:async\s+)?function\s*\w*\s*\(([^)]*)\)\s*\{",
    ]
    for p in pats:
        m = re.search(p % re.escape(name), s)
        if m:
            start = s.index("{", m.end() - 1)
            params: str = (m.group(1) or (m.group(2) if m.lastindex and m.lastindex > 1 else "") or "")
            first = params.split(",")[0].strip()
            return first, s[start:balanced(s, start, "{", "}")]
    return None, None


def helper_fields(s: str, param: str, body: str, seen: set[str], depth: int) -> set[str]:
    """Fields read by same-file helpers that receive the response variable as first argument."""
    found: set[str] = set()
    if depth <= 0:
        return found
    for m in re.finditer(r"(?<![\w$])(?:this\.|[\w$]+\.)?([A-Za-z_$][\w$]*)\(\s*%s\s*[,)]" % re.escape(param), body):
        name = m.group(1)
        if name in seen or name in ("log", "parse", "stringify", "isArray", "keys"):
            continue
        seen.add(name)
        p2, b2 = func_body(s, name)
        if p2 and b2 and re.fullmatch(r"[\w$]+", p2):
            read: list[str] = re.findall(r"(?<![\w$.])%s\.([A-Za-z_]\w*)" % re.escape(p2), b2)
            found.update(read)
            found.update(helper_fields(s, p2, b2, seen, depth - 1))
    return found


def response_fields(s: str, cb: str) -> list[str]:
    cb = cb.strip()
    param: str | None = None
    body: str | None = None
    m = re.match(r"(?:async\s*)?(?:\(([^)]*)\)|([\w$]+))\s*=>\s*(\{)?", cb)
    m2 = re.match(r"function\s*\w*\s*\(([^)]*)\)\s*\{", cb)
    if m2:
        param, body = m2.group(1).split(",")[0].strip(), cb[m2.end() - 1:]
    elif m and (m.group(1) is not None or m.group(2)):
        param = (m.group(1) or m.group(2)).split(",")[0].strip()
        body = cb[m.end():]
    elif re.fullmatch(r"[\w$]+", cb):
        param, body = func_body(s, cb)
    if not param or not body or not re.fullmatch(r"[\w$]+", param):
        return []
    read: list[str] = re.findall(r"(?<![\w$.])%s\.([A-Za-z_]\w*)" % re.escape(param), body)
    fields = set(read)
    fields.update(helper_fields(s, param, body, set(), 2))
    return sorted(fields)


def native_commands(js: Path) -> dict[str, tuple[str, list[str]]]:
    """Map each wrapper in common/nativeCommand.js to (command name, payload keys)."""
    t = Path(js, "common/nativeCommand.js").read_text(encoding="utf-8")
    parts = re.split(r"[,;]n\.([A-Za-z_]\w*)=", t)
    out: dict[str, tuple[str, list[str]]] = {}
    for i in range(1, len(parts) - 1, 2):
        body = parts[i + 1][:600]
        cmd = re.search(r"\"([A-Z][A-Z0-9_]{2,})\"", body)
        if not cmd:
            continue
        found: list[str] = re.findall(r"[{,]([A-Za-z_]\w*):", body.split("sendCommand")[0] + body)
        keys = sorted(set(found))[:8]
        out[parts[i]] = (cmd.group(1), keys)
    return out


def command_calls(s: str, wrappers: dict[str, tuple[str, list[str]]]) -> set[tuple[str, str]]:
    """Native commands a module triggers, through the 'command' dependency or sendCommand."""
    m = re.match(r"\s*define\(\[([^\]]*)\],\(?function\(([^)]*)\)", s)
    found: set[tuple[str, str]] = set()
    if m:
        deps = [d.strip().strip("\"") for d in m.group(1).split(",")]
        params = [p.strip() for p in m.group(2).split(",")]
        if "command" in deps and deps.index("command") < len(params):
            p = params[deps.index("command")]
            names: list[str] = re.findall(r"(?<![\w$.])%s\.([A-Za-z_]\w*)\(" % re.escape(p), s)
            for name in names:
                if name in wrappers:
                    found.add((name, wrappers[name][0]))
                elif name == "sendCommand":
                    pass
            sent: list[str] = re.findall(r"(?<![\w$.])%s\.sendCommand\(\"([A-Z0-9_]+)\"" % re.escape(p), s)
            for c in sent:
                found.add(("sendCommand", c))
    return found


def payload_fields(s: str, pos: int, expr: str) -> list[str]:
    keys = object_keys(expr)
    if keys is not None:
        return keys
    expr = expr.strip()
    if re.fullmatch(r"[\w$]+", expr):
        window = s[max(0, pos - 4000):pos + 200]
        assigned: list[str] = re.findall(r"(?<![\w$.])%s\.([A-Za-z_]\w*)\s*=(?!=)" % re.escape(expr), window)
        found = set(assigned)
        m = re.search(r"(?<![\w$.])%s\s*=\s*(\{)" % re.escape(expr), window)
        if m:
            st = m.start(1)
            k = object_keys(window[st:balanced(window, st, "{", "}")])
            if k:
                found.update(k)
        return sorted(found)
    return ["?" + expr[:40]]


def main(js: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)

    api = Path(js, "system/apiPathMapping.js").read_text(encoding="utf-8")
    paths: dict[str, str] = dict(re.findall(r"([A-Za-z0-9_]+):\"(/[^\"]*)\"", api))
    models: dict[str, str] = dict(re.findall(r"([A-Za-z0-9_]+):\"(model|collection)\"",
                             Path(js, "common/storageKey.js").read_text(encoding="utf-8")))

    calls: defaultdict[str, Call] = defaultdict(Call)
    # (module, model ids, extra parameters, refresh count)
    pages: list[tuple[str, list[str], list[str], int]] = []
    wrappers = native_commands(js)
    cmd_use: defaultdict[tuple[str, str], set[str]] = defaultdict(set)
    page_cmds: dict[str, list[str]] = {}
    for f in sorted(js.rglob("*.js")):
        rel = f.relative_to(js).as_posix()
        if rel in ("system/apiPathMapping.js", "common/storageKey.js"):
            continue
        s = f.read_text(encoding="utf-8", errors="replace")
        used = command_calls(s, wrappers)
        if used:
            page_cmds[rel] = sorted(c for _, c in used)
            for name, c in used:
                cmd_use[(name, c)].add(rel)
        for m in re.finditer(r"\.(ajaxPost|ajaxGet)\(", s):
            i = m.end() - 1
            end = balanced(s, i, "(", ")")
            args = split_top(s[i + 1:end - 1])
            km = re.match(r"\s*[\w$]+\.linkList(?:\.([\w$]+)|\[\"([\w$]+)\"\])", args[0]) if args else None
            if not km:
                continue
            key: str = km.group(1) or km.group(2)
            c = calls[key]
            c.files.add(rel)
            c.method.add("POST" if m.group(1) == "ajaxPost" else "GET")
            if m.group(1) == "ajaxPost" and len(args) > 1:
                c.pay.update(payload_fields(s, m.start(), args[1]))
            elif len(args) > 1:
                c.pay.add("(path suffix) " + args[1].strip()[:30])
            if len(args) > 2:
                c.resp.update(response_fields(s, args[2]))
        for m in re.finditer(r"needModelIdObj\s*[:=]\s*\[", s):
            i = m.end() - 1
            arr = s[i:balanced(s, i, "[", "]")]
            ids: list[str] = re.findall(r"id\s*:\s*\"(\w+)\"", arr)
            extras: list[str] = re.findall(r"\{\s*([A-Za-z_]\w*)\s*:\s*[^}]*\}", arr)
            extra = [e for e in extras if e != "id"]
            refresh = len(re.findall(r"refresh\s*:\s*(?:!0|true)", arr))
            pages.append((rel, ids, sorted(set(extra)), refresh))

    with open(out / "endpoints.tsv", "w", encoding="utf-8", newline="\n") as w:
        w.write("key\tmethod\tpath\tcalled_from\tpayload_fields\tresponse_fields_read\n")
        for key in sorted(paths):
            c = calls.get(key)
            if c:
                w.write("\t".join([key, "/".join(sorted(c.method)), "/api" + paths[key],
                                   ";".join(sorted(c.files)), ",".join(sorted(c.pay)),
                                   ",".join(sorted(c.resp))]) + "\n")
            else:
                w.write("\t".join([key, "", "/api" + paths[key], "(no call found)", "", ""]) + "\n")
    with open(out / "pages.tsv", "w", encoding="utf-8", newline="\n") as w:
        w.write("file\tmodel_ids\tmaster_ids\tuser_ids\textra_params\trefresh_count\n")
        for rel, ids, extra, refresh in pages:
            master = [x for x in ids if not x.startswith("user") and x not in ("gameUser",)]
            user = [x for x in ids if x not in master]
            w.write("\t".join([rel, ",".join(ids), ",".join(master), ",".join(user), ",".join(extra), str(refresh)]) + "\n")
    with open(out / "models.tsv", "w", encoding="utf-8", newline="\n") as w:
        w.write("model_id\tkind\tpages_using\n")
        use: defaultdict[str, set[str]] = defaultdict(set)
        for rel, ids, _, _ in pages:
            for x in ids:
                use[x].add(rel)
        for k in sorted(models):
            w.write("\t".join([k, models[k], str(len(use.get(k, ())))]) + "\n")
    with open(out / "commands.tsv", "w", encoding="utf-8", newline="\n") as w:
        w.write("wrapper\tcommand\tpayload_keys\tused_by_modules\tcalled_from\n")
        for name in sorted(wrappers):
            c = wrappers[name][0]
            users = cmd_use.get((name, c), set[str]())
            w.write("\t".join([name, c, ",".join(wrappers[name][1]), str(len(users)), ";".join(sorted(users))[:300]]) + "\n")
    with open(out / "page_commands.tsv", "w", encoding="utf-8", newline="\n") as w:
        w.write("module\tnative_commands\n")
        for rel in sorted(page_cmds):
            w.write("%s\t%s\n" % (rel, ",".join(page_cmds[rel])))
    # coverage: files named in system/replacement.js (the app's full file list) vs files in the cache
    rep = Path(js, "system/replacement.js").read_text(encoding="utf-8")
    web = js.parent
    with open(out / "web_modules.tsv", "w", encoding="utf-8", newline="\n") as w:
        w.write("file\tin_cache\n")
        listed: list[str] = re.findall(r'"((?:js|css|template)/[^"]+\.(?:js|css|html))"', rep)
        for name in sorted(set(listed)):
            w.write("%s\t%s\n" % (name, "yes" if Path(web, name).exists() else "NO"))
    print("endpoints:", len(paths), "with call:", sum(1 for k in paths if k in calls),
          "| pages:", len(pages), "| models:", len(models),
          "| native wrappers:", len(wrappers), "| modules with commands:", len(page_cmds))
