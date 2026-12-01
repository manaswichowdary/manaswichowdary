"""Refreshes the numbers on the profile from live GitHub data.

Counts public repos, adds up language bytes across them, rebuilds the dashboard
image and points the README at it. Runs daily from a GitHub Action.
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER = os.environ.get("PROFILE_USER", "manaswichowdary")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
FONTS = os.environ.get("FONTS_DIR", os.path.join(ROOT, ".fonts", "node_modules", "@fontsource"))

# Build files and config, not programming languages: left out of the bar.
SKIP_LANGS = {"Makefile", "Dockerfile", "Procfile", "HCL", "Shell", "Batchfile", "CMake",
              "Jupyter Notebook", "Roff", "TeX", "Nix"}
TOP = 8
# The portfolio site and this profile repo are not projects: leave them out of the language bar.
SKIP_REPOS = {f"{USER}.github.io".lower(), USER.lower()}


def api(path):
    req = urllib.request.Request(f"https://api.github.com{path}", headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-stats",
        **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def public_repos():
    repos, page = [], 1
    while True:
        batch = api(f"/users/{USER}/repos?type=owner&per_page=100&page={page}")
        repos += batch
        if len(batch) < 100:
            return repos
        page += 1


def collect():
    repos = public_repos()
    totals = {}
    for r in repos:
        if r.get("fork") or r.get("archived") or r["name"].lower() in SKIP_REPOS:
            continue
        for lang, n in api(f"/repos/{USER}/{r['name']}/languages").items():
            if lang not in SKIP_LANGS:
                totals[lang] = totals.get(lang, 0) + n
    top = dict(sorted(totals.items(), key=lambda kv: -kv[1])[:TOP])
    return {"repo_count": len(repos), "languages": top}


def build(stats):
    tmp = os.path.join(ROOT, "stats.json")
    with open(tmp, "w") as f:
        json.dump(stats, f)
    out = os.path.join(ROOT, "assets", "auto", "dashboard.tmp.svg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "build_dashboard.py"), tmp, FONTS, out], check=True)
    os.remove(tmp)
    with open(out, "rb") as f:
        data = f.read()
    # A new file name whenever the picture changes, so GitHub never shows a stale copy.
    name = f"dashboard-{hashlib.sha1(data).hexdigest()[:8]}.svg"
    final = os.path.join(os.path.dirname(out), name)
    os.replace(out, final)
    for old in glob.glob(os.path.join(os.path.dirname(out), "dashboard-*.svg")):
        if old != final:
            os.remove(old)
    return f"assets/auto/{name}"


def patch_readme(path, stats):
    readme = os.path.join(ROOT, "README.md")
    with open(readme) as f:
        text = f.read()
    text = re.sub(r'assets/[^"\s]*/dashboard[^"\s]*\.svg', path, text)
    text = re.sub(r"stats: \d+ public repos", f"stats: {stats['repo_count']} public repos", text)
    with open(readme, "w") as f:
        f.write(text)


if __name__ == "__main__":
    stats = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else collect()
    print(json.dumps(stats))
    patch_readme(build(stats), stats)
