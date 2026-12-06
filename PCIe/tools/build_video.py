#!/usr/bin/env python3
"""Build narrated chapter videos from the slide decks.

For each slide deck (slides/<slug>.html) and each language:
  1. open the deck in headless Chrome (?capture=1&lang=xx) and screenshot every slide at 1920x1080
  2. read the slide's narration from <aside class="notes"> (.zh / .en)
  3. synthesise speech with edge-tts (Microsoft neural voices; needs internet)
  4. encode one clip per slide and concatenate with ffmpeg
  5. write a WebVTT subtitle file timed per sentence

Output: videos/<slug>.<lang>.mp4 and videos/<slug>.<lang>.vtt

Requirements:  pip install edge-tts playwright   ·  ffmpeg on PATH  ·  Google Chrome or Edge installed
               (or run `python -m playwright install chromium` and pass --browser chromium)
Usage:
  python tools/build_video.py                      # every deck, zh + en
  python tools/build_video.py 00-big-picture       # one deck
  python tools/build_video.py --lang en --force    # rebuild English only
"""
import argparse
import asyncio
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
VOICES = {'zh': 'zh-TW-HsiaoChenNeural', 'en': 'en-US-AndrewNeural'}
GAP = 0.7          # seconds of silence after each slide's narration
FPS = 10           # still slides: low frame rate keeps files small


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        sys.exit(f"command failed: {' '.join(map(str, cmd))}\n{r.stderr[-2000:]}")
    return r.stdout


def duration(path):
    return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)]).strip())


def speakable(text, lang):
    """Light clean-up so the TTS voice reads hex/identifiers naturally."""
    t = text.replace('_', ' ')
    t = re.sub(r'\s+', ' ', t).strip()
    return t


def sentences(text, lang):
    pat = r'(?<=[。！？；])' if lang == 'zh' else r'(?<=[.!?;])\s+'
    parts = [p.strip() for p in re.split(pat, text) if p.strip()]
    out = []
    for p in parts:                      # keep subtitle lines readable
        limit = 42 if lang == 'zh' else 110
        while len(p) > limit:
            cut = max(p.rfind('，', 0, limit), p.rfind(', ', 0, limit))
            cut = cut + 1 if cut > limit // 3 else limit
            out.append(p[:cut].strip()); p = p[cut:].strip()
        if p:
            out.append(p)
    return out


def ts(sec):
    h, rem = divmod(sec, 3600); m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}"


async def tts(text, voice, out):
    import edge_tts
    for attempt in range(4):
        try:
            await edge_tts.Communicate(text, voice).save(str(out))
            return
        except Exception as e:  # network hiccups
            if attempt == 3:
                raise
            print(f"    tts retry ({e})")
            await asyncio.sleep(2 + attempt * 3)


async def capture(deck, lang, workdir, browser_name):
    from playwright.async_api import async_playwright
    url = deck.resolve().as_uri() + f'?capture=1&lang={lang}'
    async with async_playwright() as p:
        if browser_name == 'chromium':
            browser = await p.chromium.launch()
        else:
            browser = await p.chromium.launch(channel=browser_name)
        page = await browser.new_page(viewport={'width': 1920, 'height': 1080}, device_scale_factor=1)
        await page.goto(url)
        await page.wait_for_function('window.Deck !== undefined')
        await page.evaluate('document.fonts.ready')
        n = await page.evaluate('Deck.count')
        slides = []
        for i in range(n):
            await page.evaluate(f'Deck.go({i})')
            await page.wait_for_timeout(150)
            png = workdir / f'{lang}-{i:02d}.png'
            await page.screenshot(path=str(png))
            notes = await page.evaluate(f'Deck.notes({i}, "{lang}")')
            slides.append((png, notes))
        await browser.close()
    return slides


