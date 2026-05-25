#!/usr/bin/env python3
"""Small local web UI for the last30days engine.

Run from the repository root:
    py -3.12 tools/last30days-ui.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "skills" / "last30days" / "scripts" / "last30days.py"
HOST = "127.0.0.1"
PORT = int(os.environ.get("LAST30DAYS_UI_PORT", "8787"))
TIMEOUT_SECONDS = int(os.environ.get("LAST30DAYS_UI_TIMEOUT", "1200"))


HTML = r"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Last30Days Studio</title>
  <style>
    :root {
      color-scheme: dark;
      --bg: #111311;
      --panel: #1b1f1d;
      --panel-2: #232925;
      --text: #eef2ee;
      --muted: #aab5ad;
      --line: #354039;
      --accent: #54d18a;
      --accent-2: #f2c14e;
      --danger: #ff6b6b;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font: 14px/1.45 Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }
    .shell {
      min-height: 100vh;
      display: grid;
      grid-template-columns: minmax(320px, 430px) 1fr;
    }
    aside {
      border-right: 1px solid var(--line);
      background: var(--panel);
      padding: 20px;
    }
    main { padding: 20px; min-width: 0; }
    h1 { font-size: 21px; margin: 0 0 4px; letter-spacing: 0; }
    .sub { color: var(--muted); margin: 0 0 18px; }
    label { display: block; margin: 14px 0 7px; color: var(--muted); font-weight: 650; }
    input, select, textarea {
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 7px;
      background: #121512;
      color: var(--text);
      padding: 10px 11px;
      font: inherit;
      outline: none;
    }
    textarea { min-height: 92px; resize: vertical; }
    input:focus, select:focus, textarea:focus { border-color: var(--accent); }
    .row { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    .checks {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      margin-top: 8px;
    }
    .check {
      display: flex;
      align-items: center;
      gap: 8px;
      border: 1px solid var(--line);
      border-radius: 7px;
      padding: 8px;
      background: var(--panel-2);
      color: var(--text);
    }
    .check input { width: auto; }
    .actions { display: flex; gap: 10px; margin-top: 18px; }
    button {
      border: 1px solid var(--line);
      border-radius: 7px;
      background: var(--panel-2);
      color: var(--text);
      padding: 10px 12px;
      font-weight: 750;
      cursor: pointer;
    }
    button.primary {
      background: var(--accent);
      border-color: var(--accent);
      color: #061008;
      flex: 1;
    }
    button:disabled { opacity: .55; cursor: not-allowed; }
    .status {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      border: 1px solid var(--line);
      border-radius: 7px;
      background: var(--panel);
      padding: 10px 12px;
      margin-bottom: 12px;
      color: var(--muted);
    }
    .pill {
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 3px 8px;
      color: var(--accent-2);
      white-space: nowrap;
    }
    pre {
      margin: 0;
      min-height: calc(100vh - 84px);
      overflow: auto;
      white-space: pre-wrap;
      word-break: break-word;
      border: 1px solid var(--line);
      border-radius: 7px;
      background: #0b0d0c;
      padding: 15px;
      color: #e8eee9;
      font: 13px/1.5 "JetBrains Mono", Consolas, ui-monospace, monospace;
    }
    .error { color: var(--danger); }
    @media (max-width: 860px) {
      .shell { grid-template-columns: 1fr; }
      aside { border-right: 0; border-bottom: 1px solid var(--line); }
      pre { min-height: 420px; }
    }
  </style>
</head>
<body>
  <div class="shell">
    <aside>
      <h1>Last30Days Studio</h1>
      <p class="sub">Local UI cho research, rumor-watch và content brief.</p>

      <form id="form">
        <label for="topic">Topic</label>
        <textarea id="topic" placeholder='Angel Reese latest rumors' required></textarea>

        <label for="mode">Mode</label>
        <select id="mode">
          <option value="research">Research brief</option>
          <option value="breaking36">Breaking 36h deep</option>
          <option value="rumor">Rumor-watch content</option>
          <option value="sports">Sports/celeb article angle</option>
          <option value="compare">Comparison</option>
        </select>

        <div class="row">
          <div>
            <label for="emit">Output</label>
            <select id="emit">
              <option value="compact">Compact</option>
              <option value="md">Markdown</option>
              <option value="html">HTML</option>
              <option value="json">JSON</option>
              <option value="context">Context</option>
            </select>
          </div>
          <div>
            <label for="depth">Depth</label>
            <select id="depth">
              <option value="">Normal</option>
              <option value="quick">Quick</option>
              <option value="deep">Deep</option>
            </select>
          </div>
        </div>

        <label for="lookback">Time range</label>
        <select id="lookback">
          <option value="30d">Last 30 days</option>
          <option value="7d">Last 7 days</option>
          <option value="48h">Last 48 hours</option>
          <option value="36h">Last 36 hours</option>
          <option value="24h">Last 24 hours</option>
        </select>

        <label>Sources</label>
        <div class="checks">
          <label class="check"><input type="checkbox" name="source" value="reddit" checked> Reddit</label>
          <label class="check"><input type="checkbox" name="source" value="hn" checked> HN</label>
          <label class="check"><input type="checkbox" name="source" value="github" checked> GitHub</label>
          <label class="check"><input type="checkbox" name="source" value="polymarket" checked> Polymarket</label>
          <label class="check"><input type="checkbox" name="source" value="web"> Web</label>
          <label class="check"><input type="checkbox" name="source" value="youtube"> YouTube</label>
          <label class="check"><input type="checkbox" name="source" value="x"> X</label>
          <label class="check"><input type="checkbox" name="source" value="tiktok"> TikTok</label>
        </div>

        <div class="row">
          <label class="check"><input id="mock" type="checkbox"> Mock data</label>
          <label class="check"><input id="store" type="checkbox"> Store results</label>
        </div>

        <label for="saveDir">Save dir</label>
        <input id="saveDir" placeholder="Optional, e.g. C:\Users\Admin\Documents\Last30Days" />

        <div class="actions">
          <button class="primary" id="run" type="submit">Run</button>
          <button id="copy" type="button">Copy</button>
        </div>
      </form>
    </aside>
    <main>
      <div class="status">
        <span id="status">Ready</span>
        <span class="pill" id="cmd">No command yet</span>
      </div>
      <pre id="output">Nhập topic rồi bấm Run.</pre>
    </main>
  </div>

  <script>
    const form = document.getElementById("form");
    const output = document.getElementById("output");
    const statusEl = document.getElementById("status");
    const cmdEl = document.getElementById("cmd");
    const runBtn = document.getElementById("run");
    const copyBtn = document.getElementById("copy");

    function buildModeTopic(topic, mode) {
      const clean = topic.trim();
      if (mode === "rumor") {
        return clean + " | rumor-watch: identify trend heat, source trail, confirmed facts, unverified speculation, safe headline ideas, claims to avoid";
      }
      if (mode === "breaking36") {
        return clean + " | breaking 36h deep scan: prioritize newest posts, source trail, velocity, confirmed facts, speculation, and safe article hooks";
      }
      if (mode === "sports") {
        return clean + " | sports/celebrity content angle: explain why fans care, what is confirmed, what is speculation, and safe article hooks";
      }
      if (mode === "compare") {
        return clean + " | comparison: quick verdict, head-to-head, strongest evidence, bottom line";
      }
      return clean;
    }

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      runBtn.disabled = true;
      output.classList.remove("error");
      output.textContent = "Running...";
      statusEl.textContent = "Running research";
      cmdEl.textContent = "Starting engine";

      const sources = Array.from(document.querySelectorAll("input[name='source']:checked")).map(x => x.value);
      const payload = {
        mode: document.getElementById("mode").value,
        topic: buildModeTopic(document.getElementById("topic").value, document.getElementById("mode").value),
        emit: document.getElementById("emit").value,
        depth: document.getElementById("depth").value,
        lookback: document.getElementById("lookback").value,
        sources,
        mock: document.getElementById("mock").checked,
        store: document.getElementById("store").checked,
        saveDir: document.getElementById("saveDir").value.trim()
      };

      try {
        const res = await fetch("/run", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        const data = await res.json();
        cmdEl.textContent = data.command || "Command unavailable";
        statusEl.textContent = data.ok ? "Done" : "Failed";
        output.classList.toggle("error", !data.ok);
        output.textContent = data.output || data.error || "(empty)";
      } catch (err) {
        statusEl.textContent = "Failed";
        output.classList.add("error");
        output.textContent = String(err);
      } finally {
        runBtn.disabled = false;
      }
    });

    copyBtn.addEventListener("click", async () => {
      await navigator.clipboard.writeText(output.textContent);
      statusEl.textContent = "Copied output";
    });
  </script>
</body>
</html>
"""


