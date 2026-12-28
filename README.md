# Learning

Beginner-friendly, bilingual (繁體中文 / English) study sites for reading the official interconnect specifications. Start at [the course hub](index.html).

| Site | Based on | Start here |
|---|---|---|
| **PCIe 規格導讀 / PCIe Spec Guide** | PCI Express Base Specification Rev 6.4 (+ 5.0, 7.0, 8.0 draft) | [`PCIe/index.html`](PCIe/index.html) |
| **CXL 規格導讀 / CXL Spec Guide** | Compute Express Link Specification Rev 3.2 (+ 2.0) | [`CXL/index.html`](CXL/index.html) |

Each chapter has:
- a web page with learning goals, a "predict first" question, diagrams, interactive models, a **spec reading guide**
  (exact section numbers, what to read first and what to skip), common misconceptions and a self-check quiz;
- a bilingual **slide deck** (`slides/`, press `L` to switch language, `N` for the narration script);
- a narrated **video** with subtitles (`videos/`) in three versions: Chinese, English, and English slides with Chinese narration
  (`zh-dub`, which keeps the spec's English terms on screen). Pick the version above the player.

## Using the sites
Open `index.html` directly for lessons, slides, and videos. For captions in the browser player, start a local server from the repository root.

```powershell
python -m http.server 8000 --bind 127.0.0.1
```

Open `http://127.0.0.1:8000/`. The static files also work on GitHub Pages. Progress, language, and theme are stored in browser localStorage.

Recommended order: PCIe chapters 00–05 first, then the CXL course.

The [development guide](development/index.html) is a Mandarin hands-on path for newcomers. Each of its eight videos includes a specification walkthrough with section or figure references and a worked exercise. The Python 3.10+ lab simulates the devices and uses only the standard library.

```powershell
python development/lab.py pcie --scenario ok
python development/lab.py cxl --offset 0x380
python development/lab.py self-check
```

The detailed editions have Mandarin narration and Traditional Chinese captions. Their chapter menus can jump directly to each worked example and its practice question.

- [PCIe detailed video](PCIe/videos/full/detailed.html)
- [CXL detailed video](CXL/videos/full/detailed.html)

## Regenerating videos
```
pip install edge-tts playwright      # plus ffmpeg on PATH and Google Chrome installed
python PCIe/tools/build_video.py                  # all PCIe chapters: zh, en and zh-dub
python CXL/tools/build_video.py 05-hdm-decoders   # one chapter
python CXL/tools/build_video.py --lang zh-dub     # only the English-slides, Chinese-narration version
```
Narration comes from each slide's `<aside class="notes">`. [README_gpt.md](README_gpt.md) describes the Windows offline workflow. See [AUTHORING.md](PCIe/AUTHORING.md) for content conventions.

On Windows, generate an updated detailed edition from `slides/detailed.json` and each chapter's `zh-dub` MP4 and captions. This uses the offline build's Traditional Chinese SAPI voice, Playwright, Chrome, and FFmpeg.

```powershell
python tools/build_detailed_videos.py PCIe CXL
```

The same offline workflow builds the development videos from `development/lessons.json`, `development/spec_examples.json`, and the lab's terminal output. It also writes chapter timestamps for the guide page.

```powershell
python tools/build_development_videos.py
```

## Note
Keep local specification files in `spec/`, which Git ignores. The courses cite the [PCI-SIG baseline](https://pcisig.com/PCIExpress/Spec/Base/_6.4) and the [CXL Consortium specifications](https://computeexpresslink.org/wp-content/uploads/2024/11/CXL-Specification_rev3p2_ver1p0_2024October2_evalcopy.pdf).
These sites are learning aids. Use the official specifications for authoritative requirements.
