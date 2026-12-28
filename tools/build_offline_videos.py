#!/usr/bin/env python3
"""Build narrated 720p chapter videos with Windows voices, Chrome, and FFmpeg."""

import argparse
import asyncio
import base64
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import wave

ROOT = Path(__file__).resolve().parent.parent
LANGUAGES = {"zh": "404", "en": "409"}
FPS = 5


class NotesParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.notes = {language: [] for language in LANGUAGES}
        self.in_notes = False
        self.language = None
        self.content = []

    def handle_starttag(self, tag, attrs):
        classes = dict(attrs).get("class", "").split()
        if tag == "aside" and "notes" in classes:
            self.in_notes = True
        if tag == "p" and self.in_notes:
            self.language = next((lang for lang in LANGUAGES if lang in classes), None)
            self.content = []

    def handle_data(self, data):
        if self.language:
            self.content.append(data)

    def handle_endtag(self, tag):
        if tag == "p" and self.language:
            self.notes[self.language].append(" ".join("".join(self.content).split()))
            self.language = None
        if tag == "aside":
            self.in_notes = False


def caption_chunks(text, language):
    pattern = r"(?<=[。！？；])" if language == "zh" else r"(?<=[.!?;])\s+"
    limit = 41 if language == "zh" else 100
    for sentence in re.split(pattern, text):
        sentence = sentence.strip()
        while len(sentence) > limit:
            separators = ("，", "、", " ") if language == "zh" else (" ",)
            cut = max(sentence.rfind(separator, 0, limit) for separator in separators)
            cut = cut + 1 if cut > limit // 2 else limit
            if sentence[cut:].strip() and not any(character.isalnum() for character in sentence[cut:]):
                break
            yield sentence[:cut].strip()
            sentence = sentence[cut:].strip()
        if sentence:
            yield sentence


def speech_text(text):
    expansions = {
        "PCIe": "P C I E", "CXL": "C X L", "HDM": "H D M", "MMIO": "M M I O",
        "TLP": "T L P", "DLLP": "D L L P", "AER": "A E R", "LTSSM": "L T S S M",
        "IOMMU": "I O M M U", "DVSEC": "D V S E C", "RAS": "R A S", "TSP": "T S P",
        "TDISP": "T D I S P", "BDF": "B D F", "PAM4": "P A M four", "FEC": "F E C",
        "DPA": "D P A", "HPA": "H P A", "IDE": "I D E", "SPDM": "S P D M",
    }
    pattern = r"(?<![A-Za-z0-9])(" + "|".join(expansions) + r")(?![A-Za-z0-9])"
    return re.sub(pattern, lambda match: expansions[match[0]], text.replace("_", " "))


def speech_path(cache, language, caption):
    digest = hashlib.sha256(f"{language}\0{speech_text(caption)}".encode()).hexdigest()
    return cache / f"{digest}.wav"


def timecode(seconds):
    ms = round(seconds * 1000)
    hours, ms = divmod(ms, 3_600_000)
    minutes, ms = divmod(ms, 60_000)
    seconds, ms = divmod(ms, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02}.{ms:03}"


def plan(args):
    jobs = []
    chosen = set()
    for site in args.site:
        for deck in sorted((ROOT / site / "slides").glob("*.html")):
            if args.slugs and deck.stem not in args.slugs:
                continue
            chosen.add(deck.stem)
            assets = deck.parent.parent / "assets"
            last_change = max(path.stat().st_mtime_ns for path in (
                deck, assets / "course.js", assets / "slides.css", assets / "slides.js",
            ))
            parser = NotesParser()
            parser.feed(deck.read_text(encoding="utf-8"))
            for lang in args.lang:
                output = ROOT / site / "videos" / f"{deck.stem}.{lang}"
                files = [Path(f"{output}.{ext}") for ext in ("mp4", "vtt")]
                if not args.force and all(path.exists() and path.stat().st_mtime_ns >= last_change for path in files):
                    continue
                notes = parser.notes[lang]
                if not notes or not all(notes):
                    raise ValueError(f"Missing {lang} speaker notes in {deck}")
                jobs.append((deck, lang, output, [list(caption_chunks(note, lang)) for note in notes]))
    missing = set(args.slugs) - chosen
    if missing:
        raise ValueError("Slide decks not found: " + ", ".join(sorted(missing)))
    return jobs


def synthesize(jobs, cache):
    manifest = {}
    for _, language, _, slides in jobs:
        for caption in (caption for slide in slides for caption in slide):
            path = speech_path(cache, language, caption)
            if not path.is_file():
                manifest[path.stem] = {
                    "name": path.name,
                    "language": LANGUAGES[language],
                    "text": speech_text(caption),
                }
    if not manifest:
        return

    # Pass only authored narration to the machine-local Windows speech engine.
    script = r"""
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false)
$request = [Console]::In.ReadToEnd() | ConvertFrom-Json
$voices = @{}
$count = 0
foreach ($cue in $request.cues) {
    if (!$voices.ContainsKey($cue.language)) {
        $voice = New-Object -ComObject SAPI.SpVoice
        $matches = $voice.GetVoices("Language=$($cue.language)")
        if ($matches.Count -eq 0) { throw "Missing Windows speech voice $($cue.language)" }
        $voice.Voice = $matches.Item(0)
        $voices[$cue.language] = $voice
    }
    $voice = $voices[$cue.language]
    $dest = Join-Path $request.cache $cue.name
    $stream = New-Object -ComObject SAPI.SpFileStream
    try {
        $stream.Format.Type = 22
        $stream.Open("$dest.tmp", 3)
        $voice.AudioOutputStream = $stream
        [void] $voice.Speak($cue.text, 16)
        $stream.Close()
        Move-Item -LiteralPath "$dest.tmp" -Destination $dest -Force
    } finally {
        try { $stream.Close() } catch {}
    }
    $count += 1
    if (($count % 100) -eq 0) {
        Write-Output "$count / $($request.cues.Count) voice cues"
    }
}
Write-Output "Synthesized $count voice cues"
"""
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    request = json.dumps({"cache": str(cache), "cues": list(manifest.values())})
    subprocess.run(
        ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
        input=request.encode("utf-8"),
        check=True,
    )


