#!/usr/bin/env python3
"""
Instagram Unfollowers Checker
-----------------------------
Finds the accounts you follow that don't follow you back, using the
official Instagram data export (no password, no scraping, no ban risk).

Usage:
    python3 unfollowers.py                      # asks for your username + export path
    python3 unfollowers.py path/to/export.zip   # zip or unzipped folder
    python3 unfollowers.py path/to/export -u myusername --no-open
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import re
import sys
import webbrowser
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

FOLLOWERS_RE = re.compile(r"(^|/)followers(_\d+)?\.(json|html)$")
FOLLOWING_RE = re.compile(r"(^|/)following\.(json|html)$")
HREF_RE = re.compile(r'href="https?://(?:www\.)?instagram\.com/(?:_u/)?([A-Za-z0-9._]+)/?"')


@dataclass(frozen=True)
class Account:
    username: str
    followed_at: int | None = None  # unix timestamp from the export

    @property
    def url(self) -> str:
        return f"https://www.instagram.com/{self.username}/"

    @property
    def followed_date(self) -> str:
        if not self.followed_at:
            return ""
        return datetime.fromtimestamp(self.followed_at).strftime("%Y-%m-%d")


# --------------------------------------------------------------------------- #
# Reading the export
# --------------------------------------------------------------------------- #
class ExportReader:
    """Reads files from either a .zip export or an unzipped folder."""

    def __init__(self, path: Path):
        self.path = path
        if path.is_file() and zipfile.is_zipfile(path):
            self._zip = zipfile.ZipFile(path)
            self._names = self._zip.namelist()
        elif path.is_dir():
            self._zip = None
            self._names = [p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()]
        else:
            raise SystemExit(f"Error: '{path}' is not a folder or a .zip file.")

    def find(self, pattern: re.Pattern) -> list[str]:
        return sorted(n for n in self._names if pattern.search(n))

    def read(self, name: str) -> str:
        if self._zip:
            return self._zip.read(name).decode("utf-8")
        return (self.path / name).read_text(encoding="utf-8")


def _username_from_entry(entry: dict) -> tuple[str | None, int | None]:
    """Instagram's JSON format varies between export versions; handle them all."""
    for item in entry.get("string_list_data", []):
        ts = item.get("timestamp")
        if item.get("value"):
            return item["value"], ts
        if item.get("href"):
            m = re.search(r"instagram\.com/(?:_u/)?([A-Za-z0-9._]+)", item["href"])
            if m:
                return m.group(1), ts
        if entry.get("title"):
            return entry["title"], ts
    if entry.get("title"):
        return entry["title"], None
    return None, None


def parse_accounts(text: str, filename: str) -> dict[str, Account]:
    accounts: dict[str, Account] = {}
    if filename.endswith(".html"):
        for name in HREF_RE.findall(text):
            accounts.setdefault(name.lower(), Account(name))
        return accounts

    data = json.loads(text)
    if isinstance(data, dict):  # e.g. {"relationships_following": [...]}
        entries = next((v for v in data.values() if isinstance(v, list)), [])
    else:
        entries = data
    for entry in entries:
        name, ts = _username_from_entry(entry)
        if name:
            accounts.setdefault(name.lower(), Account(name, ts))
    return accounts


def load_lists(reader: ExportReader) -> tuple[dict[str, Account], dict[str, Account]]:
    follower_files = reader.find(FOLLOWERS_RE)
    following_files = reader.find(FOLLOWING_RE)
    # Prefer JSON over HTML if both exist
    for files in (follower_files, following_files):
        if any(f.endswith(".json") for f in files):
            files[:] = [f for f in files if f.endswith(".json")]

    if not follower_files or not following_files:
        raise SystemExit(
            "Error: couldn't find followers/following files in this export.\n"
            "Make sure you requested 'Followers and following' in the export "
            "(see README.md for step-by-step instructions)."
        )

    followers: dict[str, Account] = {}
    for f in follower_files:
        followers.update(parse_accounts(reader.read(f), f))
    following: dict[str, Account] = {}
    for f in following_files:
        following.update(parse_accounts(reader.read(f), f))
    return followers, following


# --------------------------------------------------------------------------- #
# Report
# --------------------------------------------------------------------------- #
def write_csv(path: Path, accounts: list[Account]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["username", "profile_url", "you_followed_on"])
        for a in accounts:
            w.writerow([a.username, a.url, a.followed_date])


def write_html(path: Path, username: str, followers: int, following: int,
               not_back: list[Account], fans: list[Account]) -> None:
    def rows(accts: list[Account]) -> str:
        if not accts:
            return '<tr><td colspan="3" class="empty">Nobody here 🎉</td></tr>'
        return "\n".join(
            f'<tr><td>{i}</td><td><a href="{html.escape(a.url)}" target="_blank">@{html.escape(a.username)}</a></td>'
            f"<td>{a.followed_date or '—'}</td></tr>"
            for i, a in enumerate(accts, 1)
        )

    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Unfollowers report – @{html.escape(username)}</title>
