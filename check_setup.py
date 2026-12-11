"""
Buildathon 2: setup checker
Run it from your project folder with the virtual environment active:

    python check_setup.py

Every line should say [OK]. Fix anything marked [X]. [!] is a warning.
"""
import os
import re
import shutil
import subprocess
import sys

problems = 0
# The original kit. Students must work in their OWN fork of it, named buildathon2-name-regno.
KIT_OWNER, KIT_REPO = "jeevatrippy", "buildathon2-2026-student"
REPO_DIR = os.path.dirname(os.path.abspath(__file__))   # the main repo folder (where this file is)

# Official kit files. Students never change these.
KIT_FILES = ["AGENTS.md", "CLAUDE.md", "GEMINI.md", "README.md", "01-PREREQUISITES.md",
             "02-BUILDATHON-DAY-GUIDE.md", "03-PRACTICE.md", "04-AI-TUTOR-GUIDE.md",
             "check_setup.py", "docs", "learn", ".github", ".vscode/settings.json"]

# A Git "pre-commit hook": Git runs it before every commit. It stops a commit that changes
# kit files. Students' own folders are never blocked, and kit updates (Sync fork + git pull) still work.
HOOK_MARKER = "Buildathon 2 commit guard"
HOOK = r"""#!/bin/sh
# Buildathon 2 commit guard (installed by check_setup.py).
# Stops a commit that changes official kit files. Your own folders are never blocked.
git_dir=$(git rev-parse --git-dir)
# Kit updates (Sync fork + git pull) may create a merge commit: always allow those.
[ -f "$git_dir/MERGE_HEAD" ] && exit 0
changed=$(git diff --cached --name-only | grep -E '^(AGENTS\.md|CLAUDE\.md|GEMINI\.md|README\.md|0[1-4]-[A-Z-]+\.md|check_setup\.py|docs/|learn/|\.github/|\.vscode/settings\.json)')
if [ -n "$changed" ]; then
  echo ""
  echo "  STOP: this commit changes official Buildathon kit files:"
  echo "$changed" | sed 's/^/     - /'
  echo ""
  echo "  Kit files must stay unchanged."
  echo "  Undo your changes to each file listed above with:"
  echo "     git restore --staged --worktree FILE"
  echo "  Then commit again. Not sure? Ask your AI tutor."
  echo ""
  exit 1
fi
exit 0
"""


def git(*args):
    """Run a git command in the repo folder and return what it prints."""
    out = subprocess.run(["git", *args], capture_output=True, text=True, cwd=REPO_DIR)
    return out.stdout.strip()


def install_commit_guard():
    hooks_dir = git("rev-parse", "--git-path", "hooks")
    if not hooks_dir:
        return False
    hook_path = os.path.join(REPO_DIR, hooks_dir, "pre-commit")
    if os.path.exists(hook_path):
        with open(hook_path, encoding="utf-8", errors="ignore") as f:
            if HOOK_MARKER not in f.read():
                return False          # someone else's hook: don't overwrite it
    os.makedirs(os.path.dirname(hook_path), exist_ok=True)
    with open(hook_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(HOOK)
    os.chmod(hook_path, 0o755)        # make it runnable on Mac/Linux
    return True



def github_fork_parent(owner, name):
    """Ask GitHub which repo this one was forked from. Returns 'owner/repo', '' (not a fork) or None (offline)."""
    import json, urllib.request
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{owner}/{name}",
                                     headers={"User-Agent": "buildathon2-check-setup"})
        with urllib.request.urlopen(req, timeout=6) as r:
            data = json.load(r)
        return (data.get("parent") or {}).get("full_name", "") if data.get("fork") else ""
    except Exception:
        return None

def ok(msg):
    print(f"  [OK] {msg}")


def bad(msg, fix):
    global problems
    problems += 1
    print(f"  [X]  {msg}")
    print(f"       FIX: {fix}")


def warn(msg):
    print(f"  [!]  {msg}")


print("\n=== Buildathon 2 setup check ===\n")

# 1. Python version
v = sys.version_info
version = f"{v.major}.{v.minor}.{v.micro}"
if v < (3, 10):
    bad(f"Python {version} is too old",
        "Install Python 3.12 (ask your AI tutor: Continue my setup)")
