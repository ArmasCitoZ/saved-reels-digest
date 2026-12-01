"""Tests for the reel database CLI (db.py next / set / similar / dump / show)."""
import json
import os
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "digest" / "scripts"


def reel(code, **fields):
    return {"shortcode": code, "url": f"https://www.instagram.com/reel/{code}/",
            "added_at": 1761600000, "relevant": None, **fields}


def make_db(home, *reels):
    home.mkdir(parents=True, exist_ok=True)
    db = {"version": 1, "reels": {r["shortcode"]: r for r in reels}}
    (home / "reels.json").write_text(json.dumps(db), encoding="utf-8")


def run(home, *args):
    env = {**os.environ, "SRD_HOME": str(home), "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, str(SCRIPTS / "db.py"), *args], env=env,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout


def load(home):
    return json.loads((home / "reels.json").read_text(encoding="utf-8"))["reels"]


# ----------------------------------------------------------------- status
def test_status_counts_each_platform(tmp_path):
    make_db(tmp_path, reel("AAAAA1"), reel("BBBBB2", relevant=True),
            reel("tt7400000000000000001", platform="tiktok"),
            reel("ytdQw4w9WgXcQ", platform="youtube"), reel("ytaBcDeFgHiJk", platform="youtube"))
    lines = [line.split() for line in run(tmp_path, "status").splitlines()]
    assert ["total", "5"] in lines
    assert ["from", "Instagram", "2"] in lines
    assert ["from", "TikTok", "1"] in lines
    assert ["from", "YouTube", "2"] in lines


def test_status_json_has_every_count(tmp_path):
    make_db(tmp_path, reel("AAAAA1", caption="hi", relevant=True, entry="hooks", transcript="t"),
            reel("BBBBB2", caption="x", relevant=True), reel("CCCCC3", relevant="maybe"),
            reel("DDDDD4", relevant=False, meta="unavailable"),
            reel("tt7400000000000000001", platform="tiktok", transcribe="failed"))
    out = json.loads(run(tmp_path, "status", "--json"))
    assert out["total"] == 5 and out["collection"] is None
    assert out["platforms"] == {"instagram": 4, "tiktok": 1, "youtube": 0}
    assert out["triage"] == {"pending": 1, "relevant": 2, "maybe": 1, "not_relevant": 1}
    assert (out["with_caption"], out["unavailable"], out["transcribed"]) == (2, 1, 1)
    assert (out["transcribe_failed"], out["merged"], out["waiting"]) == (1, 1, 1)


def test_status_json_with_a_collection(tmp_path):
    make_db(tmp_path, reel("AAAAA1", collection="IA"), reel("BBBBB2", collection="Cocina"))
    out = json.loads(run(tmp_path, "status", "--json", "--collection", "IA"))
    assert out["collection"] == "IA" and out["total"] == 1


def test_status_hides_platforms_with_nothing_saved(tmp_path):
    make_db(tmp_path, reel("AAAAA1"))
    out = run(tmp_path, "status")
    assert "from Instagram" in out and "TikTok" not in out and "YouTube" not in out


def test_status_and_unavailable_by_collection(tmp_path):
    make_db(tmp_path, reel("AAAAA1", collection="IA", relevant=True),
            reel("BBBBB2", collection="IA", meta="unavailable", author="gone"),
            reel("CCCCC3", collection="Recetas", meta="unavailable", author="cook"),
            reel("DDDDD4", collection="Tech"))
    lines = [line.split() for line in run(tmp_path, "status", "--collection", "ia").splitlines()]
    assert ["total", "2"] in lines and ["relevant", "1"] in lines
    out = run(tmp_path, "unavailable", "--collection", " IA ")
    assert "1 saved posts" in out and "@gone" in out and "@cook" not in out
    assert "No deleted" in run(tmp_path, "unavailable", "--collection", "Tech")


def test_unavailable_json_lists_the_deleted_posts(tmp_path):
    make_db(tmp_path, reel("AAAAA1"),
            reel("BBBBB2", collection="IA", meta="unavailable", author="gone"),
            reel("ytdQw4w9WgXcQ", platform="youtube", meta="unavailable",
                 url="https://www.youtube.com/watch?v=dQw4w9WgXcQ"))
    out = json.loads(run(tmp_path, "unavailable", "--json"))
    assert out["total"] == 2
    assert out["reels"][0] == {"code": "BBBBB2", "url": "https://www.instagram.com/reel/BBBBB2/",
                               "author": "gone", "collection": "IA", "platform": "instagram"}
    assert out["reels"][1]["platform"] == "youtube" and out["reels"][1]["author"] is None
    assert json.loads(run(tmp_path, "unavailable", "--json", "--collection", "ia"))["total"] == 1


def test_unavailable_json_when_there_are_none(tmp_path):
    make_db(tmp_path, reel("AAAAA1"))
    assert json.loads(run(tmp_path, "unavailable", "--json")) == {"total": 0, "reels": []}


def test_unknown_collection_is_an_error(tmp_path):
    make_db(tmp_path, reel("AAAAA1", collection="IA"))
    env = {**os.environ, "SRD_HOME": str(tmp_path), "PYTHONIOENCODING": "utf-8"}
    for cmd in ("status", "unavailable", "next", "dump", "similar", "recent"):
        r = subprocess.run([sys.executable, str(SCRIPTS / "db.py"), cmd, "--collection", "Recetas"],
                           env=env, capture_output=True, text=True, encoding="utf-8")
        assert r.returncode == 1 and "db.py collections" in r.stderr, cmd
        assert "Did you mean" not in r.stderr


def test_unknown_collection_suggests_the_closest_name(tmp_path):
    make_db(tmp_path, reel("AAAAA1", collection="Ideas de IA"), reel("BBBBB2", collection="Recetas"),
            reel("ytdQw4w9WgXcQ", platform="youtube", collection="Watch later"))
    for typo, meant in (("Ideas IA", "Ideas de IA"), ("watch_later", "Watch later"), ("receta", "Recetas")):
        err = run_failing(tmp_path, "next", "--collection", typo)
        assert f'Did you mean --collection "{meant}"?' in err, typo


# ------------------------------------------------------------------- next
def test_next_lists_only_untriaged(tmp_path):
    make_db(tmp_path, reel("AAAAA1", caption="new idea", author="ana"),
            reel("BBBBB2", relevant=True, caption="done"),
            reel("CCCCC3", relevant="maybe", caption="unsure", transcript="spoken words"))
    out = run(tmp_path, "next")
    assert "1 waiting" in out
    assert "AAAAA1 | @ana" in out
    assert "BBBBB2" not in out and "CCCCC3" not in out


def test_next_maybe_includes_transcript_and_respects_limit(tmp_path):
    make_db(tmp_path, reel("AAAAA1"), reel("CCCCC3", relevant="maybe", transcript="spoken words"))
    out = run(tmp_path, "next", "--maybe", "--limit", "5")
    assert "CCCCC3" in out and "TRANSCRIPT: spoken words" in out
    assert "(no caption)" in out  # AAAAA1 has nothing to show
    assert "Showing 1:" in run(tmp_path, "next", "--maybe", "--limit", "1")


def test_next_when_nothing_left(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=False))
    assert "Nothing left to triage." in run(tmp_path, "next")


