"""ViralVibe reel renderer.

Asks the ViralVibe app for the next fully narrated story, renders it as a
1080x1920 MP4 with the same layout as the in-app reel (title card, caption
pages, follow card), and uploads it back to the app.

Environment:
  APP_URL       e.g. https://industrious-viral-story-snap.base44.app
  RENDER_KEY    the app's RENDER_KEY secret
  MAX_RENDERS   stories to render per run (default 2)
  FONT_DIR      folder holding Outfit.ttf and JetBrainsMono.ttf (default ./fonts)
"""

import random
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 30
END_CARD_SECONDS = 3.5
PRIMARY = (0, 255, 136)
MAX_UPLOAD_BYTES = 44 * 1024 * 1024  # the app accepts up to 60 MB

APP_URL = os.environ.get("APP_URL", "").rstrip("/")
RENDER_KEY = os.environ.get("RENDER_KEY", "")
MAX_RENDERS = int(os.environ.get("MAX_RENDERS", "2"))
FONT_DIR = Path(os.environ.get("FONT_DIR", Path(__file__).parent / "fonts"))


# ---------------------------------------------------------------------------
# Talking to the app
# ---------------------------------------------------------------------------

def api_headers():
    return {"x-render-key": RENDER_KEY}


def next_story():
    response = requests.get(f"{APP_URL}/api/render/next", headers=api_headers(), timeout=60)
    if response.status_code == 401:
        sys.exit("The app rejected the render key (401). Check the RENDER_KEY secret in GitHub and Base44 match.")
    response.raise_for_status()
    data = response.json()
    return None if data.get("none") else data


def upload_reel(story_id, path, episode=None, thumb=None):
    data = {"script_id": story_id}
    if episode is not None:  # Viral Studios: one video per episode of a series
        data["episode"] = str(episode)
    with open(path, "rb") as handle:
        files = {"file": ("reel.mp4", handle, "video/mp4")}
        thumb_handle = open(thumb, "rb") if thumb else None
        if thumb_handle:  # Viral Studios: the part's thumbnail
            files["thumb"] = ("thumb.jpg", thumb_handle, "image/jpeg")
        try:
            response = requests.post(
                f"{APP_URL}/api/render/complete",
                headers=api_headers(),
                data=data,
                files=files,
                timeout=600,
            )
        finally:
            if thumb_handle:
                thumb_handle.close()
    if not response.ok:
        raise RuntimeError(f"Upload failed ({response.status_code}): {response.text[:300]}")
    return response.json()


def download(url, dest, attempts=4):
    for attempt in range(1, attempts + 1):
        try:
            with requests.get(url, stream=True, timeout=120) as response:
                response.raise_for_status()
                with open(dest, "wb") as handle:
                    for chunk in response.iter_content(1 << 16):
                        handle.write(chunk)
            return dest
        except requests.RequestException as error:
            if attempt == attempts:
                raise RuntimeError(f"Could not download {url}: {error}") from error
            time.sleep(3 * attempt)

def fetch_voice(url, dest, text):
    """An audio link is downloaded; a "kokoro:<voice>" marker is spoken from the text
    with the free Kokoro voices (the same code The Zombie Files uses)."""
    if str(url or "").startswith("kokoro:"):
        from studio_render import kokoro_speech
        return kokoro_speech(url, text, dest)
    return download(url, dest)

# ---------------------------------------------------------------------------
# ffmpeg helpers
# ---------------------------------------------------------------------------

def run(args):
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"{args[0]} failed:\n{result.stderr[-1500:]}")
    return result.stdout


def to_wav(src, dest):
    run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-ar", "44100", "-ac", "2", str(dest)])
    return dest


def silence_wav(seconds, dest):
    run([
        "ffmpeg", "-y", "-v", "error", "-f", "lavfi",
        "-i", "anullsrc=r=44100:cl=stereo", "-t", f"{seconds:.3f}", str(dest),
    ])
    return dest


def duration_of(path):
    out = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nokey=1:noprint_wrappers=1", str(path),
    ])
    return float(out.strip())


# ---------------------------------------------------------------------------
# Drawing (mirrors src/lib/reel.js in the app)
# ---------------------------------------------------------------------------

def font(name, size, weight):
    face = ImageFont.truetype(str(FONT_DIR / name), size)
    face.set_variation_by_axes([weight])
    return face


