"""Viral Vibe Stories without Base44.

Stories are JSON files in vibe/queue/ (written by Claude in chat). This script picks
the next one by the genre rules, narrates it with the free Kokoro voices, renders it
with render.py's layout, and posts it to the Facebook Page with its cover, a 45-second
video Story and the Page's own comment. Posted stories move to vibe/posted/.

Modes (env MODE):
  preview   render only, save to out/ (no Facebook, nothing moved)
  post      post if a slot is due (scheduled runs), or now if FORCE=1

Environment:
  FB_PAGE_TOKEN   never-expiring Page token from Tyler's own Meta app (post mode only)
  STORY_ID        optional: use this queued story instead of picking one
  FORCE           "1": post now even if no slot is due
"""

import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

import render

sys.path.insert(0, str(Path(__file__).parent / "vibe"))
import story_check  # noqa: E402

ROOT = Path(__file__).parent
VIBE = ROOT / "vibe"
QUEUE, POSTED, FAILED = VIBE / "queue", VIBE / "posted", VIBE / "failed"
CONFIG = json.loads((VIBE / "config.json").read_text())
TZ = ZoneInfo(CONFIG["timezone"])
GRAPH = "https://graph.facebook.com/v25.0"
GRAPH_VIDEO = "https://graph-video.facebook.com/v25.0"

MODE = os.environ.get("MODE", "preview")
TOKEN = os.environ.get("FB_PAGE_TOKEN", "").strip()
STORY_ID = os.environ.get("STORY_ID", "").strip()
FORCE = os.environ.get("FORCE", "") == "1"
# A run starts a little before a slot so the render is finished in time.
LEAD = timedelta(minutes=int(os.environ.get("LEAD_MINUTES", "20")))


# ---------------------------------------------------------------------------
# Queue and genre rules
# ---------------------------------------------------------------------------

def load(folder):
    items = []
    for path in sorted(folder.glob("*.json")):
        data = json.loads(path.read_text())
        data["_path"] = path
        items.append(data)
    return items


def posted_at(story):
    value = story.get("posted_at")
    return datetime.fromisoformat(value) if value else None


def pick_story(queue, posted):
    """post_asap first; never the genre of the last post; a genre not posted for
    3+ days goes ahead; otherwise random."""
    if STORY_ID:
        found = [s for s in queue if s.get("id") == STORY_ID or s["_path"].stem == STORY_ID]
        if not found:
            sys.exit(f"No queued story with id {STORY_ID}")
        return found[0]
    if not queue:
        return None
    history = sorted((s for s in posted if posted_at(s)), key=posted_at)
    last_genre = history[-1].get("genre") if history else None
    last_seen = {}
    for story in history:
        last_seen[story.get("genre")] = posted_at(story)
    now = datetime.now(TZ)

    # Variety: never the same genre twice in a row, and (where the queue allows)
    # never the same story shape twice in a row either.
    last_shape = history[-1].get("shape") if history else None
    candidates = [s for s in queue if s.get("genre") != last_genre] or queue
    candidates = [s for s in candidates if s.get("shape") != last_shape] or candidates
    asap = [s for s in candidates if s.get("post_asap")]
    if asap:
        return asap[0]
    random.shuffle(candidates)
    overdue = [s for s in candidates
               if not last_seen.get(s.get("genre")) or now - last_seen[s.get("genre")] > timedelta(days=3)]
    return (overdue or candidates)[0]


def pick_voice(story, posted):
    """One narrator per story. The voice always matches the narrator's gender
    (story_check.py refuses a mismatch); otherwise avoid repeating the last voice."""
    if story.get("voice"):
        return story["voice"]
    history = sorted((s for s in posted if posted_at(s) and s.get("voice")), key=posted_at)
    last = history[-1]["voice"] if history else ""
    gender = story.get("narrator")
    if gender not in ("male", "female"):
        gender = "female" if last.startswith("am_") else "male"
    pool = [v for v in CONFIG["voices"][gender] if v != last] or CONFIG["voices"][gender]
    return random.choice(pool)


def pick_backdrop(story, posted):
    if story.get("backdrop"):
        return story["backdrop"]
    recent = [s.get("backdrop_used") for s in sorted(posted, key=lambda s: posted_at(s) or datetime.min.replace(tzinfo=TZ))[-8:]]
    choices = [url for url in CONFIG["backdrops"] if url not in recent] or CONFIG["backdrops"]
    return random.choice(choices)