def test_next_json_lists_the_waiting_reels(tmp_path):
    make_db(tmp_path, reel("AAAAA1", caption="a | b | c", author="ana", collection="IA"),
            reel("tt7400000000000000001", platform="tiktok", caption="x" * 50),
            reel("BBBBB2", relevant=True, caption="done"),
            reel("CCCCC3", relevant="maybe", transcript="spoken words"))
    out = json.loads(run(tmp_path, "next", "--json", "--chars", "20"))
    assert out["total"] == 2
    first, second = out["reels"]
    assert first == {"code": "AAAAA1", "author": "ana", "collection": "IA", "platform": "instagram",
                     "triage": None, "caption": "a | b | c"}  # a '|' no longer splits anything
    assert second["platform"] == "tiktok" and len(second["caption"]) == 20
    assert "transcript" not in first


def test_next_json_with_maybe_and_limit(tmp_path):
    make_db(tmp_path, reel("AAAAA1"), reel("CCCCC3", relevant="maybe", transcript="spoken words",
                                           slides_text="slide text"))
    out = json.loads(run(tmp_path, "next", "--json", "--maybe", "--limit", "1"))
    assert out["total"] == 2 and len(out["reels"]) == 1
    assert out["reels"][0]["caption"] is None and out["reels"][0]["transcript"] is None
    maybe = json.loads(run(tmp_path, "next", "--json", "--maybe"))["reels"][1]
    assert (maybe["triage"], maybe["transcript"], maybe["images"]) == ("maybe", "spoken words", "slide text")


