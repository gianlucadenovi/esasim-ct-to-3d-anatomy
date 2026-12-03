# ── EsaSim block ──────────────────────────────────────────────────────
# Fetch files from the web (ws-fetch-files-from-the-web) · version 2 · worker block, Python: def run(ctx)
# Downloads files from URLs (one per line, or a base URL and file names) onto its output, for a project's assets or another block.
# Workspace: Gianluca De Novi's workspace · Author: Gianluca De Novi
# Saved: 2026-12-03
#
# Inputs   ctx.inputs["id"] is a list of files: .path .name .size .read_text() .read_json()
#   (none)
# Outputs  ctx.output("id", "name.ext") is the path to write; ctx.write_json / ctx.write_text
#   files       Files                     Files · The fetched files
#   telemetry   Live telemetry            ctx.telemetry("channel", data) while it runs
# Settings ctx.params["key"]
#   base        text      Base URL = ""
#   files       textarea  Files = ""
# Runs on  Any worker. Return a dict to fill the "result" output.
# EsaSim rewrites these lines from the block's definition each time it is saved: change the definition, not them.
# ── end of EsaSim block header ────────────────────────────────────────

def run(ctx):
    import os
    import time
    import urllib.request
    base = str(ctx.params.get("base") or "").strip()
    lines = [l.strip() for l in str(ctx.params.get("files") or "").splitlines() if l.strip() and not l.strip().startswith("#")]
    if not lines:
        raise RuntimeError("Files: name at least one file (with Base URL) or a full URL, one per line.")
    total, got = 0, []
    for i, line in enumerate(lines):
        # name <- URL: the file is written under that name (folders allowed); else the URL's own name
        if "<-" in line:
            name, n = [p.strip() for p in line.split("<-", 1)]
        else:
            name, n = "", line
        url = n if n.startswith("http") else base.rstrip("/") + "/" + n.lstrip("/")
        if not name:
            name = os.path.basename(n.split("?")[0])
        name = name.replace("\\", "/").lstrip("/")
        if not name or ".." in name.split("/"):
            raise RuntimeError("Not a file name: %r" % name)
        data = None
        for attempt in range(60):
            req = urllib.request.Request(url, headers={"User-Agent": "EsaSim worker"})
            with urllib.request.urlopen(req, timeout=300) as r:
                if r.status == 202:          # (still being fetched from where it is kept: try again)
                    ctx.progress(100.0 * i / len(lines), name + ": waiting for the file")
                    time.sleep(5)
                    continue
                data = r.read()
                break
        if data is None:
            raise RuntimeError("%s: not ready after 5 minutes (%s)" % (name, url))
        with open(ctx.output("files", name), "wb") as f:
            f.write(data)
        total += len(data)
        got.append(name)
        ctx.log("%s: %.1f MB" % (name, len(data) / 1e6))
        ctx.progress(100.0 * (i + 1) / len(lines), name)
    ctx.log("Fetched %d files (%.1f MB)." % (len(got), total / 1e6))
    return {"files": len(got), "megabytes": round(total / 1e6, 2)}
