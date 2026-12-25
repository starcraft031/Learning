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

## Regenerating videos
```
pip install edge-tts playwright      # plus ffmpeg on PATH and Google Chrome installed
python PCIe/tools/build_video.py                  # all PCIe chapters: zh, en and zh-dub
python CXL/tools/build_video.py 05-hdm-decoders   # one chapter
python CXL/tools/build_video.py --lang zh-dub     # only the English-slides, Chinese-narration version
```
Narration comes from each slide's `<aside class="notes">`. [README_gpt.md](README_gpt.md) describes the Windows offline workflow. See [AUTHORING.md](PCIe/AUTHORING.md) for content conventions.

## Note
Keep local specification files in `spec/`, which Git ignores. The courses cite the [PCI-SIG baseline](https://pcisig.com/PCIExpress/Spec/Base/_6.4) and the [CXL Consortium specifications](https://computeexpresslink.org/wp-content/uploads/2024/11/CXL-Specification_rev3p2_ver1p0_2024October2_evalcopy.pdf).
These sites are learning aids. Use the official specifications for authoritative requirements.