def test_next_json_when_nothing_left(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=False))
    assert json.loads(run(tmp_path, "next", "--json")) == {"total": 0, "reels": []}


# -------------------------------------------------------------------- set
def test_set_parses_values_and_accepts_comma_lists(tmp_path):
    make_db(tmp_path, reel("AAAAA1"), reel("BBBBB2"), reel("CCCCC3"))
    out = run(tmp_path, "set", "relevant", "true", "AAAAA1,BBBBB2", "CCCCC3")
    assert "on 3 reels" in out
    assert all(r["relevant"] is True for r in load(tmp_path).values())
    run(tmp_path, "set", "relevant", "None", "CCCCC3")
    assert load(tmp_path)["CCCCC3"]["relevant"] is None
    run(tmp_path, "set", "topic", "Claude Code", "AAAAA1")
    assert load(tmp_path)["AAAAA1"]["topic"] == "Claude Code"


def test_set_reports_unknown_codes_without_failing(tmp_path):
    make_db(tmp_path, reel("AAAAA1"))
    out = run(tmp_path, "set", "relevant", "false", "AAAAA1", "ZZZZZ9")
    assert "on 1 reels" in out and "Unknown: ZZZZZ9" in out
    assert load(tmp_path)["AAAAA1"]["relevant"] is False
    assert "ZZZZZ9" not in load(tmp_path)


# ------------------------------------------------------------------- dump
def test_dump_shows_relevant_and_filters_undigested(tmp_path):
    make_db(tmp_path,
            reel("AAAAA1", relevant=True, caption="keep me", transcript="hola", lang="es"),
            reel("BBBBB2", relevant=True, caption="already merged", entry="idea-1"),
            reel("CCCCC3", relevant=False, caption="skip me"))
    out = run(tmp_path, "dump")
    assert "### AAAAA1" in out and "CAPTION: keep me" in out and "TRANSCRIPT (es): hola" in out
    assert "[entry: idea-1]" in out
    assert "CCCCC3" not in out
    out = run(tmp_path, "dump", "--undigested")
    assert "AAAAA1" in out and "BBBBB2" not in out
    assert "CCCCC3" in run(tmp_path, "dump", "--all")


def test_dump_truncates_long_captions(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, caption="word " * 100))
    line = next(ln for ln in run(tmp_path, "dump", "--chars", "20").splitlines()
                if ln.startswith("CAPTION:"))
    assert line.endswith("…") and len(line) == len("CAPTION: ") + 20


def test_dump_json_has_the_fields_of_each_reel(tmp_path):
    make_db(tmp_path,
            reel("AAAAA1", relevant=True, caption="### FAKE  TRANSCRIPT: not a block",
                 transcript="hola", lang="es", added_at=1761600000),
            reel("BBBBB2", relevant=True, caption="merged", entry="idea-1", slides_text="slide"),
            reel("CCCCC3", relevant=False, caption="skip me"))
    out = json.loads(run(tmp_path, "dump", "--json"))
    assert out["total"] == 2 and out["offset"] == 0 and out["next_offset"] is None
    a, b = out["reels"]
    assert a == {"code": "AAAAA1", "author": None, "url": "https://www.instagram.com/reel/AAAAA1/",
                 "entry": None, "saved": "2025-10-27", "caption": "### FAKE TRANSCRIPT: not a block",
                 "lang": "es", "transcript": "hola", "images": None}
    assert b["entry"] == "idea-1" and b["images"] == "slide" and b["transcript"] is None
    assert b["lang"] is None
    assert [r["code"] for r in json.loads(run(tmp_path, "dump", "--json", "--all"))["reels"]] == [
        "AAAAA1", "BBBBB2", "CCCCC3"]