def slot_due(posted):
    """True when today's posts are fewer than the slots reached (with the lead time)."""
    now = datetime.now(TZ)
    soon = now + LEAD
    today = [s for s in posted if posted_at(s) and posted_at(s).astimezone(TZ).date() == now.date()]
    reached = [s for s in CONFIG["slots"] if soon.strftime("%H:%M") >= s]
    if len(today) >= len(reached):
        return None
    last = max((posted_at(s) for s in today), default=None)
    if last and now - last < timedelta(minutes=50):
        return None  # catching up: never two posts back to back
    slot = reached[len(today)]
    hour, minute = map(int, slot.split(":"))
    return now.replace(hour=hour, minute=minute, second=0, microsecond=0)


# ---------------------------------------------------------------------------
# Narration and captions
# ---------------------------------------------------------------------------

def caption_pages(text, max_words=5, max_chars=30):
    """Short caption pages; a page ends at a sentence or clause break when it can."""
    pages, current = [], []
    for word in str(text).split():
        current.append(word)
        joined = " ".join(current)
        if len(current) >= max_words or len(joined) >= max_chars or re.search(r"[.!?]['\"]?$", word):
            pages.append(joined)
            current = []
        elif re.search(r"[,;:]$", word) and len(current) >= 3:
            pages.append(joined)
            current = []
    if current:
        pages.append(" ".join(current))
    return [{"text": page} for page in pages]


def narrate(text, voice, dest):
    import studio_render
    wav = studio_render.kokoro_speech(f"kokoro:{voice}", text, dest)
    seconds = render.duration_of(wav)
    return wav, seconds, studio_render.WORD_TIMES.get(str(wav)) or []


def timed_pages(text, words, seconds):
    import studio_render
    pages = caption_pages(text)
    spans = studio_render.page_times(pages, words, seconds)
    if not spans:  # no word timings: share the time by letters
        total = sum(len(p["text"]) for p in pages) or 1
        spans, used = [], 0
        for page in pages:
            start = seconds * used / total
            used += len(page["text"])
            spans.append((start, seconds * used / total))
    for page, (start, end) in zip(pages, spans):
        page["start"] = max(0.0, start / seconds)
        page["end"] = min(1.0, end / seconds)
    return pages


def build_payload(story, voice, backdrop, logo_url, work):
    segments = [story["hook"]] + list(story["beats"])
    title_wav, _, _ = narrate(story["title"], voice, work / "title")
    beats = []
    for index, text in enumerate(segments):
        wav, seconds, words = narrate(text, voice, work / f"beat{index:03d}")
        beats.append({"audio_url": f"file:{wav}", "text": text, "pages": timed_pages(text, words, seconds)})
        print(f"  narrated part {index + 1}/{len(segments)} ({seconds:.0f}s)")
    return {
        "id": story["id"],
        "title": story["title"],
        "trope_label": story.get("trope_label") or "STORY",
        "brand": CONFIG["brand"],
        "backdrop_url": backdrop,
        "logo_url": logo_url,
        "title_audio_url": f"file:{title_wav}",
        "title_text": story["title"],
        "beats": beats,
    }


_original_fetch = render.fetch_voice


def fetch_voice(url, dest, text):
    if str(url or "").startswith("file:"):
        return Path(url[5:])
    return _original_fetch(url, dest, text)


render.fetch_voice = fetch_voice

_original_download = render.download


def download(url, dest, attempts=4):
    """Local files (the logo in vibe/logo.png) are used as they are."""
    if str(url or "").startswith("file:"):
        return Path(url[5:])
    return _original_download(url, dest, attempts)


render.download = download


# ---------------------------------------------------------------------------
# Facebook
# ---------------------------------------------------------------------------

def fb(response, what):
    payload = response.json() if response.content else {}
    if not response.ok or (isinstance(payload, dict) and payload.get("error")):
        message = (payload.get("error") or {}).get("message") if isinstance(payload, dict) else ""
        raise RuntimeError(f"{what}: {message or response.status_code}")
    return payload


def page_info():
    data = fb(requests.get(f"{GRAPH}/me", params={"fields": "id,name", "access_token": TOKEN}, timeout=60), "Page lookup")
    return data["id"], data.get("name", "")