class Fonts:
    def __init__(self):
        self.title = font("Outfit.ttf", 67, 800)
        self.caption = font("Outfit.ttf", 83, 800)
        self.end = font("Outfit.ttf", 76, 800)
        self.label = font("JetBrainsMono.ttf", 29, 500)
        self.footer_end = font("JetBrainsMono.ttf", 32, 500)


def wrap(draw, text, face, max_width):
    lines, line = [], ""
    for word in str(text or "").split():
        candidate = f"{line} {word}" if line else word
        if line and draw.textlength(candidate, font=face) > max_width:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines


def block_positions(lines, centre_y, line_height):
    top = centre_y - ((len(lines) - 1) * line_height) / 2
    return [(line, top + index * line_height) for index, line in enumerate(lines)]


def draw_shadowed_lines(frame, lines, face, centre_y, line_height):
    """White text with the reel's soft black glow (canvas shadowBlur 28, offsetY 2)."""
    placed = block_positions(lines, centre_y, line_height)
    shadow = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    for line, y in placed:
        shadow_draw.text((W / 2, y + 2), line, font=face, fill=(0, 0, 0, 217), anchor="mm")
    frame.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(14)))
    draw = ImageDraw.Draw(frame)
    for line, y in placed:
        draw.text((W / 2, y), line, font=face, fill=(255, 255, 255, 255), anchor="mm")


def draw_spaced(frame, text, face, y, fill, spacing):
    """A centred single line with letter spacing, like canvas letterSpacing."""
    draw = ImageDraw.Draw(frame)
    widths = [draw.textlength(char, font=face) for char in text]
    total = sum(widths) + spacing * len(text)
    x = W / 2 - total / 2
    for char, width in zip(text, widths):
        draw.text((x, y), char, font=face, fill=fill, anchor="lm")
        x += width + spacing


