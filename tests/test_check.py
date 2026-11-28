"""db.py check: digest.md and reels.json must agree on which reels went into which idea."""
import json
import os
import subprocess
import sys

from test_db import SCRIPTS, load, make_db, reel, run

DIGEST = """# IA: my saved reels digest
_Updated 2026-11-10 · 4 saved · 3 on topic · 2 unique ideas after merging_

## Do these first
1. **Subagents** → [entry](#subagents)

## Claude Code
### Subagents {#subagents}
Split big tasks.

### MCP servers {#mcp-servers}
Connect tools. See also [subagents](#subagents).
"""


def write(home, text=DIGEST):
    (home / "digest.md").write_text(text, encoding="utf-8")


def test_agreeing_digest_and_database(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp-servers"), reel("CCCCC3", relevant=False))
    write(tmp_path)
    assert "agree (2 ideas)" in run(tmp_path, "check")


def test_reports_every_kind_of_mismatch(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="sub-agents"),
            reel("DDDDD4", relevant=True, caption="new reel"))
    write(tmp_path, DIGEST.replace("[subagents](#subagents)", "[hooks](#hooks)")
          + "\n### Subagents again {#subagents}\nDuplicate.\n")
    out = run(tmp_path, "check")
    assert "2 ideas share the slug {#subagents}" in out
    assert "1 reels point to 'sub-agents', which is not in the digest" in out and "BBBBB2" in out
    assert "No reel points to {#mcp-servers}" in out and "set entry mcp-servers" in out
    assert "(#hooks)" in out
    assert "1 relevant reels are not in any idea yet" in out
    assert "agree" not in out