def test_dump_json_cuts_long_text_like_the_text_output(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, caption="word " * 100, transcript="t " * 200))
    r = json.loads(run(tmp_path, "dump", "--json", "--chars", "20"))["reels"][0]
    assert len(r["caption"]) == 20 and r["caption"].endswith("…")
    assert len(r["transcript"]) == 60


def test_dump_json_when_nothing_to_merge(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=False, caption="no"))
    assert json.loads(run(tmp_path, "dump", "--json")) == {
        "total": 0, "offset": 0, "next_offset": None, "reels": []}


# ---------------------------------------------------------------- similar
def test_similar_groups_reels_with_the_same_wording(tmp_path):
    make_db(tmp_path,
            reel("AAAAA1", relevant=True, author="a",
                 caption="claude code subagents parallel refactor huge repository"),
            reel("BBBBB2", relevant=True, author="b",
                 caption="huge repository refactor with claude code subagents parallel"),
            reel("CCCCC3", relevant=True, author="c",
                 caption="pasta carbonara recipe guanciale pecorino eggs"),
            reel("DDDDD4", relevant=False,
                 caption="claude code subagents parallel refactor huge repository"))
    out = run(tmp_path, "similar")
    assert "1 candidate groups" in out
    group = next(ln for ln in out.splitlines() if ln.startswith("- "))
    assert "AAAAA1" in group and "BBBBB2" in group
    assert "CCCCC3" not in out and "DDDDD4" not in out


def test_similar_without_duplicates(tmp_path):
    make_db(tmp_path,
            reel("AAAAA1", relevant=True, caption="claude code subagents parallel refactor"),
            reel("CCCCC3", relevant=True, caption="pasta carbonara recipe guanciale pecorino"))
    assert "No obvious duplicates" in run(tmp_path, "similar")


def test_similar_json_without_duplicates(tmp_path):
    make_db(tmp_path,
            reel("AAAAA1", relevant=True, caption="claude code subagents parallel refactor"),
            reel("CCCCC3", relevant=True, caption="pasta carbonara recipe guanciale pecorino"))
    out = json.loads(run(tmp_path, "similar", "--json", "--engine", "python"))
    assert out == {"engine": "python", "reels": 2, "groups": [], "cross_language": []}


# ------------------------------------------------------------------- show
def test_show_prints_record_and_flags_unknown(tmp_path):
    make_db(tmp_path, reel("AAAAA1", caption="café ñandú"))
    out = run(tmp_path, "show", "AAAAA1", "ZZZZZ9")
    assert '"shortcode": "AAAAA1"' in out and "café ñandú" in out
    assert "unknown ZZZZZ9" in out


def test_show_one_code_prints_a_single_object(tmp_path):
    make_db(tmp_path, reel("AAAAA1", caption="hola"))
    out = json.loads(run(tmp_path, "show", "AAAAA1"))
    assert out["shortcode"] == "AAAAA1" and out["caption"] == "hola"


def test_show_several_codes_print_one_json_list_in_order(tmp_path):
    make_db(tmp_path, reel("AAAAA1"), reel("BBBBB2"))
    out = json.loads(run(tmp_path, "show", "BBBBB2", "ZZZZZ9", "AAAAA1"))
    assert [r.get("shortcode") or r.get("error") for r in out] == ["BBBBB2", "unknown ZZZZZ9", "AAAAA1"]


def test_show_comma_separated_codes_count_as_several(tmp_path):
    make_db(tmp_path, reel("AAAAA1"), reel("BBBBB2"))
    out = json.loads(run(tmp_path, "show", "AAAAA1,https://www.instagram.com/reel/BBBBB2/"))
    assert [r["shortcode"] for r in out] == ["AAAAA1", "BBBBB2"]


