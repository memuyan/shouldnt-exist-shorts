"""
Generates vertical visual clips for the Short.

Order of preference:
  1. Pexels stock video (if PEXELS_API_KEY is set).
  2. Gemini image generation + Ken Burns motion clip (if GEMINI_API_KEY set).
  3. Local procedural gradient fallback (always available).

Each path returns 9:16 1080x1920 clips the assembler can concat.
"""

import json
import math
import os
import random
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PEXELS_SEARCH_URL = "https://api.pexels.com/videos/search"
GEMINI_IMAGE_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "{model}:generateContent"
)
GEMINI_IMAGE_MODELS = (
    "gemini-3.1-flash-image",
    "gemini-3.1-flash-lite-image",
    "gemini-2.5-flash-image",
)
USER_AGENT = "yt-automation/1.0"


# -----------------------------------------------------------------------------
# Pexels (legacy path - kept for anyone who still has a key)
# -----------------------------------------------------------------------------

def _pexels_fetch(keywords: list, out_dir: str, clips_needed: int, api_key: str) -> list:
    saved = []
    kw_index = 0

    def _get(url: str) -> dict:
        req = urllib.request.Request(url, headers={
            "Authorization": api_key,
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        })
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _download(url: str, dest: str):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=60) as resp, open(dest, "wb") as f:
            f.write(resp.read())

    while len(saved) < clips_needed and kw_index < len(keywords) * 3:
        keyword = keywords[kw_index % len(keywords)]
        kw_index += 1
        url = (
            f"{PEXELS_SEARCH_URL}?query={urllib.parse.quote(keyword)}"
            f"&orientation=portrait&per_page=5"
        )
        try:
            data = _get(url)
        except Exception as e:
            print(f"Pexels search failed for '{keyword}': {e}")
            continue
        for video in data.get("videos", []):
            files = sorted(video.get("video_files", []),
                           key=lambda f: f.get("width") or 0)
            cand = next((f for f in files if (f.get("width") or 0) >= 720), None)
            if not cand:
                continue
            dest = os.path.join(out_dir, f"clip_{len(saved)}.mp4")
            try:
                _download(cand["link"], dest)
                saved.append(dest)
            except Exception as e:
                print(f"Download failed: {e}")
            if len(saved) >= clips_needed:
                break
    return saved


# -----------------------------------------------------------------------------
# Gemini image generation + Ken Burns
# -----------------------------------------------------------------------------

def _gemini_image(prompt: str, dest_png: str, api_key: str, max_retries: int = 4) -> bool:
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {"aspectRatio": "9:16"},
        },
    }
    data = json.dumps(body).encode("utf-8")
    for model in GEMINI_IMAGE_MODELS:
        url = GEMINI_IMAGE_URL.format(model=model)
        for attempt in range(max_retries):
            req = urllib.request.Request(
                url, data=data, method="POST",
                headers={
                    "x-goog-api-key": api_key,
                    "Content-Type": "application/json",
                    "User-Agent": USER_AGENT,
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=120) as resp:
                    out = json.loads(resp.read().decode("utf-8"))
                b64 = (out["candidates"][0]["content"]["parts"][0]
                       ["inlineData"]["data"])
                import base64
                Path(dest_png).write_bytes(base64.b64decode(b64))
                return True
            except urllib.error.HTTPError as exc:
                if exc.code == 429:
                    wait = 30 + 10 * attempt
                    print(f"  429 {model} attempt {attempt+1}, waiting {wait}s")
                    time.sleep(wait)
                    continue
                print(f"  HTTP {exc.code} on {model}: {exc.read()[:200]!r}")
                break
            except Exception as e:
                print(f"  exception on {model}: {e}")
                break
    return False


def _ken_burns(image_png: str, dest_mp4: str, duration: float, seed: int):
    """Render a 9:16 Ken Burns zoom/pan from a still image."""
    rng = random.Random(seed)
    z_start = rng.uniform(1.0, 1.08)
    z_end = rng.uniform(1.12, 1.25)
    dx = rng.uniform(-0.08, 0.08)
    dy = rng.uniform(-0.05, 0.05)
    fps = 30
    frames = int(duration * fps)

    # zoompan filter: pan + zoom over N frames
    zoom_expr = (
        f"min({z_start}+(({z_end}-{z_start})/{frames})*on,{z_end})"
    )
    x_expr = f"iw/2-(iw/zoom/2)+{dx}*iw*on/{frames}"
    y_expr = f"ih/2-(ih/zoom/2)+{dy}*ih*on/{frames}"
    vf = (
        f"scale=3240:5760:force_original_aspect_ratio=increase,"
        f"zoompan=z='{zoom_expr}':x='{x_expr}':y='{y_expr}':"
        f"d={frames}:s=1080x1920:fps={fps}"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-loop", "1", "-i", image_png, "-vf", vf,
         "-t", f"{duration:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-r", str(fps), "-preset", "veryfast", dest_mp4],
        check=True, capture_output=True,
    )