def build_audio(slides, language, cache, path, extra_silence=None):
    rate = 22050
    elapsed = 0
    frames_per_video_frame = rate // FPS
    durations = []
    cues = ["WEBVTT", ""]
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        for index, slide in enumerate(slides):
            start = elapsed
            for caption in slide:
                voice = speech_path(cache, language, caption)
                with wave.open(str(voice), "rb") as speech:
                    if (speech.getnchannels(), speech.getsampwidth(), speech.getframerate()) != (1, 2, rate):
                        raise ValueError(f"Unexpected WAV format: {voice}")
                    length = speech.getnframes()
                    if not length:
                        raise ValueError(f"Empty WAV: {voice}")
                    audio.writeframes(speech.readframes(length))
                cues.extend([f"{timecode(elapsed / rate)} --> {timecode((elapsed + length) / rate)}", caption, ""])
                elapsed += length + rate // 12
                audio.writeframes(bytes(2 * (rate // 12)))
            silence = rate // 3
            if extra_silence:
                silence += round(extra_silence.get(index, 0) * rate)
            silence += (-(elapsed + silence)) % frames_per_video_frame
            audio.writeframes(bytes(2 * silence))
            elapsed += silence
            durations.append((elapsed - start) / rate)
    return durations, "\n".join(cues)


def find_ffmpeg():
    command = shutil.which("ffmpeg")
    if command:
        return command
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


async def encode(jobs, cache, channel):
    from playwright.async_api import async_playwright

    ffmpeg = find_ffmpeg()
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(channel=None if channel == "chromium" else channel)
        page = await browser.new_page(viewport={"width": 1280, "height": 720})

        async def capture(job):
            deck, lang, output, slides = job
            with tempfile.TemporaryDirectory(prefix="learning-video-") as temp:
                directory = Path(temp)
                durations, vtt = build_audio(slides, lang, cache, directory / "voice.wav")
                await page.goto(f"{deck.as_uri()}?capture=1&lang={lang}")
                await page.wait_for_function("window.Deck !== undefined")
                await page.evaluate("document.fonts.ready")
                if await page.evaluate("Deck.count") != len(slides):
                    raise ValueError(f"Slide/narration count mismatch: {deck}")
                frames = ["ffconcat version 1.0"]
                for index, duration in enumerate(durations):
                    await page.evaluate("index => Deck.go(index)", index)
                    name = f"slide-{index:02}.png"
                    await page.screenshot(path=directory / name, animations="disabled")
                    frames.extend([f"file '{name}'", "option framerate 25", f"duration {duration:.3f}"])
                frames.extend([f"file '{name}'", "option framerate 25"])
                (directory / "slides.ffconcat").write_text("\n".join(frames) + "\n", encoding="utf-8")
                output.parent.mkdir(exist_ok=True)
                mp4 = Path(f"{output}.mp4")
                subtitles = Path(f"{output}.vtt")
                temp_mp4 = Path(f"{output}.tmp.mp4")
                temp_vtt = Path(f"{output}.tmp.vtt")
                try:
                    await asyncio.to_thread(
                        subprocess.run,
                        [
                            ffmpeg, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", "slides.ffconcat",
                            "-i", "voice.wav", "-map", "0:v", "-map", "1:a", "-t", f"{sum(durations):.3f}",
                            "-vf", f"fps={FPS}", "-c:v", "libx264", "-threads", "3", "-preset", "veryfast",
                            "-crf", "24", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "56k",
                            "-movflags", "+faststart", str(temp_mp4),
                        ],
                        cwd=directory,
                        check=True,
                    )
                    temp_vtt.write_text(vtt, encoding="utf-8")
                    temp_mp4.replace(mp4)
                    temp_vtt.replace(subtitles)
                finally:
                    temp_mp4.unlink(missing_ok=True)
                    temp_vtt.unlink(missing_ok=True)
                print(f"{output.relative_to(ROOT)}: {sum(durations):.1f}s", flush=True)

        for job in jobs:
            await capture(job)
        await browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slugs", nargs="*", help="deck names; default: all decks")
    parser.add_argument("--site", nargs="+", choices=("PCIe", "CXL"), default=["PCIe", "CXL"])
    parser.add_argument("--lang", nargs="+", choices=LANGUAGES, default=list(LANGUAGES))
    parser.add_argument("--browser", choices=("chrome", "msedge", "chromium"), default="chrome")
    parser.add_argument("--phase", choices=("all", "speech", "encode"), default="all")
    parser.add_argument("--cache", type=Path, default=Path(tempfile.gettempdir()) / "learning-offline-wav")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    jobs = plan(args)
    print(f"{len(jobs)} video jobs ({args.phase})", flush=True)
    if args.phase in ("all", "speech") and jobs:
        args.cache.mkdir(parents=True, exist_ok=True)
        synthesize(jobs, args.cache.resolve())
    if args.phase in ("all", "encode") and jobs:
        asyncio.run(encode(jobs, args.cache.resolve(), args.browser))


if __name__ == "__main__":
    main()