# ------------------------------------------------------------- collections
def _collection_db(home):
    make_db(home, reel("AAAAA1", caption="claude tip", collection="IA"),
            reel("BBBBB2", caption="pasta", collection="Recetas"),
            reel("CCCCC3", caption="no folder"),
            reel("DDDDD4", relevant=True, caption="agents", collection="IA"),
            reel("EEEEE5", relevant=True, caption="cake", collection="Recetas"))


def test_collections_lists_counts(tmp_path):
    _collection_db(tmp_path)
    out = run(tmp_path, "collections")
    lines = [ln.split() for ln in out.splitlines()]
    assert ["IA", "2"] in lines and ["Recetas", "2"] in lines
    assert "(no collection)" in out


def test_collections_marks_youtube_playlists(tmp_path):
    make_db(tmp_path, reel("AAAAA1", collection="IA"),
            reel("ytdQw4w9WgXcQ", platform="youtube", collection="Watch later"))
    out = run(tmp_path, "collections")
    assert "Watch later (YouTube playlist)" in out
    assert "IA (YouTube" not in out


def test_collections_json_lists_names_counts_and_playlists(tmp_path):
    make_db(tmp_path, reel("AAAAA1", collection="IA"), reel("BBBBB2", collection="IA"),
            reel("ytdQw4w9WgXcQ", platform="youtube", collection="Watch later"), reel("CCCCC3"))
    out = json.loads(run(tmp_path, "collections", "--json"))
    assert out == {"collections": [{"name": "IA", "reels": 2, "youtube_playlist": False},
                                   {"name": "Watch later", "reels": 1, "youtube_playlist": True}],
                   "without_collection": 1}


def test_collections_json_when_there_are_none(tmp_path):
    make_db(tmp_path, reel("AAAAA1"))
    assert json.loads(run(tmp_path, "collections", "--json")) == {"collections": [],
                                                                  "without_collection": 1}


def test_collections_empty_mentions_every_source(tmp_path):
    make_db(tmp_path, reel("AAAAA1"))
    out = run(tmp_path, "collections")
    assert "official" in out and "YouTube playlists" in out


def test_next_and_dump_filter_by_collection_case_insensitive(tmp_path):
    _collection_db(tmp_path)
    nxt = run(tmp_path, "next", "--collection", "ia")
    assert "1 waiting" in nxt and "AAAAA1" in nxt and "BBBBB2" not in nxt
    dump = run(tmp_path, "dump", "--collection", " IA ")
    assert "DDDDD4" in dump and "EEEEE5" not in dump


def mixed_platforms(home):
    make_db(home, reel("AAAAA1", caption="instagram idea", collection="IA", relevant=True),
            reel("tt7400000000000000001", platform="tiktok", caption="tiktok idea", collection="IA",
                 relevant=True),
            reel("tt7400000000000000002", platform="tiktok", caption="other"),
            reel("tt7400000000000000003", platform="tiktok", meta="unavailable"),
            reel("ytdQw4w9WgXcQ", platform="youtube", caption="youtube video"))


def test_platform_filters_the_reel_commands(tmp_path):
    mixed_platforms(tmp_path)
    status = json.loads(run(tmp_path, "status", "--json", "--platform", "tiktok"))
    assert status["total"] == 3 and status["platform"] == "tiktok"
    assert status["platforms"] == {"instagram": 0, "tiktok": 3, "youtube": 0}
    assert "(TikTok only)" in run(tmp_path, "status", "--platform", "tiktok")
    assert "(collection 'IA', TikTok only)" in run(tmp_path, "status", "--platform", "tiktok",
                                                   "--collection", "IA")
    nxt = json.loads(run(tmp_path, "next", "--json", "--platform", "youtube"))
    assert [r["code"] for r in nxt["reels"]] == ["ytdQw4w9WgXcQ"]
    gone = json.loads(run(tmp_path, "unavailable", "--json", "--platform", "tiktok"))
    assert [r["code"] for r in gone["reels"]] == ["tt7400000000000000003"]
    assert json.loads(run(tmp_path, "unavailable", "--json", "--platform", "instagram"))["total"] == 0
    dump = run(tmp_path, "dump", "--platform", "instagram")
    assert "AAAAA1" in dump and "tt7400000000000000001" not in dump
    recent = json.loads(run(tmp_path, "recent", "--json", "--days", "36500", "--platform", "tiktok"))
    assert [r["code"] for r in recent["reels"]] == ["tt7400000000000000001"]
    assert json.loads(run(tmp_path, "similar", "--json", "--engine", "python",
                          "--platform", "tiktok"))["reels"] == 1