else:
    ok(f"Python {version}")
    if v >= (3, 14):
        warn("Very new Python. If pygame fails to install, use Python 3.12 instead.")

# 2. Virtual environment
in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
if in_venv:
    ok("Virtual environment is active")
else:
    bad("Virtual environment is NOT active",
        r"Run  .venv\Scripts\activate  (Windows) or  source .venv/bin/activate  (Mac)")

# 3. Libraries
for lib, pip_name in [("streamlit", "streamlit"), ("flask", "flask"), ("pygame", "pygame")]:
    try:
        from importlib.metadata import version as pkg_version
        __import__(lib)
        ok(f"{lib} {pkg_version(pip_name)}")
    except Exception:
        bad(f"{lib} is not installed", f"pip install {pip_name}")

# 4. Git
if shutil.which("git"):
    ok("Git is installed")

    def git_config(key):
        try:
            out = subprocess.run(["git", "config", "--global", key],
                                 capture_output=True, text=True)
            return out.stdout.strip()
        except Exception:
            return ""

    name, email = git_config("user.name"), git_config("user.email")
    if name and email:
        ok(f"Git user: {name} <{email}>")
    else:
        bad("Git name or email is not set",
            'git config --global user.name "Your Name"  and  '
            'git config --global user.email "you@example.com"')

    if git("rev-parse", "--is-inside-work-tree") == "true":
        remote = git("remote", "get-url", "origin")
        if remote:
            repo = remote.rstrip("/").removesuffix(".git").replace(":", "/").split("/")
            owner, name = (repo[-2], repo[-1]) if len(repo) >= 2 else ("", "")
            if owner.lower() == KIT_OWNER.lower() and name.lower() == KIT_REPO:
                bad("This is the ORIGINAL kit, not your own fork. Your work would not be saved to your GitHub.",
                    "Ask your AI tutor: Fix my fork  (fork the kit, then point this folder at your fork)")
            elif not re.fullmatch(r"buildathon2-[a-z-]+-([a-z0-9]*\d[a-z0-9]*|faculty|trainer)", name.lower()):
                bad(f"Your fork is called '{name}'. It must be buildathon2-name-regno (e.g. buildathon2-priya-711726ucs101).",
                    "Ask your AI tutor: Fix my fork  (rename it on GitHub, then update this folder)")
            else:
                parent = github_fork_parent(owner, name)
                if parent is None:
                    ok(f"Your fork on GitHub: {owner}/{name}")
                    warn("Couldn't reach GitHub to confirm it's a fork (offline?). Run this again later.")
                elif parent.lower() == f"{KIT_OWNER}/{KIT_REPO}".lower():
                    ok(f"Your fork on GitHub: {owner}/{name} (forked from {parent})")
                else:
                    bad(f"{owner}/{name} is NOT a fork of {KIT_OWNER}/{KIT_REPO}. Your trainers can't track it.",
                        "Ask your AI tutor: Fix my fork  (fork the kit on GitHub, then point this folder at it)")
        else:
            bad("This folder is not linked to GitHub (no remote). Your work can't be saved or tracked.",
                "Ask your AI tutor: Fix my fork  (fork the kit, then link this folder to YOUR fork)")

        # 5. Kit files: protected from commits, and unchanged
        if install_commit_guard():
            ok("Commit guard is on: Git won't let you commit changes to kit files")
        else:
            warn("Could not install the commit guard (a different pre-commit hook exists).")
        changed = git("status", "--porcelain", "--", *KIT_FILES)
        if changed:
            files = [line[3:] for line in changed.splitlines()]
            bad("You changed official kit files: " + ", ".join(files),
                "Undo it with:  git restore --staged --worktree " + " ".join(files))
        else:
            ok("Kit files are unchanged")
    else:
        bad("This folder is not linked to GitHub (downloaded as a ZIP, or copied?). Your work can't be saved or tracked.",
            "Ask your AI tutor: Fix my fork  (fork the kit, then clone YOUR fork: Get ready, Steps 3-4)")
else:
    bad("Git is not installed", "Install Git from git-scm.com (Get ready, Step 2), then reopen VS Code")

print()
if problems == 0:
    print("  ALL GOOD! You are ready for Buildathon 2. See you there!\n")
else:
    print(f"  {problems} problem(s) found. Fix them and run this again.\n")
