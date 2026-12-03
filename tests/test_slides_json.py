"""slides.py --json (image posts and their paths as JSON) and --collection typos."""
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "digest" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import slides  # noqa: E402


def reel(code, **fields):
    return {"shortcode": code, "url": f"https://www.instagram.com/reel/{code}/",
            "relevant": True, "is_video": False, "author": "ana", **fields}


def make_db(home, *reels):
    home.mkdir(parents=True, exist_ok=True)
    (home / "reels.json").write_text(
        json.dumps({"version": 1, "reels": {r["shortcode"]: r for r in reels}}), encoding="utf-8")


def run(home, *args):
    r = subprocess.run([sys.executable, str(SCRIPTS / "slides.py"), *args],
                       env={**os.environ, "SRD_HOME": str(home), "PYTHONIOENCODING": "utf-8"},
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_pending_json_lists_code_author_and_collection(tmp_path):
    make_db(tmp_path, reel("AAAAA1", collection="IA"), reel("BBBBB2", author=None),
            reel("CCCCC3", slides_text="ya leído"))
    assert run(tmp_path, "pending", "--json") == {"total": 2, "posts": [
        {"code": "AAAAA1", "author": "ana", "collection": "IA"},
        {"code": "BBBBB2", "author": None, "collection": None}]}
    assert run(tmp_path, "pending", "--json", "--collection", "ia")["total"] == 1


def test_fetch_json_with_nothing_to_read_is_still_json(tmp_path):
    make_db(tmp_path, reel("AAAAA1", is_video=True))
    assert run(tmp_path, "fetch", "--json") == {"ready": 0, "remaining": 0, "posts": []}


class OfflineFetcher(slides.Fetcher):
    """Images are already on disk, so nothing should be downloaded."""

    def __init__(self, *args):
        pass

    def download_images(self, *args):
        raise AssertionError("should reuse the images on disk")


def test_fetch_json_keeps_paths_with_spaces_and_accents_whole(tmp_path, monkeypatch, capsys):
    home = tmp_path / "Mis reels de categoría"
    make_db(home, reel("AAAAA1", author="josé"), reel("BBBBB2"))
    root = home / ".slides"
    (root / "AAAAA1").mkdir(parents=True)
    for n in (1, 2):
        (root / "AAAAA1" / f"{n:02d}.jpg").write_bytes(b"img")
    db = {"reels": {"AAAAA1": reel("AAAAA1", author="josé"), "BBBBB2": reel("BBBBB2")}}
    monkeypatch.setattr(slides, "load_db", lambda: db)
    monkeypatch.setattr(slides, "save_db", lambda db: None)
    monkeypatch.setattr(slides, "SLIDES_DIR", root)
    monkeypatch.setattr(slides, "Fetcher", OfflineFetcher)
    slides.cmd_fetch(SimpleNamespace(collection=None, limit=1, browser=None, username=None,
                                     delay=0, max_images=10, json=True))
    out = json.loads(capsys.readouterr().out)
    assert out["ready"] == 1 and out["remaining"] == 1
    post = out["posts"][0]
    assert post["code"] == "AAAAA1" and post["author"] == "josé"
    assert post["images"] == [str(root / "AAAAA1" / "01.jpg"), str(root / "AAAAA1" / "02.jpg")]
    assert all(Path(p).exists() for p in post["images"])


def run_failing(home, *args):
    r = subprocess.run([sys.executable, str(SCRIPTS / "slides.py"), *args],
                       env={**os.environ, "SRD_HOME": str(home), "PYTHONIOENCODING": "utf-8"},
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 1
    return r.stderr


def test_unknown_collection_suggests_the_closest_one(tmp_path):
    make_db(tmp_path, reel("AAAAA1", collection="Ideas de IA"), reel("BBBBB2", collection="Recetas"))
    for cmd in ("pending", "fetch"):
        err = run_failing(tmp_path, cmd, "--collection", "Ideas IA")
        assert "No reels in collection 'Ideas IA'" in err and '--collection "Ideas de IA"' in err


def test_known_collection_with_nothing_left_to_read_is_not_an_error(tmp_path):
    make_db(tmp_path, reel("AAAAA1", collection="IA", slides_text="ya leído"))
    assert run(tmp_path, "pending", "--json", "--collection", "IA") == {"total": 0, "posts": []}
