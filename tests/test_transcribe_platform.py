"""transcribe.py --platform: transcribe only the reels saved on one platform."""
import json
import os
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "digest" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import transcribe  # noqa: E402

BASE = {"relevant": True, "is_video": True}
REELS = {
    "AAAAA1": {**BASE, "shortcode": "AAAAA1", "collection": "IA"},  # no platform field: Instagram
    "tt7300000000000000001": {**BASE, "shortcode": "tt7300000000000000001", "platform": "tiktok"},
    "ytdQw4w9WgXcQ": {**BASE, "shortcode": "ytdQw4w9WgXcQ", "platform": "youtube", "collection": "IA"},
    "ytaBcDeFgHiJk": {**BASE, "shortcode": "ytaBcDeFgHiJk", "platform": "youtube"},
}


def todo(**filters):
    return [k for k, r in REELS.items() if transcribe.needs_transcript(r, **filters)]


def test_without_platform_every_reel_is_pending():
    assert todo() == list(REELS)


def test_platform_keeps_only_that_platform():
    assert todo(platform="youtube") == ["ytdQw4w9WgXcQ", "ytaBcDeFgHiJk"]
    assert todo(platform="tiktok") == ["tt7300000000000000001"]


def test_reels_without_the_field_count_as_instagram():
    assert todo(platform="instagram") == ["AAAAA1"]


def test_platform_combines_with_collection():
    assert todo(platform="youtube", collection="IA") == ["ytdQw4w9WgXcQ"]
    assert todo(platform="tiktok", collection="IA") == []


def run(home, *args):
    env = {**os.environ, "SRD_HOME": str(home), "PYTHONIOENCODING": "utf-8"}
    return subprocess.run([sys.executable, str(SCRIPTS / "transcribe.py"), *args], env=env,
                          capture_output=True, text=True, encoding="utf-8")


def test_cli_says_when_a_platform_has_nothing_to_transcribe(tmp_path):
    reels = {k: dict(r) for k, r in REELS.items() if k != "tt7300000000000000001"}
    (tmp_path / "reels.json").write_text(json.dumps({"version": 1, "reels": reels}), encoding="utf-8")
    r = run(tmp_path, "--platform", "tiktok")
    assert r.returncode == 0, r.stderr
    assert "Nothing to transcribe from tiktok" in r.stdout


def test_cli_rejects_an_unknown_platform(tmp_path):
    r = run(tmp_path, "--platform", "vimeo")
    assert r.returncode == 2 and "invalid choice" in r.stderr
