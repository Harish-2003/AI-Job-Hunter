"""Safely persist bot state after another commit advances the main branch.

Keep newly-notified job history even when repository code changes during the run.
Never force-push and never replace a newer Instagram feed with an older one.
"""
import json
import shutil
import subprocess
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = ("data/state.json", "data/instagram_jobs.json", "data/scrape_report.json")


def git(*args):
    subprocess.run(["git", *args], cwd=ROOT, check=True)


def read_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def timestamp(feed):
    try:
        return datetime.fromisoformat(feed.get("generated_at", "1970-01-01T00:00:00+00:00"))
    except (TypeError, ValueError):
        return datetime.fromisoformat("1970-01-01T00:00:00+00:00")


def merge_state(remote, generated):
    merged = dict(remote)
    existing = dict(remote.get("jobs", {}))
    existing.update(generated.get("jobs", {}))
    merged["jobs"] = existing
    return merged


def persist():
    # First copy only generated data; do not carry an outdated source tree forward.
    with tempfile.TemporaryDirectory() as tmp:
        snapshot = Path(tmp)
        for name in FILES:
            destination = snapshot / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, destination)

        git("config", "user.name", "Job Hunter Bot")
        git("config", "user.email", "job-hunter@users.noreply.github.com")

        for attempt in range(1, 5):
            # Reset to the *latest* remote tree, then merge only the generated
            # state files. This avoids rejecting pushes because code changed.
            git("fetch", "origin", "main")
            git("reset", "--hard", "origin/main")
            current_state = read_json(ROOT / FILES[0], {"jobs": {}})
            new_state = read_json(snapshot / FILES[0], {"jobs": {}})
            merged = merge_state(current_state, new_state)
            (ROOT / FILES[0]).write_text(
                json.dumps(merged, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )

            current_feed = read_json(ROOT / FILES[1], {})
            new_feed = read_json(snapshot / FILES[1], {})
            if timestamp(new_feed) >= timestamp(current_feed):
                (ROOT / FILES[1]).write_text(
                    json.dumps(new_feed, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )

            current_report = read_json(ROOT / FILES[2], {})
            new_report = read_json(snapshot / FILES[2], {})
            if timestamp(new_report) >= timestamp(current_report):
                (ROOT / FILES[2]).write_text(
                    json.dumps(new_report, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )

            git("add", *FILES)
            staged = subprocess.run(
                ["git", "diff", "--cached", "--quiet"],
                cwd=ROOT, check=False
            )
            if staged.returncode == 0:
                print("Job history already up to date.")
                return
            git("commit", "-m", "Update job history")
            pushed = subprocess.run(
                ["git", "push", "origin", "HEAD:main"],
                cwd=ROOT, check=False,
            )
            if pushed.returncode == 0:
                print("Job history persisted.")
                return
            print(f"Push changed during run; retrying ({attempt}/4)")
            time.sleep(attempt * 2)
        raise RuntimeError("Unable to persist job history after 4 attempts")


if __name__ == "__main__":
    persist()
