# 📸 Instagram Unfollowers Checker

Find out who you follow on Instagram that **doesn't follow you back** and get a clean HTML report and a CSV.

- 🔒 **No password needed.** It uses Instagram's official data export, so there's no login, no scraping and no risk of your account getting flagged.
- 🐍 **Pure Python.** No dependencies to install.
- 📊 **Report** with stats, a searchable list, profile links and the date you followed each account. Also lists people who follow you but you don't follow back.

## 1. Get your Instagram data (one time, ~5–30 min)

1. Instagram app or website → **Settings** → **Accounts Center** → **Your information and permissions** → **Download your information**
2. **Download or transfer information** → choose your account → **Some of your information**
3. Select only **Followers and following** → **Download to device**
4. Date range: **All time** · Format: **JSON** (HTML works too)
5. **Create files**. Instagram emails you when the file is ready. Download the `.zip`.

## 2. Run it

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

The script reads `followers_*.json` and `following.json` from the export (zip or unzipped folder), normalizes usernames across Instagram's different export formats, and computes the set difference `following − followers`.