async def build(deck, lang, args, cache):
    slug = deck.stem
    out_mp4 = SITE / 'videos' / f'{slug}.{lang}.mp4'
    out_vtt = SITE / 'videos' / f'{slug}.{lang}.vtt'
    if out_mp4.exists() and not args.force and out_mp4.stat().st_mtime > deck.stat().st_mtime:
        print(f'  {slug}.{lang}: up to date'); return
    voice = args.voice_zh if lang == 'zh' else args.voice_en
    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        slides = await capture(deck, lang, work, args.browser)
        clips, cues, t0 = [], [], 0.0
        for i, (png, notes) in enumerate(slides):
            text = speakable(notes, lang)
            if not text:
                print(f'  ! {slug} slide {i + 1} has no {lang} notes; using 3 s of silence')
                mp3 = work / f'sil-{i}.mp3'
                run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono', '-t', '3', str(mp3)])
            else:
                key = hashlib.sha1(f'{voice}|{text}'.encode()).hexdigest()[:16]
                mp3 = cache / f'{key}.mp3'
                if not mp3.exists():
                    await tts(text, voice, mp3)
            d = duration(mp3)
            seg = d + GAP
            clip = work / f'clip-{i:02d}.mp4'
            run(['ffmpeg', '-y', '-v', 'error', '-loop', '1', '-framerate', str(FPS), '-i', str(png), '-i', str(mp3),
                 '-af', f'apad=pad_dur={GAP}', '-t', f'{seg:.3f}',
                 '-c:v', 'libx264', '-tune', 'stillimage', '-preset', 'medium', '-crf', '26', '-pix_fmt', 'yuv420p', '-r', str(FPS),
                 '-c:a', 'aac', '-b:a', '48k', '-ar', '24000', '-ac', '1', str(clip)])
            seg = duration(clip)
            clips.append(clip)
            # subtitle cues: split this slide's narration by sentence, time proportional to length
            parts = sentences(notes, lang)
            total = sum(len(p) for p in parts) or 1
            t = t0
            for p in parts:
                dt = d * len(p) / total
                cues.append((t, t + dt, p)); t += dt
            t0 += seg
            print(f'    slide {i + 1}/{len(slides)}  {seg:5.1f}s')
        lst = work / 'list.txt'
        lst.write_text(''.join(f"file '{c.as_posix()}'\n" for c in clips), encoding='utf-8')
        out_mp4.parent.mkdir(exist_ok=True)
        run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', '-movflags', '+faststart', str(out_mp4)])
        out_vtt.write_text('WEBVTT\n\n' + '\n'.join(f'{k + 1}\n{ts(a)} --> {ts(b)}\n{txt}\n' for k, (a, b, txt) in enumerate(cues)), encoding='utf-8')
    print(f'  ✓ {out_mp4.relative_to(SITE)}  ({t0 / 60:.1f} min, {out_mp4.stat().st_size / 1e6:.1f} MB)')


async def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('slugs', nargs='*', help='deck slugs (default: all decks in slides/)')
    ap.add_argument('--lang', default='zh,en')
    ap.add_argument('--force', action='store_true', help='rebuild even if the video is newer than the deck')
    ap.add_argument('--browser', default='chrome', help='chrome | msedge | chromium')
    ap.add_argument('--voice-zh', default=VOICES['zh'])
    ap.add_argument('--voice-en', default=VOICES['en'])
    args = ap.parse_args()
    for tool in ('ffmpeg', 'ffprobe'):
        if not shutil.which(tool):
            sys.exit(f'{tool} not found on PATH')
    decks = sorted((SITE / 'slides').glob('*.html'))
    if args.slugs:
        decks = [d for d in decks if d.stem in args.slugs]
    cache = Path(tempfile.gettempdir()) / 'spec-learning-tts-cache'
    cache.mkdir(exist_ok=True)
    for deck in decks:
        print(deck.stem)
        for lang in args.lang.split(','):
            await build(deck, lang.strip(), args, cache)


if __name__ == '__main__':
    asyncio.run(main())
