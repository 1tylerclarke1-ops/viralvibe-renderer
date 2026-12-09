"""Checks a Viral Vibe story file before it can be narrated or posted.

Run by hand:  python vibe/story_check.py            (checks everything in vibe/queue/)
              python vibe/story_check.py FILE ...   (checks those files)
vibe_post.py also runs it and skips any queued story that fails.
"""
import json
import re
import sys
from pathlib import Path

VIBE = Path(__file__).parent
CONFIG = json.loads((VIBE / "config.json").read_text())
GENRES = {"family_money", "relationships", "military_veterans", "neighbours",
          "workplace", "parents_kids", "strangers_public", "housing"}
MIN_WORDS, MAX_WORDS = 2400, 3400
BORROWED = ["know your place", "i hope you're happy"]
BANNED = [r"\blike and (follow|subscribe)\b", r"\bsubscrib", r"\bfollow (me|us|for)\b",
          r"\bhit (that|the) like\b", r"\bpart two\b", r"\bpart 2\b", r"\bto be continued\b"]
BANNED_TITLE = [r"started digging", r"you won'?t believe", r"\bwhat happened next\b"]


def voice_gender(voice):
    prefix = (voice or "")[:3]
    return {"am_": "male", "bm_": "male", "af_": "female", "bf_": "female"}.get(prefix)


def story_names(story):
    return {str(n).strip().lower() for n in story.get("names", []) if str(n).strip()}


def text_of(story):
    return " ".join([story.get("hook", "")] + list(story.get("beats", [])))


def check(story, others):
    """Returns a list of problems. Empty list = OK. `others` = every other story
    (queued and posted) the names must not clash with."""
    problems = []
    for field in ("id", "title", "genre", "shape", "caption", "hook", "beats", "narrator", "names"):
        if not story.get(field):
            problems.append(f"missing '{field}'")
    if story.get("genre") and story["genre"] not in GENRES:
        problems.append(f"unknown genre '{story['genre']}'")
    shapes = CONFIG.get("shapes", {})
    if story.get("shape") and story["shape"] not in shapes:
        problems.append(f"unknown shape '{story['shape']}' (see 'shapes' in config.json)")
    if story.get("heartwarming") and story.get("shape") not in (None, "quiet_kindness"):
        problems.append("a heartwarming story must use the 'quiet_kindness' shape")
         lowered = text_of(story).lower()
    if not story.get("heartwarming"):
        for field in ("refrain", "proof"):
            phrase = str(story.get(field, "")).strip().lower()
            if not phrase:
                problems.append(f"missing '{field}' (long-form skeleton, see STORY_SYSTEM.md)")
            elif lowered.count(phrase) < 5:
                problems.append(f"'{field}' appears {lowered.count(phrase)} times (needs 5+)")
        if not str(story.get("twist", "")).strip():
            problems.append("missing 'twist' (our own twist, see STORY_SYSTEM.md)")
    for phrase in BORROWED:
        if phrase in lowered:
            problems.append(f"uses a competitor's stock line ('{phrase}')") 

    narrator = story.get("narrator")
    if narrator and narrator not in ("male", "female"):
        problems.append("narrator must be 'male' or 'female'")
    voice = story.get("voice")
    if voice:
        if voice_gender(voice) is None:
            problems.append(f"unknown voice '{voice}'")
        elif narrator and voice_gender(voice) != narrator:
            problems.append(f"voice '{voice}' is {voice_gender(voice)} but the narrator is {narrator}")

    text = text_of(story)
    words = len(text.split())
    if not MIN_WORDS <= words <= MAX_WORDS:
        problems.append(f"{words} words (aim for about 2,900; allowed {MIN_WORDS}-{MAX_WORDS})")
    for pattern in BANNED:
        if re.search(pattern, text, re.I) or re.search(pattern, story.get("caption", ""), re.I):
            problems.append(f"asks for likes/follows or a sequel ('{pattern}')")
    for pattern in BANNED_TITLE:
        if re.search(pattern, story.get("title", ""), re.I):
            problems.append(f"vague title ('{pattern}')")

    mine = story_names(story)
    for name in sorted(mine):
        if not re.search(rf"\b{re.escape(name)}\b", text, re.I):
            problems.append(f"name '{name}' is listed but not in the story")
    reserved = {n.lower() for n in CONFIG.get("reserved_names", [])}
    for name in sorted(mine & reserved):
        problems.append(f"'{name}' is a competitor's character name")
    for other in others:
        if other.get("id") == story.get("id"):
            continue
        for name in sorted(mine & story_names(other)):
            problems.append(f"'{name}' was already used in {other.get('id')}")
    return problems


def load(folder):
    out = []
    for path in sorted(folder.glob("*.json")):
        data = json.loads(path.read_text())
        data["_path"] = path
        out.append(data)
    return out


if __name__ == "__main__":
    everything = load(VIBE / "queue") + load(VIBE / "posted")
    targets = [json.loads(Path(p).read_text()) for p in sys.argv[1:]] or load(VIBE / "queue")
    bad = 0
    for story in targets:
        problems = check(story, everything)
        print(("OK   " if not problems else "FAIL ") + str(story.get("id")))
        for p in problems:
            print("     - " + p)
        bad += bool(problems)
    sys.exit(1 if bad else 0)