def page_logo(page_id):
    try:
        data = fb(requests.get(f"{GRAPH}/{page_id}/picture",
                               params={"type": "large", "redirect": "false", "access_token": TOKEN}, timeout=60),
                  "Page picture")
        return data.get("data", {}).get("url") or ""
    except Exception as error:
        print(f"  no Page picture: {error}")
        return ""


def post_video(page_id, path, description, title):
    with open(path, "rb") as handle:
        data = fb(requests.post(f"{GRAPH_VIDEO}/{page_id}/videos",
                                data={"description": description, "title": title, "access_token": TOKEN},
                                files={"source": ("reel.mp4", handle, "video/mp4")}, timeout=900),
                  "Video upload")
    return data["id"]


def set_cover(video_id, thumb):
    for attempt in range(4):
        try:
            with open(thumb, "rb") as handle:
                fb(requests.post(f"{GRAPH}/{video_id}/thumbnails",
                                 data={"is_preferred": "true", "access_token": TOKEN},
                                 files={"source": ("cover.jpg", handle, "image/jpeg")}, timeout=120), "Cover")
            return "Cover set"
        except Exception as error:
            last = error
            time.sleep(30)  # Facebook may still be processing the video
    return f"Cover failed: {last}"


def video_story(page_id, clip):
    started = fb(requests.post(f"{GRAPH}/{page_id}/video_stories",
                               data={"upload_phase": "start", "access_token": TOKEN}, timeout=60), "Story start")
    upload_url = started.get("upload_url") or f"https://rupload.facebook.com/video-upload/v25.0/{started['video_id']}"
    size = clip.stat().st_size
    with open(clip, "rb") as handle:
        fb(requests.post(upload_url, headers={"Authorization": f"OAuth {TOKEN}", "offset": "0", "file_size": str(size)},
                         data=handle, timeout=300), "Story upload")
    fb(requests.post(f"{GRAPH}/{page_id}/video_stories",
                     data={"upload_phase": "finish", "video_id": started["video_id"], "access_token": TOKEN},
                     timeout=120), "Story finish")


def photo_story(page_id, thumb):
    with open(thumb, "rb") as handle:
        photo = fb(requests.post(f"{GRAPH}/{page_id}/photos", data={"published": "false", "access_token": TOKEN},
                                 files={"source": ("story.jpg", handle, "image/jpeg")}, timeout=120), "Story picture")
    fb(requests.post(f"{GRAPH}/{page_id}/photo_stories", data={"photo_id": photo["id"], "access_token": TOKEN},
                     timeout=60), "Picture story")


def label_ai(video_id):
    """Facebook's own "AI info" label (not the hashtag). Graph API v27 lets a Page post's
    AI self-disclosure be set with is_ai_generated on POST /{post-id}. The video's feed
    post may take a moment to exist after upload, so this retries."""
    v27 = "https://graph.facebook.com/v27.0"
    errors = []
    for attempt in range(4):
        errors = []
        targets = []
        try:
            data = fb(requests.get(f"{v27}/{video_id}", params={"fields": "post_id", "access_token": TOKEN},
                                   timeout=60), "Post lookup")
            if data.get("post_id"):
                targets.append(data["post_id"])
        except Exception as error:
            errors.append(str(error))
        try:
            page_id, _ = page_info()
            targets.append(f"{page_id}_{video_id}")
        except Exception as error:
            errors.append(str(error))
        # 1) is_ai_generated on the Page post, trying both id forms Facebook uses.
        for target in dict.fromkeys(targets):
            try:
                fb(requests.post(f"{v27}/{target}", data={"is_ai_generated": "true", "access_token": TOKEN},
                                 timeout=60), f"AI label on {target}")
                return f"AI label set on post {target}"
            except Exception as error:
                errors.append(str(error))
        # 2) The video's own label field.
        try:
            fb(requests.post(f"{v27}/{video_id}", data={"video_labels": json.dumps(["LABELED_AI_GENERATED"]),
                                                         "access_token": TOKEN}, timeout=60), "AI label on video")
            return "AI label set on video"
        except Exception as error:
            errors.append(str(error))
        time.sleep(20)
    return "AI label failed: " + " | ".join(errors)


def comment(video_id, message):
    fb(requests.post(f"{GRAPH}/{video_id}/comments", data={"message": message, "access_token": TOKEN}, timeout=60),
       "Comment")