# -----------------------------------------------------------------------------
# Procedural fallback
# -----------------------------------------------------------------------------

def _procedural_clip(dest_mp4: str, duration: float, seed: int):
    rng = random.Random(seed)
    hue = rng.randint(200, 320)
    speed = rng.uniform(0.3, 0.6)
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i",
         f"gradients=s=1080x1920:duration={duration:.2f}:speed={speed:.2f}:"
         f"c0=0x0a0520:c1=0x1a0540:c2=0x2a1060:c3=0x0a0520:nb_colors=4",
         "-vf",
         f"hue=h='{hue}+10*sin(t/4)',vignette=PI/4,format=yuv420p",
         "-t", f"{duration:.2f}", "-r", "30",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
         dest_mp4],
        check=True, capture_output=True,
    )


# -----------------------------------------------------------------------------
# Public API - called by run_daily.py
# -----------------------------------------------------------------------------

def fetch_clips(keywords: list, out_dir: str, clips_needed: int = 4) -> list:
    os.makedirs(out_dir, exist_ok=True)

    # 1. Pexels path (still supported if someone has a key)
    pexels_key = os.environ.get("PEXELS_API_KEY", "").strip()
    if pexels_key:
        try:
            paths = _pexels_fetch(list(keywords), out_dir, clips_needed, pexels_key)
            if len(paths) >= clips_needed:
                return paths
            print(f"Pexels returned {len(paths)}/{clips_needed}, filling gap with Gemini")
        except Exception as e:
            print(f"Pexels failed entirely: {e}, falling through to Gemini")

    saved = []

    # 2. Gemini image + Ken Burns
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gemini_key:
        style = (
            "Cinematic photograph, dramatic lighting, atmospheric and "
            "mysterious, 9:16 vertical composition, high detail, no text, "
            "no logo."
        )
        prompts = list(keywords)
        while len(prompts) < clips_needed:
            prompts.append(random.choice(list(keywords)))

        duration_each = 4.0
        for i, kw in enumerate(prompts[:clips_needed]):
            img_path = os.path.join(out_dir, f"img_{i}.png")
            clip_path = os.path.join(out_dir, f"clip_{i}.mp4")
            prompt = f"{kw}. {style}"
            print(f"[{i+1}/{clips_needed}] Gemini image: {kw[:60]}")
            if _gemini_image(prompt, img_path, gemini_key):
                try:
                    _ken_burns(img_path, clip_path, duration_each, seed=i * 17 + 3)
                    saved.append(clip_path)
                except Exception as e:
                    print(f"  ken burns failed: {e}")
            else:
                print(f"  Gemini image failed, using procedural fallback")
                try:
                    _procedural_clip(clip_path, duration_each, seed=i * 11)
                    saved.append(clip_path)
                except Exception as e:
                    print(f"  procedural failed too: {e}")
        if saved:
            return saved

    # 3. Pure procedural fallback - always works
    print("Falling back to pure procedural clips")
    for i in range(clips_needed):
        clip_path = os.path.join(out_dir, f"clip_{i}.mp4")
        _procedural_clip(clip_path, 4.0, seed=i * 13 + 7)
        saved.append(clip_path)
    return saved


if __name__ == "__main__":
    paths = fetch_clips(
        ["glass octopus deep sea", "bioluminescent ocean"],
        "workdir/clips",
        clips_needed=3,
    )
    print(paths)