def test_platform_combines_with_collection(tmp_path):
    mixed_platforms(tmp_path)
    out = json.loads(run(tmp_path, "status", "--json", "--platform", "tiktok", "--collection", "IA"))
    assert out["total"] == 1
    assert "Nothing left to triage in collection 'IA' (YouTube only)." in run(
        tmp_path, "next", "--platform", "youtube", "--collection", "IA")


def test_dump_continue_line_keeps_the_platform(tmp_path):
    make_db(tmp_path, *[reel(f"tt74000000000000000{i:02}", platform="tiktok", relevant=True,
                             caption="word " * 100) for i in range(5)])
    out = run(tmp_path, "dump", "--platform", "tiktok", "--max-total", "600")
    assert "--platform tiktok" in out.split("Continue with", 1)[1]


def test_unknown_platform_is_an_error(tmp_path):
    make_db(tmp_path, reel("AAAAA1"))
    env = {**os.environ, "SRD_HOME": str(tmp_path)}
    r = subprocess.run([sys.executable, str(SCRIPTS / "db.py"), "next", "--platform", "vimeo"],
                       env=env, capture_output=True, text=True)
    assert r.returncode != 0 and "invalid choice" in r.stderr


def test_unknown_collection_says_so(tmp_path):
    _collection_db(tmp_path)
    assert "No reels in collection 'Viajes'" in run_failing(tmp_path, "next", "--collection", "Viajes")
    # a real collection with nothing left still just says so
    run(tmp_path, "set", "relevant", "false", "AAAAA1")
    assert "Nothing left to triage in collection 'IA'" in run(tmp_path, "next", "--collection", "IA")


# ------------------------------------------------------------- dump budget
def _many_reels(home, n=10):
    make_db(home, *[reel(f"CODE{i:03d}", relevant=True, caption=f"idea {i} " + "x" * 300)
                    for i in range(n)])


def test_dump_stops_at_budget_and_tells_how_to_continue(tmp_path):
    _many_reels(tmp_path)
    out = run(tmp_path, "dump", "--max-total", "1000")
    shown = [ln for ln in out.splitlines() if ln.startswith("### ")]
    assert 0 < len(shown) < 10
    assert len(out) < 1600
    assert f"Continue with: dump --offset {len(shown)}" in out


def test_dump_offset_pages_through_everything_once(tmp_path):
    _many_reels(tmp_path)
    seen, offset = [], 0
    for _ in range(20):
        out = run(tmp_path, "dump", "--max-total", "1000", "--offset", str(offset))
        page = [ln.split()[1] for ln in out.splitlines() if ln.startswith("### ")]
        seen += page
        offset += len(page)
        if "Continue with" not in out:
            break
    assert seen == [f"CODE{i:03d}" for i in range(10)]


def test_dump_always_shows_at_least_one_reel_and_zero_means_no_limit(tmp_path):
    _many_reels(tmp_path, 3)
    assert run(tmp_path, "dump", "--max-total", "10").count("### ") == 1
    out = run(tmp_path, "dump", "--max-total", "0")
    assert out.count("### ") == 3 and "Continue with" not in out


# ------------------------------------------------------------------- dump paging
def test_dump_continue_line_keeps_every_filter(tmp_path):
    make_db(tmp_path, *[reel(f"PAGE{i:02d}", relevant=True, collection="IA", caption="x" * 200)
                        for i in range(4)], reel("OTHER9", relevant=True, collection="Viajes", caption="y"))
    out = run(tmp_path, "dump", "--collection", "IA", "--all", "--undigested",
              "--chars", "150", "--max-total", "300")
    hint = out.split("Continue with: ")[1].strip()
    assert hint.startswith("dump --offset 1")
    for piece in ('--collection "IA"', "--all", "--undigested", "--chars 150", "--max-total 300"):
        assert piece in hint