def cut_opening(video, dest, seconds):
    render.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-t", str(seconds),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-c:a", "aac", "-b:a", "128k",
                "-movflags", "+faststart", str(dest)])
    return dest


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    for folder in (QUEUE, POSTED, FAILED):
        folder.mkdir(parents=True, exist_ok=True)
    queue, posted = load(QUEUE), load(POSTED)
    print(f"Queue: {len(queue)} stories. Posted: {len(posted)}.")
    passed = []
    for item in queue:
        problems = story_check.check(item, queue + posted)
        if problems:
            print(f"Skipping {item.get('id')} (story check failed): " + "; ".join(problems))
        else:
            passed.append(item)
    queue = passed

    slot = None
    if MODE == "post":
        if not TOKEN:
            sys.exit("FB_PAGE_TOKEN is not set.")
        if not FORCE:
            slot = slot_due(posted)
            if not slot:
                print("No slot due. Nothing to do.")
                return
            # Optional "not_before" (UK date and time): hold a story back until then.
            queue = [s for s in queue if not s.get("not_before")
                     or datetime.fromisoformat(s["not_before"]).replace(tzinfo=TZ) <= datetime.now(TZ)]
            print(f"Slot due: {slot:%H:%M}")

    story = pick_story(queue, posted)
    if not story:
        print("The queue is empty. Nothing to post.")
        return
    voice, backdrop = pick_voice(story, posted), pick_backdrop(story, posted)
    print(f"Story: {story['title']} ({story.get('genre')}) voice {voice}")

    page_id = None
    logo_url = ""
    logo_file = VIBE / "logo.png"
    if MODE == "post":
        page_id, page_name = page_info()
        print(f"Page: {page_name}")
    if not logo_file.exists() and TOKEN:
        try:
            pid = page_id or page_info()[0]
            logo_url = page_logo(pid)
        except Exception as error:
            print(f"  no logo: {error}")

    work = Path(tempfile.mkdtemp(prefix="vibe-"))
    try:
        payload = build_payload(story, voice, backdrop, logo_url, work)
        if logo_file.exists():
            payload["logo_url"] = f"file:{logo_file}"
        video = render.render_story(payload, work)
        thumb = work / "thumb.jpg"
        opening = cut_opening(video, work / "opening.mp4", CONFIG["story_opening_seconds"])
    except Exception as error:
        if MODE == "post":
            move(story, FAILED, {"error": str(error)[:500], "failed_at": datetime.now(TZ).isoformat()})
        raise

    if MODE != "post":
        out = ROOT / "out"
        out.mkdir(exist_ok=True)
        shutil.copy(video, out / f"{story['id']}.mp4")
        shutil.copy(opening, out / f"{story['id']}-story.mp4")
        shutil.copy(thumb, out / f"{story['id']}-cover.jpg")
        print(f"Preview saved: out/{story['id']}.mp4 ({video.stat().st_size / 1048576:.1f} MB)")
        return

    if slot:
        wait = (slot - datetime.now(TZ)).total_seconds()
        if wait > 0:
            print(f"Rendered early; waiting {wait / 60:.0f} min for {slot:%H:%M}.")
            time.sleep(wait)

    description = f"{story['title']}\n\n" + " ".join(CONFIG["hashtags"])
    video_id = post_video(page_id, video, description, story["title"])
    print(f"Posted video {video_id}")
    # From here on the video is live: nothing below may stop the story being recorded.
    notes = [label_ai(video_id), set_cover(video_id, thumb)]
    try:
        video_story(page_id, opening)
        notes.append("Video story posted")
    except Exception as error:
        notes.append(f"Video story failed: {error}")
        try:
            photo_story(page_id, thumb)
            notes.append("Picture story posted")
        except Exception as error2:
            notes.append(f"Picture story failed: {error2}")
    if story.get("caption"):
        try:
            comment(video_id, story["caption"])
            notes.append("Comment posted")
        except Exception as error:
            notes.append(f"Comment failed: {error}")
    print(" | ".join(notes))
    move(story, POSTED, {
        "posted_at": datetime.now(TZ).isoformat(),
        "facebook_video_id": video_id,
        "voice": voice,
        "backdrop_used": backdrop,
        "engagement": " | ".join(notes),
    })


def move(story, folder, extra):
    source = story.pop("_path")
    story.update(extra)
    (folder / source.name).write_text(json.dumps(story, indent=2, ensure_ascii=False) + "\n")
    source.unlink()


if __name__ == "__main__":
    main()
