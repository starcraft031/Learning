#!/usr/bin/env python3
"""Build the narrated development labs and their captions."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

from build_detailed_videos import encode_case
from build_offline_videos import ROOT, caption_chunks, find_ffmpeg, synthesize


GUIDE = ROOT / "development"


def terminal_examples():
    sys.path.insert(0, str(GUIDE))
    from lab import run_cxl, run_pcie

    def terminal(command, lines):
        return "$ python development/lab.py " + command + "\n" + "\n".join(lines)

    success, _, _ = run_pcie("ok")
    masked, _, _ = run_pcie("irq-masked")
    timeout, _, _ = run_pcie("timeout")
    return {
        "probe": terminal("pcie --scenario ok", success[:2]),
        "submit": terminal("pcie --scenario ok", success[1:5]),
        "result": terminal("pcie --scenario ok", success[-3:]),
        "masked": terminal("pcie --scenario irq-masked", masked[3:]),
        "timeout": terminal("pcie --scenario timeout", timeout[2:]),
        "copy4": terminal("pcie --length 4", run_pcie("ok", 4)[0][-1:]),
        "discovered": terminal("cxl --state discovered", run_cxl("discovered", 0x380)),
        "offline": terminal("cxl --state offline", run_cxl("offline", 0x380)),
        "online": terminal("cxl --offset 0x380", run_cxl("online", 0x380)),
        "offset480": terminal("cxl --offset 0x480", run_cxl("online", 0x480)),
        "poison": terminal("cxl --offset 0x380 --poison", run_cxl("online", 0x380, poison=True)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("all", "speech", "encode"), default="all")
    args = parser.parse_args()
    lessons = json.loads((GUIDE / "lessons.json").read_text(encoding="utf-8"))
    examples = json.loads((GUIDE / "spec_examples.json").read_text(encoding="utf-8"))
    if set(lessons) != set(examples) or any(len(lesson["scenes"]) != 5 or len(examples[slug]) != 5
                                             for slug, lesson in lessons.items()):
        raise ValueError("Each lesson needs five opening scenes and five sourced specification scenes")
    narration = {slug: [list(caption_chunks(scene[3], "zh")) for scene in lesson["scenes"]]
                 for slug, lesson in lessons.items()}
    for slug, scenes in examples.items():
        narration[slug].extend(list(caption_chunks(scene[3], "zh")) for scene in scenes)
    cache = Path(tempfile.gettempdir()) / "learning-offline-wav"
    cache.mkdir(parents=True, exist_ok=True)
    if args.phase != "encode":
        synthesize([(None, "zh", None, notes) for notes in narration.values()], cache)
    if args.phase == "speech":
        return

    ffmpeg = find_ffmpeg()
    terminals = terminal_examples()
    output = GUIDE / "videos"
    output.mkdir(exist_ok=True)
    template = Path(__file__).with_name("detailed_video_slide.html")
    with tempfile.TemporaryDirectory(prefix="learning-development-", dir=output) as temporary, sync_playwright() as playwright:
        work = Path(temporary)
        browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        page.goto(template.as_uri())
        page.evaluate("document.fonts.ready")
        timeline = {}
        deliverables = []
        for slug, lesson in lessons.items():
            intro = lesson["scenes"]
            scenes = intro + examples[slug]
            evidence = {index: terminals[scene[4]] for index, scene in enumerate(intro) if len(scene) == 5}
            sources = {index: scene[4] for index, scene in enumerate(examples[slug], start=len(intro))}
            pauses = {3: 7, 4: 1, 8: 10, 9: 1}
            clip, durations = encode_case(page, ffmpeg, work / slug, lesson["course"], slug, lesson["title"],
                                          scenes, narration[slug], cache, series="開發入門導讀",
                                          evidence=evidence, sources=sources, pauses=pauses)
            subtitles = clip.with_suffix(".vtt")
            video = work / f"{slug}.mp4"
            spec_start = round(sum(durations[:len(intro)]) * 1000)
            duration = round(sum(durations) * 1000)
            metadata = work / "chapters.ffmetadata"
            metadata.write_text(
                ";FFMETADATA1\n[CHAPTER]\nTIMEBASE=1/1000\nSTART=0\n"
                f"END={spec_start}\ntitle=開發入門\n[CHAPTER]\nTIMEBASE=1/1000\n"
                f"START={spec_start}\nEND={duration}\ntitle=規格定義與例題\n", encoding="utf-8",
            )
            subprocess.run([
                ffmpeg, "-y", "-v", "error", "-i", str(clip), "-i", str(subtitles),
                "-f", "ffmetadata", "-i", str(metadata), "-map", "0:v:0", "-map", "0:a:0",
                "-map", "1:s:0", "-map_chapters", "2", "-c", "copy", "-c:s", "mov_text",
                "-metadata:s:s:0", "language=chi", "-movflags", "+faststart", str(video),
            ], check=True)
            deliverables.extend([(video, video.name), (subtitles, f"{slug}.vtt")])
            timeline[slug] = spec_start / 1000
        browser.close()
        chapter_times = work / "chapter-times.js"
        chapter_times.write_text("window.SPEC_CHAPTER_TIMES = " + json.dumps(timeline, indent=2) + ";\n", encoding="utf-8")
        for file, name in [*deliverables, (chapter_times, chapter_times.name)]:
            file.replace(output / name)


if __name__ == "__main__":
    main()
