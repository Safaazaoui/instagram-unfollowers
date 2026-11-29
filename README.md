# 📸 Instagram Unfollowers Checker

Find out who you follow on Instagram that **doesn't follow you back**.

## 👉 Use it online (easiest): **https://safaazaoui.github.io/instagram-unfollowers/**

1. Download your Instagram data (steps below, also shown on the site)
2. Open the site and drop in the `.zip` file
3. Done. See who doesn't follow you back, search the list, open profiles and download a CSV

🔒 **Private by design.** The website runs entirely in your browser. Your file is never uploaded anywhere, and you never enter your password.

---

## 1. Get your Instagram data (one time, ~5–30 min)

1. Instagram app or website → **Settings** → **Accounts Center** → **Your information and permissions** → **Download your information**
2. **Download or transfer information** → choose your account → **Some of your information**
3. Select only **Followers and following** → **Download to device**
4. Date range: **All time** · Format: **JSON** (HTML works too)
5. **Create files**. Instagram emails you when the file is ready. Download the `.zip`.

## 2. Or run it on your computer (Python)

```bash
python3 unfollowers.py path/to/instagram-export.zip -u your_username
```

Or just run `python3 unfollowers.py` and it will ask for your username and the export path. You can drag the zip into the terminal to paste its path.

Options:

| Flag | What it does |
|---|---|
| `-u, --username` | Your username (used in the report title) |
| `-o, --out` | Output folder (default `reports/`) |
| `--no-open` | Don't open the report in the browser automatically |

## Try it with sample data

```bash
python3 unfollowers.py sample_export -u demo
```

## Output

```
Followers:              3
Following:              4
Don't follow you back:  2
You don't follow back:  1
```

- `reports/<username>_report_<date>.html`: the visual report
- `reports/<username>_not_following_back_<date>.csv`: the list as a spreadsheet

`reports/` and `*.zip` are git-ignored so your personal data never gets committed.

## How it works

The website (`index.html`) and the Python script use the same logic. The site reads the zip with the browser's built-in decompression, so it has no dependencies and no server.


The script reads `followers_*.json` and `following.json` from the export (zip or unzipped folder), normalizes usernames across Instagram's different export formats, and computes the set difference `following − followers`.
