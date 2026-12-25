#!/usr/bin/env python3
"""Join the chapter videos into one full-course video per version.

For each version (zh, en, zh-dub), in course order (assets/course.js):
  1. check every chapter video exists and shares one encoding (so they join without re-encoding)
  2. concatenate videos/<slug>.<version>.mp4 with ffmpeg's concat demuxer (stream copy, lossless)
  3. shift each chapter's .vtt by the chapter's start time and join them into one subtitle file
  4. add a chapter marker per chapter ("02 TLP: Transaction Layer Packets") and embed the subtitles

Output: videos/full/<site>-full.<version>.mp4 (chapters + embedded subtitles) and .vtt (sidecar)
Run build_video.py first; a version is skipped when its full video is newer than every chapter video.

Requirements:  ffmpeg and ffprobe on PATH
Usage:
  python tools/merge_videos.py                 # all three versions
  python tools/merge_videos.py --lang zh-dub   # one version
  python tools/merge_videos.py --force         # rebuild even if up to date
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
VERSIONS = {'zh': ('zh', 'zh'), 'en': ('en', 'en'), 'zh-dub': ('en', 'zh')}   # version: (slide language, narration language)
ISO639 = {'zh': 'chi', 'en': 'eng'}
STR = r"'((?:[^'\\]|\\.)*)'"


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        sys.exit(f"command failed: {' '.join(map(str, cmd))}\n{r.stderr[-2000:]}")
    return r.stdout


def duration(path):
    return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)]).strip())


def encoding(path):
    """The stream parameters that must match for a stream-copy concat."""
    return run(['ffprobe', '-v', 'error', '-show_entries',
                'stream=codec_type,codec_name,profile,width,height,pix_fmt,r_frame_rate,time_base,sample_rate,channels',
                '-of', 'compact=p=0', str(path)]).strip()


def course():
    """(site, course title, [(id, slug, title)]) read from assets/course.js."""
    js = (SITE / 'assets' / 'course.js').read_text(encoding='utf-8')
    unq = lambda s: re.sub(r"\\(.)", r'\1', s)
    site = re.search(r"site:\s*" + STR, js).group(1)
    t = re.search(r"title:\s*\{\s*zh:\s*" + STR + r"\s*,\s*en:\s*" + STR, js)
    chapters = [(m.group(1), m.group(2), {'zh': unq(m.group(3)), 'en': unq(m.group(4))})
                for m in re.finditer(r"id:\s*" + STR + r"\s*,\s*slug:\s*" + STR + r".*?title:\s*\{\s*zh:\s*" + STR +
                                     r"\s*,\s*en:\s*" + STR, js, re.S)]
    if not chapters:
        sys.exit('no chapters found in assets/course.js')
    return site, {'zh': unq(t.group(1)), 'en': unq(t.group(2))}, chapters


def parse_ts(s):
    h, m, sec = s.split(':')
    return int(h) * 3600 + int(m) * 60 + float(sec)


def ts(sec):
    h, rem = divmod(sec, 3600); m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}"


def cues(vtt):
    """[(start, end, text)] from a WebVTT file."""
    out = []
    for block in re.split(r'\n\s*\n', vtt.read_text(encoding='utf-8-sig').replace('\r\n', '\n')):
        lines = block.strip().split('\n')
        for i, line in enumerate(lines):
            if '-->' in line:
                a, b = (x.strip().split()[0] for x in line.split('-->'))
                out.append((parse_ts(a), parse_ts(b), '\n'.join(lines[i + 1:])))
                break
    return out


def meta_escape(s):
    return re.sub(r'([=;#\\\n])', r'\\\1', s)


def build(version, site, title, chapters, args):
    _, lang = VERSIONS[version]
    vids = [SITE / 'videos' / f'{slug}.{version}.mp4' for _, slug, _ in chapters]
    missing = [v.name for v in vids if not v.exists() or not v.with_suffix('.vtt').exists()]
    if missing:
        print(f'  ! {version}: skipped, missing {", ".join(missing)} (or its .vtt); run build_video.py first'); return
    out_mp4 = SITE / 'videos' / 'full' / f'{site}-full.{version}.mp4'
    out_vtt = out_mp4.with_suffix('.vtt')
    newest = max(max(v.stat().st_mtime, v.with_suffix('.vtt').stat().st_mtime) for v in vids)
    if out_mp4.exists() and out_vtt.exists() and out_mp4.stat().st_mtime >= newest and not args.force:
        print(f'  {out_mp4.name}: up to date'); return
    enc = {v.name: encoding(v) for v in vids}
    if len(set(enc.values())) > 1:
        ref = enc[vids[0].name]
        odd = [n for n, e in enc.items() if e != ref]
        sys.exit(f'{version}: {", ".join(odd)} differ in encoding from {vids[0].name}; rebuild them with build_video.py')
    # concat places each file right after the previous one's format duration; use the same offsets
    offsets, t = [], 0.0
    for v in vids:
        offsets.append(t); t += duration(v)
    total = t
    subs = []
    for v, off, nxt in zip(vids, offsets, offsets[1:] + [total]):
        for a, b, txt in cues(v.with_suffix('.vtt')):
            subs.append((a + off, min(b + off, nxt), txt))
    names = [f'{cid} {ctitle[lang]}' for cid, _, ctitle in chapters]
    meta = [';FFMETADATA1', f'title={meta_escape(title[lang])}', f'language={ISO639[lang]}']
    for name, a, b in zip(names, offsets, offsets[1:] + [total]):
        meta += ['[CHAPTER]', 'TIMEBASE=1/1000', f'START={round(a * 1000)}', f'END={round(b * 1000)}', f'title={meta_escape(name)}']
    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        lst, chap = work / 'list.txt', work / 'chapters.txt'
        lst.write_text(''.join("file '" + v.resolve().as_posix().replace("'", "'\\''") + "'\n" for v in vids), encoding='utf-8')
        chap.write_text('\n'.join(meta) + '\n', encoding='utf-8')
        out_mp4.parent.mkdir(exist_ok=True)
        vtt_text = 'WEBVTT\n\n' + '\n'.join(f'{k + 1}\n{ts(a)} --> {ts(b)}\n{txt}\n' for k, (a, b, txt) in enumerate(subs))
        tmp_vtt = work / 'full.vtt'
        tmp_vtt.write_text(vtt_text, encoding='utf-8')
        part = out_mp4.with_name(out_mp4.name + '.part')
        run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-i', str(tmp_vtt), '-f', 'ffmetadata', '-i', str(chap),
             '-map', '0:v', '-map', '0:a', '-map', '1:s', '-map_metadata', '2', '-map_chapters', '2',
             '-c', 'copy', '-c:s', 'mov_text', '-metadata:s:a:0', f'language={ISO639[lang]}', '-metadata:s:s:0', f'language={ISO639[lang]}',
             '-movflags', '+faststart', '-f', 'mp4', str(part)])
        out_vtt.write_text(vtt_text, encoding='utf-8')
        part.touch()
        part.replace(out_mp4)
    got = duration(out_mp4)
    if abs(got - total) > 0.5:
        print(f'  ! {out_mp4.name} is {got:.2f} s but the chapters add up to {total:.2f} s; chapter marks and subtitles may drift')
    print(f'  ✓ {out_mp4.relative_to(SITE)}  ({len(vids)} chapters, {got / 60:.1f} min, {out_mp4.stat().st_size / 1e6:.1f} MB)')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--lang', default='zh,en,zh-dub', help='versions to merge: ' + ', '.join(VERSIONS))
    ap.add_argument('--force', action='store_true', help='rebuild even if the full video is newer than the chapters')
    args = ap.parse_args()
    for tool in ('ffmpeg', 'ffprobe'):
        if not shutil.which(tool):
            sys.exit(f'{tool} not found on PATH')
    versions = [v.strip() for v in args.lang.split(',') if v.strip()]
    unknown = [v for v in versions if v not in VERSIONS]
    if not versions or unknown:
        sys.exit(f"unknown version(s): {', '.join(unknown) or '(none given)'}; choose from {', '.join(VERSIONS)}")
    site, title, chapters = course()
    decks = {d.stem for d in (SITE / 'slides').glob('*.html')}
    extra = sorted(decks - {slug for _, slug, _ in chapters})
    if extra:
        print(f'  ! decks not in course.js (left out): {", ".join(extra)}')
    print(f'{site}: {len(chapters)} chapters')
    for version in versions:
        build(version, site, title, chapters, args)


if __name__ == '__main__':
    main()