<style>
  :root {{ --bg:#fafafa; --card:#fff; --text:#222; --muted:#777; --line:#eee; --accent:#d62976; }}
  @media (prefers-color-scheme: dark) {{
    :root {{ --bg:#111; --card:#1b1b1b; --text:#eee; --muted:#999; --line:#2a2a2a; --accent:#ff5c9a; }}
  }}
  body {{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; background:var(--bg);
         color:var(--text); margin:0; padding:32px 16px; }}
  .wrap {{ max-width:760px; margin:auto; }}
  h1 {{ margin:0 0 4px; }} .sub {{ color:var(--muted); margin-bottom:24px; }}
  .stats {{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin-bottom:24px; }}
  .stat {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px; }}
  .stat b {{ font-size:26px; display:block; }} .stat span {{ color:var(--muted); font-size:13px; }}
  .stat.hl b {{ color:var(--accent); }}
  details {{ background:var(--card); border:1px solid var(--line); border-radius:12px; margin-bottom:16px; }}
  summary {{ cursor:pointer; padding:14px 16px; font-weight:600; }}
  input {{ margin:0 16px 8px; padding:8px 10px; width:calc(100% - 54px); border-radius:8px;
          border:1px solid var(--line); background:var(--bg); color:var(--text); }}
  table {{ width:100%; border-collapse:collapse; }}
  td,th {{ text-align:left; padding:8px 16px; border-top:1px solid var(--line); }}
  th {{ color:var(--muted); font-weight:500; font-size:13px; }}
  td:first-child,th:first-child {{ width:40px; color:var(--muted); }}
  a {{ color:var(--accent); text-decoration:none; }} .empty {{ color:var(--muted); text-align:center; }}
  @media (max-width:600px) {{ .stats {{ grid-template-columns:repeat(2,1fr); }} }}
</style></head><body><div class="wrap">
<h1>@{html.escape(username)}</h1>
<div class="sub">Generated {datetime.now().strftime("%B %d, %Y at %H:%M")}</div>
<div class="stats">
  <div class="stat"><b>{followers}</b><span>Followers</span></div>
  <div class="stat"><b>{following}</b><span>Following</span></div>
  <div class="stat hl"><b>{len(not_back)}</b><span>Don't follow you back</span></div>
  <div class="stat"><b>{len(fans)}</b><span>You don't follow back</span></div>
</div>
<details open><summary>Don't follow you back ({len(not_back)})</summary>
  <input placeholder="Search…" oninput="filter(this)">
  <table><tr><th>#</th><th>Account</th><th>You followed on</th></tr>{rows(not_back)}</table></details>
<details><summary>Follow you, but you don't follow back ({len(fans)})</summary>
  <input placeholder="Search…" oninput="filter(this)">
  <table><tr><th>#</th><th>Account</th><th>They followed on</th></tr>{rows(fans)}</table></details>
<script>
function filter(inp) {{
  const q = inp.value.toLowerCase();
  inp.nextElementSibling.querySelectorAll("tr").forEach((tr, i) => {{
    if (i) tr.style.display = tr.textContent.toLowerCase().includes(q) ? "" : "none";
  }});
}}
</script></div></body></html>"""
    path.write_text(page, encoding="utf-8")


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main() -> None:
    ap = argparse.ArgumentParser(description="Find Instagram accounts that don't follow you back.")
    ap.add_argument("export", nargs="?", help="Path to your Instagram export (.zip or folder)")
    ap.add_argument("-u", "--username", help="Your Instagram username (used in the report title)")
    ap.add_argument("-o", "--out", default="reports", help="Output folder (default: reports)")
    ap.add_argument("--no-open", action="store_true", help="Don't open the report in a browser")
    args = ap.parse_args()

    print("📸 Instagram Unfollowers Checker\n")
    username = (args.username or input("Your Instagram username: ")).strip().lstrip("@") or "me"
    export = args.export or input("Path to your Instagram export (.zip or folder): ").strip().strip("'\"")
    export_path = Path(export).expanduser()

    followers, following = load_lists(ExportReader(export_path))

    not_back = sorted((following[k] for k in following.keys() - followers.keys()),
                      key=lambda a: a.username.lower())
    fans = sorted((followers[k] for k in followers.keys() - following.keys()),
                  key=lambda a: a.username.lower())

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    html_path = out / f"{username}_report_{stamp}.html"
    csv_path = out / f"{username}_not_following_back_{stamp}.csv"
    write_html(html_path, username, len(followers), len(following), not_back, fans)
    write_csv(csv_path, not_back)

    print(f"Followers:              {len(followers)}")
    print(f"Following:              {len(following)}")
    print(f"Don't follow you back:  {len(not_back)}")
    print(f"You don't follow back:  {len(fans)}\n")
    for a in not_back[:20]:
        print(f"  @{a.username}")
    if len(not_back) > 20:
        print(f"  ... and {len(not_back) - 20} more (see report)")
    print(f"\n✅ HTML report: {html_path.resolve()}")
    print(f"✅ CSV list:    {csv_path.resolve()}")

    if not args.no_open:
        webbrowser.open(html_path.resolve().as_uri())


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nCancelled.")
