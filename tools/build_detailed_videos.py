#!/usr/bin/env python3
"""Build the Mandarin detailed editions from chapter cases and existing zh-dub videos."""

import argparse
from html import escape
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import tempfile

from playwright.sync_api import sync_playwright

from build_offline_videos import ROOT, build_audio, caption_chunks, find_ffmpeg, synthesize


def read_course(site):
    # Both courses use the same course.js structure and full-video tools.
    module_path = ROOT / site / "tools" / "merge_videos.py"
    spec = importlib.util.spec_from_file_location("merge_videos", module_path)
    merge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(merge)
    _, title, chapters = merge.course()
    cases = json.loads((ROOT / site / "slides" / "detailed.json").read_text(encoding="utf-8"))
    if set(cases) != {slug for _, slug, _ in chapters}:
        raise ValueError(f"{site}: detailed cases must match the course chapters")
    for slug, scenes in cases.items():
        if len(scenes) != 5 or any(len(scene) != 4 or len(scene[1]) != 3 for scene in scenes):
            raise ValueError(f"{site}/{slug}: expected five scenes, each with three cards")
    return merge, title["zh"], chapters, cases


def ffmpeg_duration(ffmpeg, path):
    report = subprocess.run([ffmpeg, "-hide_banner", "-i", str(path)], capture_output=True,
                            encoding="utf-8", errors="replace")
    match = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", report.stderr)
    if not match:
        raise ValueError(f"Cannot read MP4 duration: {path}\n{report.stderr}")
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def encode_case(page, ffmpeg, work, site, slug, chapter, scenes, narration, cache,
                *, series=None, evidence=None, sources=None, pauses=None):
    work.mkdir()
    if pauses is None:
        pauses = {3: 7, 4: 1}
    durations, vtt = build_audio(narration, "zh", cache, work / "voice.wav", extra_silence=pauses)
    frames = ["ffconcat version 1.0"]
    for index, (scene, duration) in enumerate(zip(scenes, durations)):
        page.evaluate("window.showScene", {
            "course": site, "chapter": chapter, "scene": scene, "index": index,
            "series": series, "evidence": evidence.get(index) if evidence else None,
            "source": sources.get(index) if sources else None,
        })
        name = f"scene-{index}.png"
        page.screenshot(path=work / name, animations="disabled")
        frames.extend([f"file '{name}'", "option framerate 25", f"duration {duration:.3f}"])
    frames.extend([f"file '{name}'", "option framerate 25"])
    (work / "scenes.ffconcat").write_text("\n".join(frames) + "\n", encoding="utf-8")
    subprocess.run([
        ffmpeg, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", "scenes.ffconcat",
        "-i", "voice.wav", "-map", "0:v:0", "-map", "1:a:0", "-t", f"{sum(durations):.3f}",
        "-vf", "fps=10", "-c:v", "libx264", "-threads", "4", "-tune", "stillimage",
        "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-video_track_timescale", "10240",
        "-c:a", "aac", "-b:a", "48k", "-ar", "24000", "-ac", "1", "case.mp4",
    ], cwd=work, check=True)
    (work / "case.vtt").write_text(vtt, encoding="utf-8")
    print(f"{site}/{slug}: {sum(durations):.1f}s of detailed instruction", flush=True)
    return work / "case.mp4", durations


def write_player(path, title, filename, chapters):
    def jump(position, label):
        minutes, seconds = divmod(int(position), 60)
        return (f'<a class="btn" data-time="{position:.2f}" href="{filename}#t={position:.2f}">'
                f'{escape(label)} <span class="stamp">{minutes:02}:{seconds:02}</span></a>')

    rows = "\n".join(
        f'<li><div>{escape(chapter)}</div><div class="links">'
        f'{jump(start, "章節開始")} {jump(example, "逐步案例")}</div></li>'
        for chapter, start, example in chapters
    )
    caption_name = Path(filename).with_suffix(".vtt").name
    path.write_text(f'''<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}｜詳細教學影片</title>
<link rel="stylesheet" href="../../assets/site.css">
<style>
  main.content {{ margin: 2rem auto; max-width: 960px; width: 100%; }}
  video {{ width: 100%; aspect-ratio: 16 / 9; background: #182640; border-radius: 12px; }}
  ul {{ list-style: none; padding: 0; }}
  li {{ display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap;
        gap: .35rem 1rem; padding: .6rem 0; border-bottom: 1px solid var(--line); }}
  li .links {{ display: flex; flex-wrap: wrap; gap: .5rem; margin: 0; }}
  .stamp {{ font-variant-numeric: tabular-nums; opacity: .82; }}
</style>
</head>
<body>
<main class="content">
  <nav><a href="../../index.html">← 課程首頁</a></nav>
  <h1>{escape(title)} 詳細教學影片</h1>
  <p>繁體中文旁白與字幕。每章的「逐步案例」包含解題步驟、暫停練習與答案。</p>
  <video id="course-video" controls playsinline preload="metadata" src="{filename}">
    <track kind="subtitles" srclang="zh-Hant" label="繁體中文" data-src="{caption_name}">
    <a href="{filename}">開啟 MP4</a>
  </video>
  <p class="links"><a href="{filename}" download>下載 MP4</a> · <a href="{caption_name}" download>下載字幕</a></p>
  <p id="caption-hint" hidden>直接從資料夾開啟時，可用支援內嵌字幕的播放器觀看下載的 MP4。以本機 HTTP 開啟本頁即可使用瀏覽器字幕。</p>
  <h2>章節跳轉</h2>
  <ul>
{rows}
  </ul>
</main>
<script>
  const video = document.getElementById('course-video');
  if (location.protocol === 'file:') {{
    document.getElementById('caption-hint').hidden = false;
  }} else {{
    const captions = video.querySelector('track');
    captions.src = captions.dataset.src;
  }}
  for (const link of document.querySelectorAll('[data-time]')) {{
    link.addEventListener('click', event => {{
      if (video.error || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      video.currentTime = Number(link.dataset.time);
      video.focus({{ preventScroll: true }});
      video.scrollIntoView({{ block: 'center' }});
      video.play().catch(() => {{ /* The video remains seeked and can be played manually. */ }});
    }});
  }}
</script>
</body>
</html>
''', encoding="utf-8")


