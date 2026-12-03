"""Fill in caption, author and duration for saved posts that do not have them yet.

  fetch_meta.py [--browser chrome | --username YOU] [--limit N] [--delay 3]
                [--collection NAME] [--platform instagram|tiktok|youtube]

Captions are enough for Claude to do a first topic triage, so only the posts
that matter get downloaded and transcribed later. --collection and --platform
read one Instagram collection or YouTube playlist and/or one platform first, like
db.py and transcribe.py, so the triage of that part can start before the rest. Progress is saved as it goes,
and on Ctrl+C; just run it again to continue.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import in_collection, load_db, log, save_db  # noqa: E402
from db import _no_such_collection  # noqa: E402
from ig import Blocked, Fetcher, NetworkError, Unavailable, outdated_ytdlp_hint  # noqa: E402

MAX_CONSECUTIVE_FAILS = 5
PLATFORMS = ("instagram", "tiktok", "youtube")


def needs_meta(r: dict, retry_failed: bool = False, collection: str | None = None,
               platform: str | None = None) -> bool:
    """No caption yet. Reels without a platform field come from Instagram."""
    return (not r.get("caption") and r.get("meta") != "ok"
            and (retry_failed or r.get("meta") not in ("failed", "unavailable"))
            and in_collection(r, collection)
            and platform in (None, r.get("platform") or "instagram"))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--browser", help="reuse cookies from this browser (chrome, firefox, edge, ...)")
    ap.add_argument("--username", help="reuse the instaloader session saved by collect.py live")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--delay", type=float, default=3.0, help="average seconds between requests")
    ap.add_argument("--retry-failed", action="store_true")
    ap.add_argument("--collection", help="only posts from this Instagram collection or YouTube playlist")
    ap.add_argument("--platform", choices=PLATFORMS, help="only posts saved on this platform")
    args = ap.parse_args()

    db = load_db()
    reels = db["reels"].values()
    if args.collection and not any(in_collection(r, args.collection) for r in reels):
        _no_such_collection(args.collection, {r["collection"] for r in reels if r.get("collection")})
    todo = [r for r in reels if needs_meta(r, args.retry_failed, args.collection, args.platform)]
    if args.limit:
        todo = todo[: args.limit]
    if not todo:
        where = ((f" in collection {args.collection!r}" if args.collection else "")
                 + (f" from {args.platform}" if args.platform else ""))
        print(f"Nothing to fetch{where}: every saved post there already has its caption."
              if where else "Nothing to fetch: every saved post already has its caption.")
        return

    f = Fetcher(args.browser, args.username, args.delay)
    ok = fails = gone = streak = 0
    log(f"Fetching metadata for {len(todo)} posts (~{len(todo) * args.delay / 60:.0f} min) ...")
    try:
        for n, r in enumerate(todo, 1):
            try:
                r.update({k: v for k, v in f.metadata(r["shortcode"], r.get("url")).items() if v is not None})
                r["meta"] = "ok"
                ok += 1
                streak = 0
            except Blocked as e:
                save_db(db)
                sys.exit(f"STOPPED: the site is asking for login or rate-limiting ({e}).\n"
                         f"Saved progress ({ok} done). Wait a while, or pass --browser with a "
                         "browser where you are logged in, then run again.")
            except NetworkError as e:
                save_db(db)
                sys.exit(f"STOPPED: no connection ({str(e)[:120]}). Progress saved ({ok} done); "
                         "run it again when you are back online.")
            except Unavailable as e:
                r["meta"], r["meta_error"] = "unavailable", str(e)[:300]
                gone += 1
                streak += 1  # still counts: a throttled session can look like "not available"
                if streak >= MAX_CONSECUTIVE_FAILS:
                    save_db(db)
                    sys.exit(f"STOPPED: {streak} posts in a row look deleted or private, which is more "
                             f"often Instagram throttling than real deletions. Progress saved ({ok} done). "
                             "Wait a while and run it again; when it finishes, --retry-failed checks "
                             "those posts once more.")
            except Exception as e:  # noqa: BLE001
                r["meta"], r["meta_error"] = "failed", str(e)[:300]
                fails += 1
                streak += 1
                if streak >= MAX_CONSECUTIVE_FAILS:
                    save_db(db)
                    hint = outdated_ytdlp_hint(str(e)) or "Try --browser, then run again."
                    sys.exit(f"STOPPED after {streak} failures in a row (last: {e}). "
                             f"Progress saved ({ok} done). {hint}")
            if n % 10 == 0:
                save_db(db)
                log(f"... {n}/{len(todo)}")
    except KeyboardInterrupt:
        # Without this, up to 9 posts read since the last save were lost on Ctrl+C.
        save_db(db)
        sys.exit(f"Interrupted. Progress saved ({ok} done); run it again to continue.")
    save_db(db)
    print(f"Metadata: {ok} ok, {gone} deleted or private, {fails} failed."
          + (" See them with: db.py unavailable" if gone else ""))


if __name__ == "__main__":
    main()
