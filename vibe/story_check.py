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

    problems += base44_checks(story)
    problems += maths_problems(story)
    problems += review_problems(story)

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


# ---- Ported from the Base44 app's story check (src/lib/storyCheck.server.js and the
# outline/editor prompts in src/lib/story.server.js). Same safeguards, our own stories.
ASK = re.compile(r"(like this video|like the video|hit (the )?like|follow the (page|channel)|give (us|me|this) a follow|"
                 r"leave a comment|drop a comment|comment below|subscribe|share this (video|story)|smash that)", re.I)
OPEN_ENDING = [r"\?[\"'”’)]*\s*$", r"to be continued", r"\bpart (two|2)\b", r"follow (me |the page )?for (part|more|the next)",
               r"(we|i) (may|might|will) never know", r"(can't|cannot|can not) stop wondering",
               r"still (haunted|wondering|searching)", r"(the|a) (single )?question (that )?(remains|refuses|still)", r"\bstay tuned\b"]
ENDS_CLEANLY = re.compile(r"[.!?…][\"'”’)]*\s*$")
NUMBER = re.compile(r"\d|\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|"
                    r"sixty|hundred|thousand|million|dozen)\b", re.I)


def base44_checks(story):
    problems = []
    beats = [str(b) for b in story.get("beats", [])]
    if not beats:
        return problems
    avg = sum(len(b.split()) for b in beats) / len(beats)
    for i, beat in enumerate(beats, 1):
        if len(beat.split()) < avg * 0.5:
            problems.append(f"beat {i} is far too short ({len(beat.split())} words)")
        if not ENDS_CLEANLY.search(beat.strip()):
            problems.append(f"beat {i} stops mid-sentence")
        if re.search(r"reddit|\baita\b", beat, re.I):
            problems.append(f"beat {i} mentions Reddit/AITA (these are original fiction)")
        if ASK.search(beat):
            problems.append(f"beat {i} asks viewers to like, comment, follow, share or subscribe")
        if "—" in beat:
            problems.append(f"beat {i} uses an em-dash (use full stops and commas)")
    closing = " ".join(re.split(r"(?<=[.!?…])\s+", beats[-1].strip())[-3:])
    if any(re.search(p, closing, re.I) for p in OPEN_ENDING):
        problems.append("the story ends open (a question, tease or sequel hook) instead of a real ending")
    # Beat 1 is a scene already underway: two quoted lines and a stake in numbers.
    first = beats[0]
    if first.count('"') < 4:
        problems.append("beat 1 needs at least two quoted lines (open inside the scene)")
    if not NUMBER.search(story.get("hook", "") + " " + first):
        problems.append("the hook / beat 1 never states the stake in numbers")
    text = text_of(story)
    lowered = text.lower()
    for phrase in CONFIG.get("banned_phrases", []):
        if phrase in lowered:
            problems.append(f"banned phrase '{phrase}'")
    for place in CONFIG.get("real_places", []):
        if re.search(rf"\b{re.escape(place)}\b", text + " " + story.get("title", "")):
            problems.append(f"names a real town or city ('{place}'): use an invented town")
    if not story.get("heartwarming"):
        twist_type = story.get("twist_type")
        if twist_type not in CONFIG.get("twist_types", {}):
            problems.append(f"'twist_type' must be one of {sorted(CONFIG.get('twist_types', {}))}")
    return problems


def _calc(expr):
    import ast
    import operator
    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}

    def walk(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            return ops[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -walk(node.operand)
        raise ValueError("only numbers and + - * / are allowed")
    return walk(ast.parse(expr.replace(",", ""), mode="eval").body)


def maths_problems(story):
    """Every figure in the story is listed in `maths` as a sum the checker works out itself:
    "11 * 1140 / 11 = 1140" must be exact; "8 * 1300 ~ 10400" may be within 2%."""
    problems = []
    sums = story.get("maths") or []
    if not sums:
        return ["missing 'maths' (list every count and money figure as a sum, e.g. \"387 + 140 = 527\")"]
    for line in sums:
        m = re.match(r"^(.+?)\s*(=|~)\s*([-\d.,]+)\s*(#.*)?$", str(line))
        if not m:
            problems.append(f"maths line not understood: '{line}'")
            continue
        try:
            got, want = _calc(m.group(1)), float(m.group(3).replace(",", ""))
        except Exception as error:
            problems.append(f"maths line '{line}': {error}")
            continue
        ok = abs(got - want) < 1e-6 if m.group(2) == "=" else abs(got - want) <= abs(want) * 0.02
        if not ok:
            problems.append(f"maths wrong: '{line}' (it works out to {round(got, 2)})")
    return problems


REVIEW_PASSES = ["Editor pass", "Story check", "Real-life & numbers"]


def review_problems(story):
    """The three proof reads (see vibe/REVIEW.md) must be written down and passed."""
    path = VIBE / "reviews" / f"{story.get('id')}.md"
    if not path.exists():
        return [f"no review file (vibe/reviews/{story.get('id')}.md with the three passes)"]
    text = path.read_text()
    return [f"review: '{name}: PASS' missing" for name in REVIEW_PASSES
            if not re.search(rf"^#+\s*{re.escape(name)}: PASS", text, re.M)]


def twist_repeats(stories, posted):
    """A twist type can't match the last 2 posted stories or another queued story."""
    recent = [p.get("twist_type") for p in sorted(posted, key=lambda p: p.get("posted_at") or "")[-2:]]
    out = {}
    for story in stories:
        t = story.get("twist_type")
        if story.get("heartwarming") or not t:
            continue
        clash = [o["id"] for o in stories if o is not story and o.get("twist_type") == t and not o.get("heartwarming")]
        if t in recent or clash:
            out[story.get("id")] = f"twist_type '{t}' repeats a recent post or another queued story {clash}"
    return out


def load(folder):
    out = []
    for path in sorted(folder.glob("*.json")):
        data = json.loads(path.read_text())
        data["_path"] = path
        out.append(data)
    return out


if __name__ == "__main__":
    queued, posted = load(VIBE / "queue"), load(VIBE / "posted")
    everything = queued + posted
    targets = [json.loads(Path(p).read_text()) for p in sys.argv[1:]] or queued
    repeats = twist_repeats(queued, posted)
    bad = 0
    for story in targets:
        problems = check(story, everything)
        if story.get("id") in repeats:
            problems.append(repeats[story["id"]])
        print(("OK   " if not problems else "FAIL ") + str(story.get("id")))
        for p in problems:
            print("     - " + p)
        bad += bool(problems)
    sys.exit(1 if bad else 0)
