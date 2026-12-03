"""fetch_meta.py --collection / --platform: read the captions of one part of the saves first."""
import json
import os
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "digest" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import fetch_meta  # noqa: E402

REELS = {
    "AAAAA1": {"shortcode": "AAAAA1", "collection": "IA"},  # no platform field: Instagram
    "AAAAA2": {"shortcode": "AAAAA2", "collection": "Recetas"},
    "tt7300000000000000001": {"shortcode": "tt7300000000000000001", "platform": "tiktok"},
    "ytdQw4w9WgXcQ": {"shortcode": "ytdQw4w9WgXcQ", "platform": "youtube", "collection": "IA"},
    "AAAAA3": {"shortcode": "AAAAA3", "collection": "IA", "caption": "already read", "meta": "ok"},
    "AAAAA4": {"shortcode": "AAAAA4", "collection": "IA", "meta": "failed"},
}


def todo(**filters):
    return [k for k, r in REELS.items() if fetch_meta.needs_meta(r, **filters)]


def test_without_filters_every_post_without_caption_is_pending():
    assert todo() == ["AAAAA1", "AAAAA2", "tt7300000000000000001", "ytdQw4w9WgXcQ"]


def test_collection_keeps_only_that_collection_ignoring_case():
    assert todo(collection=" ia ") == ["AAAAA1", "ytdQw4w9WgXcQ"]


def test_platform_keeps_only_that_platform():
    assert todo(platform="youtube") == ["ytdQw4w9WgXcQ"]
    assert todo(platform="instagram") == ["AAAAA1", "AAAAA2"]  # no field counts as Instagram


def test_filters_combine_and_respect_retry_failed():
    assert todo(collection="IA", platform="instagram") == ["AAAAA1"]
    assert todo(collection="IA", platform="instagram", retry_failed=True) == ["AAAAA1", "AAAAA4"]


def run(home, *args):
    (home / "reels.json").write_text(json.dumps({"version": 1, "reels": REELS}), encoding="utf-8")
    env = {**os.environ, "SRD_HOME": str(home), "PYTHONIOENCODING": "utf-8"}
    return subprocess.run([sys.executable, str(SCRIPTS / "fetch_meta.py"), *args], env=env,
                          capture_output=True, text=True, encoding="utf-8")


def test_cli_suggests_the_closest_collection(tmp_path):
    r = run(tmp_path, "--collection", "Receta")
    assert r.returncode == 1
    assert "No reels in collection 'Receta'" in r.stderr and '--collection "Recetas"' in r.stderr


def test_cli_says_when_the_filtered_part_is_done(tmp_path):
    r = run(tmp_path, "--collection", "IA", "--platform", "tiktok")
    assert r.returncode == 0, r.stderr
    assert "Nothing to fetch in collection 'IA' from tiktok" in r.stdout


def test_cli_rejects_an_unknown_platform(tmp_path):
    r = run(tmp_path, "--platform", "vimeo")
    assert r.returncode == 2 and "invalid choice" in r.stderr
