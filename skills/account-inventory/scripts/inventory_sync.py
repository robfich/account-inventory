#!/usr/bin/env python3
"""Keep the inventory in a private git repository, for machines that forget.

Cloud sessions start from a fresh container, so ~/ACCOUNTS.md would be lost
after every session. When ACCOUNT_INVENTORY_REPO is set (OWNER/NAME of a
private GitHub repository), the inventory lives in a clone of that repository
and every change is committed and pushed.

    inventory_sync.py path            print the inventory path
    inventory_sync.py pull            clone or update, create the file if missing
    inventory_sync.py push [MESSAGE]  commit ACCOUNTS.md and push it

Without ACCOUNT_INVENTORY_REPO, pull and push do nothing and path prints
$ACCOUNT_INVENTORY_PATH or ~/ACCOUNTS.md, so the same commands work locally.
"""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE = SKILL_DIR / "assets" / "template.md"
FILE_NAME = "ACCOUNTS.md"


def repo():
    return os.environ.get("ACCOUNT_INVENTORY_REPO", "").strip().strip("/")


def branch():
    return os.environ.get("ACCOUNT_INVENTORY_BRANCH", "").strip() or None


def clone_dir():
    configured = os.environ.get("ACCOUNT_INVENTORY_CLONE")
    if configured:
        return Path(configured).expanduser()
    return Path.home() / ".account-inventory" / (repo().split("/")[-1] or "data")


def inventory_path():
    configured = os.environ.get("ACCOUNT_INVENTORY_PATH")
    if configured:
        return Path(configured).expanduser()
    if repo():
        return clone_dir() / FILE_NAME
    return Path.home() / FILE_NAME


def git(*args, check=True, cwd=None):
    result = subprocess.run(["git", *args], cwd=cwd or clone_dir(), text=True,
                            capture_output=True)
    if check and result.returncode != 0:
        sys.stderr.write(result.stdout + result.stderr)
        raise SystemExit(f"git {' '.join(args)} failed")
    return result


def ensure_identity():
    if not git("config", "user.email", check=False).stdout.strip():
        git("config", "user.email", "account-inventory@localhost")
    if not git("config", "user.name", check=False).stdout.strip():
        git("config", "user.name", "account-inventory")


def pull():
    target = clone_dir()
    if not (target / ".git").exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://github.com/{repo()}.git"
        args = ["clone", "--quiet", url, str(target)]
        result = subprocess.run(["git", *args], text=True, capture_output=True)
        if result.returncode != 0:
            sys.stderr.write(result.stderr)
            raise SystemExit(
                f"Could not clone {repo()}. In a cloud session, attach it first "
                f"(add_repo owner={repo().split('/')[0]} repo={repo().split('/')[-1]} "
                "access=push), then run pull again.")
        ensure_identity()
        if branch():
            git("checkout", "-B", branch(), check=False)
    else:
        ensure_identity()
        has_remote_head = git("ls-remote", "--heads", "origin", check=False).stdout.strip()
        if has_remote_head:
            git("pull", "--rebase", "--autostash", "--quiet", "origin",
                branch() or current_branch())
    path = inventory_path()
    if not path.exists():
        shutil.copyfile(TEMPLATE, path)
        print(f"Created {path} from the template.")
    print(path)


def current_branch():
    name = git("symbolic-ref", "--short", "HEAD", check=False).stdout.strip()
    return name or "main"


def push(message):
    ensure_identity()
    git("add", FILE_NAME)
    if not git("diff", "--cached", "--quiet", check=False).returncode:
        print("Nothing to push: the inventory is unchanged.")
        return
    git("commit", "--quiet", "-m", message)
    name = branch() or current_branch()
    for attempt in range(5):
        result = git("push", "--quiet", "-u", "origin", f"HEAD:{name}", check=False)
        if result.returncode == 0:
            print(f"Pushed the inventory to {repo()} ({name}).")
            return
        if "rejected" in result.stderr or "fetch first" in result.stderr:
            # Another session pushed in the meantime: replay this change on top.
            git("pull", "--rebase", "--quiet", "origin", name)
            continue
        time.sleep(2 ** attempt)
    sys.stderr.write(result.stderr)
    raise SystemExit("Push failed. The change is committed locally; run push again.")


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else "path"
    if command == "path":
        print(inventory_path())
    elif command in ("pull", "push"):
        if not repo():
            print(inventory_path())
            return
        if command == "pull":
            pull()
        else:
            if not (clone_dir() / ".git").exists():
                raise SystemExit("No clone yet: run pull first.")
            push(" ".join(sys.argv[2:]) or "Update inventory")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