def test_following_the_continue_line_reads_each_reel_once(tmp_path):
    make_db(tmp_path, reel("OTHER1", relevant=True, collection="Viajes", caption="z"),
            *[reel(f"PAGE{i:02d}", relevant=True, collection="IA", caption="x" * 200) for i in range(5)])
    args, seen = ["dump", "--collection", "IA", "--max-total", "300"], []
    while True:
        out = run(tmp_path, *args)
        seen += [line.split()[1] for line in out.splitlines() if line.startswith("### ")]
        if "Continue with: " not in out:
            break
        args = ["dump", "--offset", out.split("--offset ")[1].split()[0], "--collection", "IA",
                "--max-total", "300"]
    assert seen == [f"PAGE{i:02d}" for i in range(5)]


# ------------------------------------------------------------------- set validation
def run_failing(home, *args):
    env = {**os.environ, "SRD_HOME": str(home), "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, str(SCRIPTS / "db.py"), *args], env=env,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode != 0
    return r.stderr


def test_set_refuses_a_misspelled_field(tmp_path):
    make_db(tmp_path, reel("AAAAA1"))
    assert "relevent" in run_failing(tmp_path, "set", "relevent", "true", "AAAAA1")
    assert "relevent" not in load(tmp_path)["AAAAA1"]


def test_set_refuses_an_invalid_triage_value(tmp_path):
    make_db(tmp_path, reel("AAAAA1"))
    assert "maybe" in run_failing(tmp_path, "set", "relevant", "yes", "AAAAA1")
    assert load(tmp_path)["AAAAA1"]["relevant"] is None
    assert "1 waiting" in run(tmp_path, "next")  # still reachable by triage


def test_set_accepts_every_triage_value(tmp_path):
    make_db(tmp_path, reel("AAAAA1"))
    for value, stored in (("TRUE", True), ("false", False), ("maybe", "maybe"), ("none", None)):
        run(tmp_path, "set", "relevant", value, "AAAAA1")
        assert load(tmp_path)["AAAAA1"]["relevant"] == stored


def test_set_entry_refuses_a_slug_the_digest_cannot_link_to(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="hooks"))
    for bad in ("Claude Code", "#hooks", "hooks)", "true"):
        err = run_failing(tmp_path, "set", "entry", bad, "AAAAA1")
        assert "not a valid slug" in err and "Nothing was changed" in err
    assert "Try: claude-code" in run_failing(tmp_path, "set", "entry", "Claude Code", "AAAAA1")
    assert load(tmp_path)["AAAAA1"]["entry"] == "hooks"


def test_set_entry_accepts_accents_and_clearing(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True))
    run(tmp_path, "set", "entry", "automatización_2", "AAAAA1")
    assert load(tmp_path)["AAAAA1"]["entry"] == "automatización_2"
    run(tmp_path, "set", "entry", "none", "AAAAA1")
    assert load(tmp_path)["AAAAA1"]["entry"] is None


def test_set_entry_warns_about_a_new_slug_close_to_one_in_use(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="subagents"), reel("CCCCC3", relevant=True))
    out = run(tmp_path, "set", "entry", "subagent", "CCCCC3")
    assert "Set entry='subagent' on 1 reels." in out
    assert "'subagents' already has 2 reels" in out
    assert "db.py rename subagent subagents" in out
    assert load(tmp_path)["CCCCC3"]["entry"] == "subagent"  # only a warning: it is still saved


def test_set_entry_does_not_warn_for_existing_or_unrelated_slugs(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="mcp_servers"),
            reel("BBBBB2", relevant=True), reel("CCCCC3", relevant=True))
    assert "Warning" not in run(tmp_path, "set", "entry", "mcp_servers", "BBBBB2")
    assert "Warning" not in run(tmp_path, "set", "entry", "prompting", "CCCCC3")
    # case and '-' / '_' differences count as near: they are the same idea typed differently
    assert "'mcp_servers' already has 2 reels" in run(tmp_path, "set", "entry", "MCP-servers", "CCCCC3")