def test_marks_for_ideas_no_longer_in_the_digest(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp-servers"), reel("EEEEE5", relevant=True, entry="old"))
    run(tmp_path, "mark", "discarded", "old")
    run(tmp_path, "set", "entry", "mcp-servers", "EEEEE5")
    write(tmp_path)
    out = run(tmp_path, "check")
    assert "'old' is marked discarded but is not in the digest" in out
    # both ideas still have reels, so it could have been renamed to either, or dropped
    assert "db.py rename old NEW-SLUG" in out and "db.py mark todo old" in out


def test_orphan_mark_suggests_the_rename_when_one_idea_lacks_reels(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"))
    (tmp_path / "reels.json").write_text(
        (tmp_path / "reels.json").read_text(encoding="utf-8").replace(
            '"reels"', '"entries": {"mcp": {"status": "tried", "updated": 1762000000}}, "reels"', 1),
        encoding="utf-8")
    write(tmp_path)
    out = run(tmp_path, "check")
    assert "If it was renamed to {#mcp-servers}: db.py rename mcp mcp-servers" in out
    assert "db.py mark todo mcp" in out
    # following the suggestion moves the mark to the idea in the digest
    run(tmp_path, "rename", "mcp", "mcp-servers")
    db = json.loads((tmp_path / "reels.json").read_text(encoding="utf-8"))
    assert list(db["entries"]) == ["mcp-servers"]
    assert "is marked" not in run(tmp_path, "check")


def test_orphan_mark_whose_reels_are_lost_points_to_their_rename(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp"))
    run(tmp_path, "mark", "tried", "mcp")
    write(tmp_path)
    out = run(tmp_path, "check")
    assert "db.py rename mcp mcp-servers" in out
    assert "the db.py rename for its reels moves the mark too" in out
    assert "mark todo mcp" not in out


def test_slugs_inside_code_blocks_are_not_ideas(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp-servers"))
    write(tmp_path, DIGEST + "```\n### Not an idea {#nope}\n```\n")
    assert "agree (2 ideas)" in run(tmp_path, "check")


def test_missing_digest(tmp_path):
    make_db(tmp_path, reel("AAAAA1"))
    r = subprocess.run([sys.executable, str(SCRIPTS / "db.py"), "check"],
                       env={**os.environ, "SRD_HOME": str(tmp_path), "PYTHONIOENCODING": "utf-8"},
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode != 0 and "Write the digest first" in r.stderr


def _check(home, *args):
    return subprocess.run([sys.executable, str(SCRIPTS / "db.py"), "check", *args],
                          env={**os.environ, "SRD_HOME": str(home), "PYTHONIOENCODING": "utf-8"},
                          capture_output=True, text=True, encoding="utf-8")


def test_strict_fails_only_when_there_is_something_to_fix(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp-servers"))
    write(tmp_path)
    r = _check(tmp_path, "--strict")
    assert r.returncode == 0 and "agree (2 ideas)" in r.stdout
    write(tmp_path, DIGEST.replace("{#mcp-servers}", "{#mcp}"))
    r = _check(tmp_path, "--strict")
    assert r.returncode == 1 and "things to fix" in r.stdout and "'mcp-servers'" in r.stdout
    assert _check(tmp_path).returncode == 0  # without --strict it only reports


def test_suggests_the_rename_when_one_idea_lost_its_reels(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp"))
    write(tmp_path)
    out = run(tmp_path, "check")
    assert "Probably renamed to {#mcp-servers}: db.py rename mcp mcp-servers" in out
    run(tmp_path, "rename", "mcp", "mcp-servers")
    assert "agree (2 ideas)" in run(tmp_path, "check")


def test_without_a_single_candidate_the_rename_has_a_placeholder(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp-servers"),
            reel("CCCCC3", relevant=True, entry="old-one"), reel("DDDDD4", relevant=True, entry="old-two"))
    write(tmp_path)
    out = run(tmp_path, "check")
    assert "Point them to the idea they belong to: db.py rename old-one NEW-SLUG" in out
    assert "db.py rename old-two NEW-SLUG" in out and "Probably renamed" not in out


def test_fix_applies_the_rename_check_is_sure_of(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp"), reel("CCCCC3", relevant=True, entry="mcp"))
    run(tmp_path, "mark", "tried", "mcp")
    write(tmp_path)
    out = run(tmp_path, "check", "--fix")
    assert "Fixed: Moved 2 reels from 'mcp' to 'mcp-servers'. Its tried mark moved too." in out
    assert "agree (2 ideas)" in out
    reels = load(tmp_path)
    assert reels["BBBBB2"]["entry"] == reels["CCCCC3"]["entry"] == "mcp-servers"
    assert "mcp-servers" in run(tmp_path, "marks", "--status", "tried")


def test_fix_does_nothing_when_the_rename_is_a_guess(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp-servers"),
            reel("CCCCC3", relevant=True, entry="old-one"), reel("DDDDD4", relevant=True, entry="old-two"))
    write(tmp_path)
    out = run(tmp_path, "check", "--fix")
    assert "Nothing to fix automatically" in out and "Fixed" not in out
    assert "db.py rename old-one NEW-SLUG" in out
    assert load(tmp_path)["CCCCC3"]["entry"] == "old-one"


def test_fix_on_an_agreeing_digest_leaves_it_alone(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp-servers"))
    write(tmp_path)
    out = run(tmp_path, "check", "--fix", "--strict")
    assert "Nothing to fix automatically" in out and "agree (2 ideas)" in out


NEAR = DIGEST + """
### Subagent tricks {#subagent}
More on splitting tasks.

### Step 1 {#step-1}
First.

### Step 2 {#step-2}
Second.
"""


def test_hints_at_ideas_with_nearly_the_same_slug(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("AAAAA2", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp-servers"),
            reel("CCCCC3", relevant=True, entry="subagent"),
            reel("DDDDD4", relevant=True, entry="step-1"), reel("EEEEE5", relevant=True, entry="step-2"))
    write(tmp_path, NEAR)
    out = run(tmp_path, "check", "--strict")  # a hint is not a problem: --strict still passes
    assert "agree (5 ideas)" in out and "Maybe the same idea" in out
    assert "{#subagent} (1 reels) and {#subagents} (2 reels)" in out
    assert "db.py rename subagent subagents --digest" in out
    assert "step-1" not in out.split("Maybe the same idea")[1]


def test_no_hint_when_slugs_are_different_enough(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp-servers"))
    write(tmp_path)
    assert "Maybe the same idea" not in run(tmp_path, "check")


def test_separator_only_differences_are_near(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp-servers"),
            reel("CCCCC3", relevant=True, entry="mcp_servers"))
    write(tmp_path, DIGEST + "\n### MCP again {#mcp_servers}\nSame.\n")
    out = run(tmp_path, "check")
    assert "{#mcp_servers} (1 reels) and {#mcp-servers} (1 reels)" in out
    assert "db.py rename mcp_servers mcp-servers --digest" in out


def test_reels_in_an_idea_that_are_no_longer_relevant(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=False, entry="subagents"),
            reel("CCCCC3", relevant="maybe", entry="mcp-servers"),
            reel("DDDDD4", relevant=True, entry="mcp-servers"),
            reel("EEEEE5", relevant=False))
    write(tmp_path)
    out = run(tmp_path, "check")
    assert "1 things to fix" in out
    assert "2 reels back an idea but are not marked relevant" in out
    assert "db.py set relevant true BBBBB2 CCCCC3" in out
    assert "db.py set entry none BBBBB2 CCCCC3" in out
    assert "EEEEE5" not in out
    # following either suggestion makes them agree again
    run(tmp_path, "set", "relevant", "true", "BBBBB2")
    run(tmp_path, "set", "entry", "none", "CCCCC3")
    assert "agree (2 ideas)" in run(tmp_path, "check")


# ----------------------------------------------------------------- --json
def test_json_report_when_they_agree(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp-servers"))
    write(tmp_path)
    out = json.loads(run(tmp_path, "check", "--json"))
    assert out["ok"] is True and out["ideas"] == 2
    assert out["problems"] == [] and out["hints"] == [] and out["fixed"] is None
    assert out["digest"].endswith("digest.md")


def test_json_report_lists_problems_and_strict_still_fails(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp-servers"))
    write(tmp_path, DIGEST.replace("{#mcp-servers}", "{#mcp}"))
    r = _check(tmp_path, "--json", "--strict")
    assert r.returncode == 1
    out = json.loads(r.stdout)  # nothing but the JSON on stdout
    assert out["ok"] is False
    assert any("db.py rename mcp-servers mcp" in p for p in out["problems"])


def test_json_report_has_the_near_slug_hints(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("AAAAA2", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp-servers"),
            reel("CCCCC3", relevant=True, entry="subagent"),
            reel("DDDDD4", relevant=True, entry="step-1"), reel("EEEEE5", relevant=True, entry="step-2"))
    write(tmp_path, NEAR)
    out = json.loads(run(tmp_path, "check", "--json", "--strict"))
    assert out["ok"] is True and len(out["hints"]) == 1
    assert "db.py rename subagent subagents --digest" in out["hints"][0]


def test_json_report_says_what_fix_did(tmp_path):
    make_db(tmp_path, reel("AAAAA1", relevant=True, entry="subagents"),
            reel("BBBBB2", relevant=True, entry="mcp"))
    write(tmp_path)
    out = json.loads(run(tmp_path, "check", "--fix", "--json"))
    assert out["fixed"] == "Moved 1 reels from 'mcp' to 'mcp-servers'."
    assert out["ok"] is True
