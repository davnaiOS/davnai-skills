"""Promo from a website and reels by link (owner, 8 Dec 2026). No network: pages are served from this test."""
import argparse
import http.server
import json
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "davnai-video" / "scripts"))
import davnai  # noqa: E402

PAGE = """<!doctype html><html><head><title>Plans | Acme Studio</title>
<meta property="og:site_name" content="Acme Studio"><meta property="og:description" content="Edit and post your videos in minutes.">
<meta property="og:image" content="/share.jpg"><meta name="theme-color" content="#F2B33A">
<link rel="icon" href="/favicon.png" sizes="32x32"><link rel="apple-touch-icon" href="/apple.png">
<script>var x = "<h1>not this</h1>";</script></head><body><nav><li>Home</li></nav>
<h1>Your videos, done for you</h1><h2>Why creators switch</h2>
<ul><li>Shorts from one recording</li><li>Captions in 51 languages</li></ul>
<p>Pro is $19.99/month and Studio costs $14.99 per month, with a free plan for everyone who wants to try it first.</p>
<img src="/pic.jpg" alt="Editor"><img src="data:image/png;base64,AAA"><img src="/tracking-pixel.gif"><img src="/logo.svg">
<footer><li>Privacy</li></footer></body></html>"""


def test_reads_a_page_for_a_promo():
    s = davnai.read_site(PAGE, "https://acme.example/plans")
    assert s["name"] == "Acme Studio"
    assert s["tagline"] == "Edit and post your videos in minutes."
    assert s["headings"] == ["Your videos, done for you", "Why creators switch"]
    assert s["points"] == ["Shorts from one recording", "Captions in 51 languages"]  # not the menu or the footer
    assert "$19.99/month" in s["prices"] and "$14.99 per month" in s["prices"]
    assert [p["url"] for p in s["pictures"]] == ["https://acme.example/share.jpg", "https://acme.example/pic.jpg"]
    assert s["logo"] == "https://acme.example/apple.png"
    assert s["colour"] == "#F2B33A"


def test_site_saves_words_and_pictures(tmp_path, monkeypatch):
    jpg = b"\xff\xd8\xff" + b"0" * 20_000

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            body, kind = (PAGE.encode(), "text/html; charset=utf-8") if self.path.startswith("/plans") else (jpg, "image/jpeg") if self.path.endswith(".jpg") else (b"\x89PNG" + b"0" * 500, "image/png")
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("DAVNAI_STUDIO", str(tmp_path / "Studio"))
    monkeypatch.setattr(davnai, "STUDIO_DIR", tmp_path / "Studio")
    try:
        davnai.cmd_site(argparse.Namespace(url=f"http://127.0.0.1:{srv.server_port}/plans"))
    finally:
        srv.shutdown()
    project = next((tmp_path / "Studio" / "Projects").glob("*promo.davnai"))
    data = json.loads((project / "site.json").read_text(encoding="utf-8"))
    assert [p["file"] for p in data["pictures"]] == ["site/01.jpg", "site/02.jpg"]
    assert data["logo"] == "site/logo.png"
    assert (project / "site" / "01.jpg").exists()


def test_a_reel_link_must_be_a_link_and_a_refusal_says_what_to_do(monkeypatch):
    with pytest.raises(davnai.Problem, match="doesn't look like a link"):
        davnai.fetch_reference("not a link")
    monkeypatch.setattr(davnai.importlib.util, "find_spec", lambda name: None)
    monkeypatch.setattr(davnai.shutil, "which", lambda name: None)
    monkeypatch.setattr(davnai, "ask", lambda q, yes: False)
    with pytest.raises(davnai.Problem, match="put it in References"):
        davnai.fetch_reference("https://www.instagram.com/reel/abc/")