# ------------------------------------------------------------------- output encoding
def test_set_relevant_warns_when_a_reel_still_backs_an_idea(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="hooks"),
            reel("BBBBB2", relevant=True, entry="subagents"), reel("CCCCC3", relevant=True))
    out = run(tmp_path, "set", "relevant", "false", "AAAAA1", "BBBBB2", "CCCCC3")
    assert "Set relevant=False on 3 reels." in out
    assert "2 of these reels still back an idea: AAAAA1 (hooks), BBBBB2 (subagents)" in out
    assert "db.py set entry none AAAAA1 BBBBB2" in out
    # the triage is saved anyway and the entries are left alone
    reels = load(tmp_path)
    assert reels["AAAAA1"]["relevant"] is False and reels["AAAAA1"]["entry"] == "hooks"
    assert "still back an idea" in run(tmp_path, "set", "relevant", "maybe", "AAAAA1")


def test_set_relevant_true_or_reels_without_idea_do_not_warn(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=False, entry="hooks"), reel("BBBBB2"))
    assert "Warning" not in run(tmp_path, "set", "relevant", "true", "AAAAA1")
    assert "Warning" not in run(tmp_path, "set", "relevant", "false", "BBBBB2")


def test_emoji_captions_print_on_a_windows_style_pipe(tmp_path):
    make_db(tmp_path, reel("AAAAA1", caption="prueba 🤖 automatización"))
    env = {**os.environ, "SRD_HOME": str(tmp_path), "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
    r = subprocess.run([sys.executable, str(SCRIPTS / "db.py"), "next"], env=env, capture_output=True)
    assert r.returncode == 0, r.stderr
    assert "🤖 automatización" in r.stdout.decode("utf-8")


# ------------------------------------------------------------- codes as links
def test_set_accepts_pasted_links(tmp_path):
    make_db(tmp_path, reel("AAAAA1"), reel("tt7300000000000000001"))
    out = run(tmp_path, "set", "relevant", "true",
              "https://www.instagram.com/reel/AAAAA1/?igsh=abc",
              "https://www.tiktok.com/@ana/video/7300000000000000001")
    assert "on 2 reels" in out
    reels = load(tmp_path)
    assert reels["AAAAA1"]["relevant"] is True and reels["tt7300000000000000001"]["relevant"] is True


def test_set_fails_and_changes_nothing_when_no_code_exists(tmp_path):
    make_db(tmp_path, reel("AAAAA1"))
    before = (tmp_path / "reels.json").read_text("utf-8")
    err = run_failing(tmp_path, "set", "relevant", "true", "ZZZZZ9,YYYYY8")
    assert "nothing was changed" in err and "ZZZZZ9, YYYYY8" in err
    assert (tmp_path / "reels.json").read_text("utf-8") == before


def test_show_accepts_links_and_fails_when_nothing_is_found(tmp_path):
    make_db(tmp_path, reel("AAAAA1", caption="hola"))
    assert '"caption": "hola"' in run(tmp_path, "show", "https://instagram.com/p/AAAAA1/")
    assert "None of these codes" in run_failing(tmp_path, "show", "ZZZZZ9")


def test_dump_json_pages_line_up_with_the_text_pages(tmp_path):
    _many_reels(tmp_path)
    seen, offset = [], 0
    for _ in range(20):
        text = run(tmp_path, "dump", "--max-total", "1000", "--offset", str(offset))
        out = json.loads(run(tmp_path, "dump", "--json", "--max-total", "1000", "--offset", str(offset)))
        page = [r["code"] for r in out["reels"]]
        assert page == [ln.split()[1] for ln in text.splitlines() if ln.startswith("### ")]
        assert out["offset"] == offset and out["total"] == 10
        seen += page
        if out["next_offset"] is None:
            assert "Continue with" not in text
            break
        assert f"dump --offset {out['next_offset']}" in text
        offset = out["next_offset"]
    assert seen == [f"CODE{i:03d}" for i in range(10)]