def python_command() -> list[str]:
    if sys.version_info >= (3, 12):
        return [sys.executable]
    if os.name == "nt":
        return ["py", "-3.12"]
    return ["python3.12"]


def build_command(payload: dict[str, object]) -> list[str]:
    topic = str(payload.get("topic") or "").strip()
    if not topic:
        raise ValueError("Topic is required.")

    emit = str(payload.get("emit") or "compact")
    if emit not in {"compact", "md", "html", "json", "context"}:
        raise ValueError("Unsupported emit mode.")

    cmd = [*python_command(), str(ENGINE), topic, "--emit", emit]

    depth = str(payload.get("depth") or "")
    mode = str(payload.get("mode") or "")
    if mode == "breaking36" and not depth:
        depth = "deep"
    if depth == "quick":
        cmd.append("--quick")
    elif depth == "deep":
        cmd.append("--deep")

    lookback = str(payload.get("lookback") or "30d")
    if lookback.endswith("h"):
        hours = lookback.removesuffix("h")
        if not hours.isdigit():
            raise ValueError("Invalid hour lookback.")
        cmd.extend(["--lookback-hours", hours])
    elif lookback.endswith("d"):
        days = lookback.removesuffix("d")
        if not days.isdigit():
            raise ValueError("Invalid day lookback.")
        cmd.extend(["--lookback-days", days])

    sources = payload.get("sources") or []
    if isinstance(sources, list) and sources:
        safe_sources = [str(source).strip() for source in sources if str(source).strip()]
        if safe_sources:
            cmd.extend(["--search", ",".join(safe_sources)])

    if payload.get("mock"):
        cmd.append("--mock")
    if payload.get("store"):
        cmd.append("--store")

    save_dir = str(payload.get("saveDir") or "").strip()
    if save_dir:
        cmd.extend(["--save-dir", save_dir])

    return cmd


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path not in {"/", "/index.html"}:
            self.send_error(404)
            return
        self.respond(200, HTML, "text/html; charset=utf-8")

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/run":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            cmd = build_command(payload)
            completed = subprocess.run(
                cmd,
                cwd=ROOT,
                text=True,
                capture_output=True,
                timeout=TIMEOUT_SECONDS,
                encoding="utf-8",
                errors="replace",
            )
            output = completed.stdout
            if completed.stderr:
                output = f"{output}\n\n[stderr]\n{completed.stderr}".strip()
            body = {
                "ok": completed.returncode == 0,
                "command": " ".join(cmd),
                "output": output,
            }
        except subprocess.TimeoutExpired as exc:
            body = {
                "ok": False,
                "command": " ".join(exc.cmd) if isinstance(exc.cmd, list) else str(exc.cmd),
                "output": f"Timed out after {TIMEOUT_SECONDS} seconds.",
            }
        except Exception as exc:  # noqa: BLE001 - returned to local UI for debugging.
            body = {"ok": False, "command": "", "output": str(exc)}
        self.respond(200, json.dumps(body), "application/json; charset=utf-8")

    def log_message(self, format: str, *args: object) -> None:
        sys.stderr.write(f"[ui] {format % args}\n")

    def respond(self, status: int, body: str, content_type: str) -> None:
        encoded = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


def main() -> None:
    if not ENGINE.exists():
        raise SystemExit(f"Cannot find engine: {ENGINE}")
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}"
    print(f"Last30Days Studio running at {url}")
    print("Press Ctrl+C to stop.")
    try:
        webbrowser.open(url)
    except Exception:
        pass
    server.serve_forever()


if __name__ == "__main__":
    main()