def build(site, ffmpeg, cache, browser_channel, phase):
    merge, title, chapters, cases = read_course(site)
    folder = ROOT / site / "videos"
    full = folder / "full"
    full.mkdir(exist_ok=True)
    filename = f"{site.lower()}-full.detailed.zh.mp4"
    sources = {slug: folder / f"{slug}.zh-dub.mp4" for _, slug, _ in chapters}
    for video in sources.values():
        if not video.is_file() or not video.with_suffix(".vtt").is_file():
            raise FileNotFoundError(f"Missing source video or subtitles: {video}")

    narration = {slug: [list(caption_chunks(scene[3], "zh")) for scene in scenes]
                 for slug, scenes in cases.items()}
    if phase != "encode":
        synthesize([(None, "zh", None, notes) for notes in narration.values()], cache)
    if phase == "speech":
        return

    with tempfile.TemporaryDirectory(prefix="learning-detailed-", dir=full) as temporary:
        work = Path(temporary)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel=browser_channel)
            page = browser.new_page(viewport={"width": 1920, "height": 1080})
            page.goto(Path(__file__).with_name("detailed_video_slide.html").resolve().as_uri())
            page.evaluate("document.fonts.ready")
            clips = []
            for cid, slug, chapter in chapters:
                label = f'{cid} {chapter["zh"]}'
                example, _ = encode_case(page, ffmpeg, work / slug, site, slug, label,
                                         cases[slug], narration[slug], cache)
                clips.extend([(label, sources[slug]), (f"{cid} 逐步案例 · {cases[slug][0][0]}", example)])
            browser.close()

        files = ["ffconcat version 1.0"]
        metadata = [";FFMETADATA1", f"title={merge.meta_escape(title)} 詳細教學", "language=chi"]
        subtitles = ["WEBVTT", ""]
        starts = []
        elapsed = 0.0
        for label, clip in clips:
            next_start = elapsed + ffmpeg_duration(ffmpeg, clip)
            filename_for_concat = clip.resolve().as_posix().replace("'", "'\\''")
            files.append(f"file '{filename_for_concat}'")
            metadata.extend(["[CHAPTER]", "TIMEBASE=1/1000", f"START={round(elapsed * 1000)}",
                             f"END={round(next_start * 1000)}", f"title={merge.meta_escape(label)}"])
            for start, end, line in merge.cues(clip.with_suffix(".vtt")):
                subtitles.extend([f"{merge.ts(elapsed + start)} --> {merge.ts(min(elapsed + end, next_start))}", line, ""])
            starts.append(elapsed)
            elapsed = next_start

        (work / "clips.ffconcat").write_text("\n".join(files) + "\n", encoding="utf-8")
        (work / "chapters.ffmetadata").write_text("\n".join(metadata) + "\n", encoding="utf-8")
        vtt = work / Path(filename).with_suffix(".vtt")
        vtt.write_text("\n".join(subtitles), encoding="utf-8")
        output = work / filename
        subprocess.run([
            ffmpeg, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", "clips.ffconcat",
            "-i", vtt.name, "-f", "ffmetadata", "-i", "chapters.ffmetadata", "-map", "0:v:0", "-map", "0:a:0",
            "-map", "1:s:0", "-map_metadata", "2", "-map_chapters", "2", "-c", "copy", "-c:s", "mov_text",
            "-metadata:s:a:0", "language=chi", "-metadata:s:s:0", "language=chi", "-movflags", "+faststart", filename,
        ], cwd=work, check=True)
        actual_duration = ffmpeg_duration(ffmpeg, output)
        if abs(actual_duration - elapsed) > 0.5:
            raise ValueError(f"{site}: chapter times differ from MP4 duration by {actual_duration - elapsed:.2f}s")

        rows = [(label, starts[index], starts[index + 1])
                for index, (label, _) in enumerate(clips) if index % 2 == 0]
        write_player(work / "detailed.html", title, filename, rows)
        for file in (output, vtt, work / "detailed.html"):
            file.replace(full / file.name)
        print(f"{site}: {actual_duration / 60:.1f} min · {len(rows)} cases · {(full / filename).stat().st_size / 1e6:.1f} MB", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", nargs="*", metavar="{PCIe,CXL}", help="courses to build (default: both)")
    parser.add_argument("--browser", choices=("chrome", "msedge"), default="chrome")
    parser.add_argument("--phase", choices=("all", "speech", "encode"), default="all")
    args = parser.parse_args()
    for site in args.site:
        if site not in ("PCIe", "CXL"):
            parser.error(f"unknown course {site!r}; choose PCIe or CXL")
    cache = Path(tempfile.gettempdir()) / "learning-offline-wav"
    cache.mkdir(parents=True, exist_ok=True)
    ffmpeg = find_ffmpeg() if args.phase != "speech" else None
    for site in args.site or ("PCIe", "CXL"):
        build(site, ffmpeg, cache, args.browser, args.phase)


if __name__ == "__main__":
    main()
