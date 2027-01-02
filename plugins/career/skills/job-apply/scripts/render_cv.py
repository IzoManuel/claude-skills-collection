#!/usr/bin/env python3
import argparse
import base64
import html
import json
import os
import re
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

import ats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

BROWSERS = [
    "brave-browser", "brave", "chromium", "chromium-browser", "google-chrome", "google-chrome-stable",
    "microsoft-edge", "microsoft-edge-stable",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]


def inline(text):
    parts = re.split(r"(\[[^\]]+\]\([^)]+\))", text)
    out = []
    for p in parts:
        m = re.fullmatch(r"\[([^\]]+)\]\(([^)]+)\)", p)
        if m:
            out.append(f'<a href="{html.escape(m.group(2), quote=True)}">{fmt(m.group(1))}</a>')
        else:
            out.append(fmt(p))
    return "".join(out)


def fmt(text):
    t = html.escape(text, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    return t


def link_emails(contact_html):
    return re.sub(
        r'(?<![">:/\w.])([\w.+-]+@[\w-]+\.[\w.-]+)(?![^<]*</a>)',
        r'<a href="mailto:\1">\1</a>',
        contact_html,
    )


def blocks(lines):
    out, cur = [], []
    for ln in lines:
        if ln.strip() == "":
            if cur:
                out.append(cur)
                cur = []
        else:
            cur.append(ln.rstrip())
    if cur:
        out.append(cur)
    return out


def is_list(block):
    return all(re.match(r"^\s*[-*]\s+", ln) for ln in block)


def items(block):
    return [re.sub(r"^\s*[-*]\s+", "", ln) for ln in block]


def para(block, cls=None):
    c = f' class="{cls}"' if cls else ""
    return f"<p{c}>{inline(' '.join(block))}</p>"


def render_generic(lines, ind="    "):
    out = []
    for b in blocks(lines):
        if is_list(b):
            out.append(f"{ind}<ul>")
            out += [f"{ind}  <li>{inline(i)}</li>" for i in items(b)]
            out.append(f"{ind}</ul>")
        else:
            out.append(ind + para(b))
    return out


def split_h3(lines):
    head, subs, cur = [], [], None
    for ln in lines:
        m = re.match(r"^###\s+(.*)", ln)
        if m:
            cur = [m.group(1).strip(), []]
            subs.append(cur)
        elif cur:
            cur[1].append(ln)
        else:
            head.append(ln)
    return head, subs


def render_role(title, lines):
    bs = blocks(lines)
    date = ""
    if bs and not is_list(bs[0]):
        first = bs[0]
        date = first[0]
        rest = first[1:]
        bs = ([rest] if rest else []) + bs[1:]
    out = ['    <article class="role">',
           f'      <div class="role-head"><div class="role-title">{inline(title)}</div><div class="role-date">{inline(date)}</div></div>']
    for b in bs:
        if is_list(b):
            out.append("      <ul>")
            out += [f"        <li>{inline(i)}</li>" for i in items(b)]
            out.append("      </ul>")
        else:
            text = " ".join(b)
            m = re.match(r"^\**Technologies:?\**:?\s*(.*)", text)
            if m:
                out.append(f'      <p class="technologies"><strong>Technologies:</strong> {inline(m.group(1))}</p>')
            else:
                out.append("      " + para(b))
    out.append("    </article>")
    return out


def render_project(title, lines):
    desc = " ".join(" ".join(b) if not is_list(b) else " ".join(items(b)) for b in blocks(lines))
    return [f'    <article class="project"><p class="project-title">{inline(title)}</p><p class="project-desc">{inline(desc)}</p></article>']


def render_section(title, lines):
    key = title.lower()
    cls = "section education" if "education" in key else "section"
    out = ["", f'  <section class="{cls}">', f'    <h2 class="section-title">{inline(title)}</h2>']
    if "skill" in key:
        out.append('    <div class="skills">')
        for b in blocks(lines):
            src = items(b) if is_list(b) else [" ".join(b)]
            out += [f"      <p>{inline(i)}</p>" for i in src]
        out.append("    </div>")
    elif "experience" in key or "employment" in key or "project" in key:
        head, subs = split_h3(lines)
        out += render_generic(head)
        for t, body in subs:
            out += render_project(t, body) if "project" in key and "experience" not in key else render_role(t, body)
    else:
        head, subs = split_h3(lines)
        out += render_generic(head)
        for t, body in subs:
            out.append(f"    <h3>{inline(t)}</h3>")
            out += render_generic(body)
    out.append("  </section>")
    return out


def to_html(md_text, css_href, title):
    lines = md_text.splitlines()
    name, pre, sections, cur = "", [], [], None
    for ln in lines:
        if ln.startswith("# ") and not name:
            name = ln[2:].strip()
        elif ln.startswith("## "):
            cur = [ln[3:].strip(), []]
            sections.append(cur)
        elif cur:
            cur[1].append(ln)
        else:
            pre.append(ln)
    pb = blocks(pre)
    contact = link_emails(inline(" ".join(pb[0]))) if pb else ""
    summary = pb[1:] if len(pb) > 1 else []
    out = [
        "<!doctype html>",
        '<html lang="en">',
        "<head>",
        '  <meta charset="utf-8">',
        '  <meta name="viewport" content="width=device-width, initial-scale=1">',
        f"  <title>{html.escape(title)}</title>",
        f'  <link rel="stylesheet" href="{html.escape(css_href, quote=True)}">',
        "</head>",
        "<body>",
        '<main class="page">',
        '  <header class="header">',
        f'    <h1 class="name">{inline(name)}</h1>',
        f'    <p class="contact">{contact}</p>',
        "  </header>",
    ]
    for b in summary:
        out.append("")
        out.append("  " + (para(b, "summary") if not is_list(b) else "\n".join(render_generic([*b], "  "))))
    for t, body in sections:
        out += render_section(t, body)
    out += ["</main>", "</body>", "</html>", ""]
    return "\n".join(out)


def find_browser():
    env = os.environ.get("JOB_APPLY_BROWSER") or common.load_config()["browser"].get("pdf_binary")
    if env:
        return env
    preferred = (common.load_config()["browser"].get("name") or "").lower()
    ordered = sorted(BROWSERS, key=lambda b: 0 if preferred and preferred.split()[0] in b.lower() else 1)
    for b in ordered:
        p = shutil.which(b) or (b if os.path.isabs(b) and os.access(b, os.X_OK) else None)
        if p:
            return p
    return None


class DevTools:
    def __init__(self, ws_url, timeout=60):
        u = urllib.parse.urlparse(ws_url)
        self.sock = socket.create_connection((u.hostname, u.port), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f"GET {u.path} HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\nUpgrade: websocket\r\n"
                           f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        resp = b""
        while b"\r\n\r\n" not in resp:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("devtools handshake closed")
            resp += chunk
        if b" 101 " not in resp.split(b"\r\n", 1)[0]:
            raise ConnectionError(resp.split(b"\r\n", 1)[0].decode(errors="replace"))
        self.buf = resp.split(b"\r\n\r\n", 1)[1]
        self.next_id = 0

    def _read(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("devtools socket closed")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def _send_frame(self, payload):
        mask = os.urandom(4)
        n = len(payload)
        head = bytes([0x81])
        if n < 126:
            head += bytes([0x80 | n])
        elif n < 65536:
            head += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            head += bytes([0x80 | 127]) + struct.pack(">Q", n)
        self.sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def _recv_message(self):
        data = b""
        while True:
            b1, b2 = self._read(2)
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            mask = self._read(4) if b2 & 0x80 else None
            payload = self._read(n)
            if mask:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
            op = b1 & 0x0F
            if op == 0x8:
                raise ConnectionError("devtools closed the connection")
            if op in (0x9, 0xA):
                continue
            data += payload
            if b1 & 0x80:
                return json.loads(data)

    def call(self, method, **params):
        self.next_id += 1
        mid = self.next_id
        self._send_frame(json.dumps({"id": mid, "method": method, "params": params}).encode())
        while True:
            msg = self._recv_message()
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})

    def wait_event(self, name):
        while True:
            msg = self._recv_message()
            if msg.get("method") == name:
                return msg

    def close(self):
        self.sock.close()


def stop_group(proc):
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            return
        deadline = time.time() + 5
        while time.time() < deadline:
            proc.poll()
            try:
                os.killpg(proc.pid, 0)
            except ProcessLookupError:
                return
            time.sleep(0.1)


def print_pdf(browser, html_path, pdf_path):
    with tempfile.TemporaryDirectory() as profile:
        proc = subprocess.Popen(
            [browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
             "--password-store=basic", f"--user-data-dir={profile}", "--remote-debugging-port=0", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        try:
            port_file = Path(profile) / "DevToolsActivePort"
            deadline = time.time() + 30
            while not (port_file.exists() and port_file.read_text().strip()):
                if time.time() > deadline or proc.poll() is not None:
                    sys.exit(f"{browser} did not start a DevTools endpoint")
                time.sleep(0.2)
            port = port_file.read_text().split()[0]
            req = urllib.request.Request(f"http://127.0.0.1:{port}/json/new?about:blank", method="PUT")
            target = json.loads(urllib.request.urlopen(req, timeout=10).read())
            dt = DevTools(target["webSocketDebuggerUrl"])
            dt.call("Page.enable")
            dt.call("Page.navigate", url=html_path.resolve().as_uri())
            dt.wait_event("Page.loadEventFired")
            dt.call("Runtime.evaluate", expression="document.fonts.ready.then(() => true)", awaitPromise=True)
            result = dt.call("Page.printToPDF", printBackground=True, preferCSSPageSize=True,
                             displayHeaderFooter=False)
            dt.close()
            pdf_path.write_bytes(base64.b64decode(result["data"]))
        finally:
            stop_group(proc)
    if not pdf_path.exists() or pdf_path.stat().st_size == 0:
        sys.exit("PDF not produced")


def checks(pdf_path, md_text):
    results = []
    pages = None
    if shutil.which("pdfinfo"):
        info = subprocess.run(["pdfinfo", str(pdf_path)], capture_output=True, text=True).stdout
        m = re.search(r"Pages:\s+(\d+)", info)
        pages = int(m.group(1)) if m else None
    if pages is None:
        results.append(("WARN", "pages", "pdfinfo unavailable"))
    elif pages <= 2:
        results.append(("PASS", "pages", str(pages)))
    elif pages == 3:
        results.append(("WARN", "pages", "3 — aim for 2"))
    else:
        results.append(("FAIL", "pages", f"{pages} — too long"))

    raw = pdf_path.read_bytes()
    uris = set(re.findall(rb"/URI\s*\(([^)]*)\)", raw))
    n = len(uris)
    header = next((ln for ln in md_text.splitlines()[1:] if ln.strip()), "")
    expected = len(re.findall(r"\]\(https?://", header)) + len(re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", header))
    results.append(("PASS" if n >= expected else "FAIL", "links",
                    f"{n} clickable (header has {expected}): " + ", ".join(u.decode(errors='replace')[:40] for u in sorted(uris))))

    text = ""
    if shutil.which("pdftotext"):
        text = subprocess.run(["pdftotext", "-layout", str(pdf_path), "-"], capture_output=True, text=True).stdout
    if text:
        leaks = []
        if "file://" in text:
            leaks.append("file:// URL")
        if re.search(r"\b\d{1,2}/\d{1,2}/\d{2,4},?\s+\d{1,2}:\d{2}", text):
            leaks.append("date/time stamp")
        if re.search(r"^\s*\d+/\d+\s*$", text, re.M):
            leaks.append("page n/N footer")
        results.append(("FAIL" if leaks else "PASS", "header/footer", ", ".join(leaks) or "clean"))
        missing = []
        email = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", md_text)
        phone = re.search(r"\+?\d[\d ]{8,}\d", md_text)
        name = re.search(r"^#\s+(.+)$", md_text, re.M)
        for label, m in (("name", name), ("email", email), ("phone", phone)):
            val = (m.group(1) if label == "name" else m.group(0)) if m else None
            if not val or re.sub(r"\s", "", val) not in re.sub(r"\s", "", text):
                missing.append(label)
        results.append(("FAIL" if missing else "PASS", "contact", "missing " + ", ".join(missing) if missing else "name, email, phone present"))
    else:
        results.append(("WARN", "header/footer", "pdftotext unavailable"))
    return results


def main():
    ap = argparse.ArgumentParser(description="Render a CV markdown file to HTML (cv-template.css) and PDF.")
    ap.add_argument("markdown")
    ap.add_argument("--css", help="stylesheet path (default: cv-template.css next to the markdown)")
    ap.add_argument("--title", help="HTML <title> / PDF title")
    ap.add_argument("--html-only", action="store_true")
    ap.add_argument("--job", help="job ad text file (first line: job title) for the ATS keyword and title checks")
    ap.add_argument("--record", metavar="JOB", help="save the keyword result on this ledger listing (URL or employer/role words)")
    args = ap.parse_args()

    md = Path(args.markdown).resolve()
    if not md.exists():
        sys.exit(f"not found: {md}")
    css = Path(args.css).resolve() if args.css else md.parent / "cv-template.css"
    if not css.exists():
        sys.exit(f"stylesheet not found: {css}")
    css_href = os.path.relpath(css, md.parent)
    md_text = md.read_text()
    title = args.title or md.stem.replace("-", " ")

    html_path = md.with_suffix(".html")
    html_path.write_text(to_html(md_text, css_href, title))
    print(f"html  {html_path}")
    if args.html_only:
        return

    browser = find_browser()
    if not browser:
        sys.exit("no Chromium-based browser found (Brave, Chrome, Chromium, Edge); set browser.pdf_binary in the config or JOB_APPLY_BROWSER")
    pdf_path = md.with_suffix(".pdf")
    print_pdf(browser, html_path, pdf_path)
    print(f"pdf   {pdf_path}")
    results = checks(pdf_path, md_text)
    text = ats.pdf_text(pdf_path)
    if text:
        results += ats.parse_checks(text, md_text)
        if args.job:
            results += ats.keyword_checks(text, Path(args.job).read_text(), md_text)
            if args.record:
                print(ats.record(args.record, text, Path(args.job).read_text(), md.name))
        else:
            results.append(("WARN", "ats keywords", "no --job file: keyword coverage not checked"))
    for status, name, detail in results:
        print(f"{status:4}  {name}: {detail}")
    if any(s == "FAIL" for s, _, _ in results):
        sys.exit(1)


if __name__ == "__main__":
    main()