def build_base(backdrop_path, logo):
    """The picture with the reel's gradient and logo on top. With no picture
    (backdrop_path None) it is a transparent overlay for a moving background."""
    if backdrop_path is None:
        base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    else:
        plate = Image.open(backdrop_path).convert("RGBA")
        scale = max(W / plate.width, H / plate.height)
        size = (round(plate.width * scale), round(plate.height * scale))
        plate = plate.resize(size, Image.LANCZOS)
        base = Image.new("RGBA", (W, H), (11, 12, 16, 255))
        base.alpha_composite(plate, ((W - size[0]) // 2, (H - size[1]) // 2))

    # Vertical gradient: 0.9 at the top, 0.25 at 45%, 0.95 at the bottom.
    gradient = Image.new("RGBA", (1, H))
    for y in range(H):
        t = y / (H - 1)
        if t <= 0.45:
            alpha = 0.9 + (0.25 - 0.9) * (t / 0.45)
        else:
            alpha = 0.25 + (0.95 - 0.25) * ((t - 0.45) / 0.55)
        gradient.putpixel((0, y), (11, 12, 16, round(alpha * 255)))
    base.alpha_composite(gradient.resize((W, H)))

    if logo is not None:
        top_logo = logo.resize((203, 203), Image.LANCZOS)
        base.alpha_composite(top_logo, ((W - 203) // 2, 60))
    return base


def title_frame(base, fonts, story):
    frame = base.copy()
    draw = ImageDraw.Draw(frame)
    lines = wrap(draw, str(story.get("title") or "").upper(), fonts.title, 880)
    draw_shadowed_lines(frame, lines, fonts.title, 960, 79)
    # Label and footer sit a fixed gap from the title block (the app's positions
    # for a 3-line title), so a long title never runs over them.
    placed = block_positions(lines or [""], 960, 79)
    label = str(story.get("trope_label") or "STORY").upper()
    draw_spaced(frame, label, fonts.label, placed[0][1] - 81, PRIMARY + (255,), 5)
    draw_spaced(frame, brand_of(story), fonts.label, placed[-1][1] + 91, (255, 255, 255, 115), 5)
    return frame


def caption_frame(base, fonts, text):
    frame = base.copy()
    draw = ImageDraw.Draw(frame)
    lines = wrap(draw, str(text or "").upper(), fonts.caption, 900)
    draw_shadowed_lines(frame, lines, fonts.caption, 990, 93)
    return frame


def brand_of(story):
    return str(story.get("brand") or "VIRAL VIBE STORIES").upper()


def end_frame(base, fonts, logo, story=None):
    story = story or {}
    frame = base.copy()
    if logo is not None:
        big = logo.resize((254, 254), Image.LANCZOS)
        glow = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        silhouette = Image.new("RGBA", big.size, (0, 0, 0, 217))
        glow.paste(silhouette, ((W - 254) // 2, 702), big.split()[3])
        frame.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14)))
        frame.alpha_composite(big, ((W - 254) // 2, 700))
    draw = ImageDraw.Draw(frame)
    lines = wrap(draw, story.get("end_text") or "Thanks for watching", fonts.end, 880)
    draw_shadowed_lines(frame, lines, fonts.end, 1090, 88)
    # Vibe Stories keeps its fixed footer position; a longer studio closing line
    # pushes the footer down so they never overlap.
    footer_y = 1230
    if story.get("end_text"):
        footer_y = max(1230, block_positions(lines or [""], 1090, 88)[-1][1] + 140)
    draw_spaced(frame, brand_of(story), fonts.footer_end, footer_y, (255, 255, 255, 153), 6)
    return frame


# ---------------------------------------------------------------------------
# Moving background (Viral Studios only)
# ---------------------------------------------------------------------------

# A moving "camera" on each picture. Instead of one slow zoom across a whole scene
# (which reads as a still on a phone), the camera travels between framings every
# few seconds: a wide view, then a push in on one part of the picture, then a
# drift across to another part, and so on. Each leg starts exactly where the last
# one ended, so the motion is continuous with no cuts, and eases in and out.
LEG_SECONDS = 6.5
WIDE = 1.06


def camera_path(index, seconds, start_zoom=WIDE):
    """Framings (zoom, centre x, centre y) the camera visits on one picture."""
    rng = random.Random(index * 7919 + 17)
    legs = max(1, round(seconds / LEG_SECONDS))
    points = [(start_zoom, 0.5, 0.5)]
    for leg in range(legs):
        if leg % 2 == 0:
            zoom = rng.uniform(1.30, 1.45)  # push in on a part of the picture
        else:
            zoom = rng.uniform(1.12, 1.22)  # ease back out a little
        span = 0.5 - 0.5 / zoom
        cx = 0.5 + rng.uniform(-span, span) * 0.9
        cy = 0.5 + rng.uniform(-span, span) * 0.9
        points.append((zoom, cx, cy))
    return points


def leg_filter(a, b, frames):
    """ffmpeg zoompan for one leg, eased (smoothstep) from framing a to b."""
    n = max(1, frames - 1)
    t = f"(3*pow(on/{n},2)-2*pow(on/{n},3))"
    z = f"({a[0]:.4f}+({b[0] - a[0]:.4f})*{t})"
    cx = f"({a[1]:.4f}+({b[1] - a[1]:.4f})*{t})"
    cy = f"({a[2]:.4f}+({b[2] - a[2]:.4f})*{t})"
    x = f"max(0,min(iw-iw/zoom,{cx}*iw-iw/zoom/2))"
    y = f"max(0,min(ih-ih/zoom,{cy}*ih-ih/zoom/2))"
    return f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={W}x{H}:fps={FPS}"


def moving_background(plates, work):
    """One clip per picture, each exactly as long as its stretch of narration
    (snapped to the frame grid), joined into a single background video."""
    clips = []
    # A plate may carry a 4th value: the zoom its camera move starts at (1.0 for a picture
    # continuing straight on from a clip's last frame, so nothing jumps). Default WIDE.
    for index, (image, start, end, *extra) in enumerate(plates):
        frames = round(end * FPS) - round(start * FPS)
        if frames <= 0:
            continue
        points = camera_path(index, frames / FPS, extra[0] if extra else WIDE)
        legs = len(points) - 1
        # Share the frames between the legs; the last leg takes the remainder.
        counts = [frames // legs] * legs
        counts[-1] += frames - sum(counts)
        prepared = work / f"plate_scaled{index:03d}.png"
        run([
            "ffmpeg", "-y", "-v", "error", "-i", str(image), "-vf",
            f"scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2}",
            "-frames:v", "1", str(prepared),
        ])
        for leg in range(legs):
            if counts[leg] <= 0:
                continue
            clip = work / f"bg{index:03d}_{leg:02d}.mp4"
            run([
                "ffmpeg", "-y", "-v", "error", "-i", str(prepared),
                "-vf", leg_filter(points[leg], points[leg + 1], counts[leg]) + ",format=yuv420p",
                "-frames:v", str(counts[leg]),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-r", str(FPS),
                str(clip),
            ])
            clips.append(clip)
    (work / "bg.txt").write_text("".join(f"file '{clip.name}'\n" for clip in clips))
    background = work / "background.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(work / "bg.txt"), "-c", "copy", str(background)])
    return background


# ---------------------------------------------------------------------------
# Rendering one story
# ---------------------------------------------------------------------------

def render_story(story, work):
    fonts = Fonts()
    backdrop = download(story["backdrop_url"], work / "backdrop.img")
    # A studio may have no logo yet: the cards are then drawn without one.
    logo = (
        Image.open(download(story["logo_url"], work / "logo.img")).convert("RGBA")
        if story.get("logo_url")
        else None
    )
    # Motion (Viral Studios): the picture moves underneath while the gradient, logo
    # and captions stay put, so frames are drawn on a transparent overlay instead.
    motion = bool(story.get("motion"))
    base = build_base(None if motion else backdrop, logo)

    # Narration: title, every beat, then silence under the follow card.
    audio_parts = []
    title_wav = to_wav(fetch_voice(story["title_audio_url"], work / "title.mp3", story.get("title_text") or story.get("title")), work / "title.wav")
    audio_parts.append(title_wav)

    beats = []
    # One entry per spoken line: a whole beat for older stories, or each speaker's
    # line in its own voice for stories with a cast.
    for index, beat in enumerate(story.get("beats") or []):
        mp3 = fetch_voice(beat["audio_url"], work / f"line{index:03d}.mp3", beat.get("text") or " ".join(page.get("text", "") for page in beat.get("pages") or []))
        wav = to_wav(mp3, work / f"line{index:03d}.wav")
        audio_parts.append(wav)
        beats.append((beat, duration_of(wav)))
    # The end card: silent, or with the episode's spoken closing line under it.
    end_seconds = END_CARD_SECONDS
    if story.get("outro_audio_url"):
        outro_wav = to_wav(download(story["outro_audio_url"], work / "outro.mp3"), work / "outro.wav")
        audio_parts.append(outro_wav)
        audio_parts.append(silence_wav(0.8, work / "end.wav"))
        end_seconds = duration_of(outro_wav) + 0.8
    else:
        audio_parts.append(silence_wav(END_CARD_SECONDS, work / "end.wav"))

    # Frames, each with the time span it covers on the narration timeline.
    spans = []  # (png path, start seconds, end seconds)
    clock = 0.0

    title_seconds = duration_of(title_wav)
    path = work / "f_title.png"
    title = title_frame(base, fonts, story)
    (title if motion else title.convert("RGB")).save(path, optimize=False)
    # The title card also goes to the app as the video's cover and Story picture.
    title.convert("RGB").save(work / "thumb.jpg", quality=90)
    spans.append((path, clock, clock + title_seconds))
    # The picture under each stretch of the video, for the moving background.
    plates = [(backdrop, clock, clock + title_seconds)]
    clock += title_seconds

    # Each line plays over its beat's own still when it has one; every line of a
    # beat shares that still. Stills are fetched once each.
    stills = {}

    plate_paths = {}

    def plate_for(url):
        """The raw picture for a beat (motion mode), falling back to the backdrop."""
        if not url:
            return backdrop
        if url not in plate_paths:
            try:
                plate_paths[url] = download(url, work / f"plate{len(plate_paths)}.img")
            except Exception as error:
                print(f"  still unavailable, using backdrop: {error}")
                plate_paths[url] = backdrop
        return plate_paths[url]

    def base_for(url):
        if not url or motion:
            return base
        if url not in stills:
            try:
                image = download(url, work / f"still{len(stills)}.img")
                stills[url] = build_base(image, logo)
            except Exception as error:  # a missing still falls back to the backdrop
                print(f"  still unavailable, using backdrop: {error}")
                stills[url] = base
        return stills[url]

    for index, (beat, seconds) in enumerate(beats):
        pages = beat.get("pages") or [{"text": "", "start": 0, "end": 1}]
        beat_base = base_for(beat.get("image_url") or "")
        for page_index, page in enumerate(pages):
            path = work / f"f_{index:03d}_{page_index:03d}.png"
            caption = caption_frame(beat_base, fonts, page.get("text"))
            (caption if motion else caption.convert("RGB")).save(path, optimize=False)
            start = clock + seconds * float(page.get("start", 0))
            end = clock + seconds * float(page.get("end", 1))
            if page_index == len(pages) - 1:
                end = clock + seconds
            spans.append((path, start, end))
        if motion:
            plates.append((plate_for(beat.get("image_url") or ""), clock, clock + seconds))
        clock += seconds

    path = work / "f_end.png"
    end = end_frame(base, fonts, logo, story)
    (end if motion else end.convert("RGB")).save(path, optimize=False)
    spans.append((path, clock, clock + end_seconds))
    plates.append((backdrop, clock, clock + end_seconds))
    total = clock + end_seconds

    # Snap every boundary to the frame grid so the picture never drifts from the voice.
    lines = []
    for path, start, end in spans:
        frames = round(end * FPS) - round(start * FPS)
        if frames <= 0:
            continue
        lines.append(f"file '{path.name}'\nduration {frames / FPS:.6f}")
    lines.append(f"file '{spans[-1][0].name}'")
    (work / "frames.txt").write_text("\n".join(lines) + "\n")
    (work / "audio.txt").write_text("".join(f"file '{p.name}'\n" for p in audio_parts))

    run([
        "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
        "-i", str(work / "audio.txt"), "-c:a", "pcm_s16le", str(work / "narration.wav"),
    ])

    output = work / "reel.mp4"
    if motion:
        background = moving_background(plates, work)
        for crf in (23, 28, 33):
            run([
                "ffmpeg", "-y", "-v", "error",
                "-i", str(background),
                "-f", "concat", "-safe", "0", "-i", str(work / "frames.txt"),
                "-i", str(work / "narration.wav"),
                "-filter_complex",
                f"[1:v]fps={FPS},format=rgba[ov];[0:v][ov]overlay=0:0:format=auto,format=yuv420p[v]",
                "-map", "[v]", "-map", "2:a",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
                "-c:a", "aac", "-b:a", "128k",
                "-t", f"{total:.3f}", "-movflags", "+faststart",
                str(output),
            ])
            size = output.stat().st_size
            print(f"  encoded at crf {crf}: {size / 1048576:.1f} MB, {total:.1f}s")
            if size <= MAX_UPLOAD_BYTES:
                return output
        raise RuntimeError("The reel is still over 55 MB at the lowest quality setting.")

    for crf in (23, 28, 33):
        run([
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0", "-i", str(work / "frames.txt"),
            "-i", str(work / "narration.wav"),
            "-map", "0:v", "-map", "1:a",
            "-vf", f"fps={FPS},format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-crf", str(crf),
            "-c:a", "aac", "-b:a", "128k",
            "-t", f"{total:.3f}", "-movflags", "+faststart",
            str(output),
        ])
        size = output.stat().st_size
        print(f"  encoded at crf {crf}: {size / 1048576:.1f} MB, {total:.1f}s")
        if size <= MAX_UPLOAD_BYTES:
            return output
    raise RuntimeError("The reel is still over 55 MB at the lowest quality setting.")


def main():
    if not APP_URL or not RENDER_KEY:
        sys.exit("APP_URL and RENDER_KEY must be set.")
    for name in ("Outfit.ttf", "JetBrainsMono.ttf"):
        if not (FONT_DIR / name).exists():
            sys.exit(f"Missing font {FONT_DIR / name}")

    rendered = 0
    while rendered < MAX_RENDERS:
        story = next_story()
        if not story:
            print("Nothing waiting to render.")
            break
        print(f"Rendering: {story['title']} ({story['id']})")
        work = Path(tempfile.mkdtemp(prefix="reel-"))
        try:
            if story.get("motion"):  # Viral Studios episodes have their own renderer
                from studio_render import render_studio
                video, thumb = render_studio(story, work)
            else:  # Viral Vibe Stories: title card as the cover
                video = render_story(story, work)
                thumb = work / "thumb.jpg"
                thumb = thumb if thumb.exists() else None
            result = upload_reel(story["id"], video, story.get("episode"), thumb)
            print(f"  uploaded: {result.get('reel_url')}")
            rendered += 1
        finally:
            shutil.rmtree(work, ignore_errors=True)

    print(f"Done. Rendered {rendered} reel(s).")


if __name__ == "__main__":
    main()
