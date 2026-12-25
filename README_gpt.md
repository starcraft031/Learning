# PCIe / CXL 網站接手紀錄

2026-12-06

## 交付內容

| 課程 | 內容基準 | 章節頁 | 雙語 HTML 投影片 | MP4 | WebVTT |
|---|---|---:|---:|---:|---:|
| [PCIe](PCIe/index.html) | PCI Express Base 6.4 | 12 | 12 | 24 | 24 |
| [CXL](CXL/index.html) | Compute Express Link 3.2 | 13 | 13 | 26 | 26 |
| 合計 | | 25 | 25 | 50 | 50 |

- 新增 [課程入口](index.html)，補齊 17 個缺少的雙語章節頁。新頁面含入門案例、互動步驟、規格導讀、自我檢測及查規格題。CXL 第 05 章另有 2-way、256-byte interleave 計算器，顯示目標及裝置內偏移。
- 補齊 24 份 HTML 投影片，每份 9 張，沿用原本的 1920 × 1080 版型和可切換的雙語講稿。每份新投影片都有對應案例的流程圖。PCIe 第 00 章保留 10 張，修正了 Non-Flit Mode 範例中 ACK 可累積確認的說明，並同步更新網頁、投影片和影片。
- 生成兩站全部的繁中與英文旁白 MP4 和 WebVTT。使用本機 Windows 語音與 FFmpeg CPU 編碼。影片採 1280 × 720、H.264 和 AAC，字幕依每句音訊的長度計時。
- 修正手機章節頁的水平溢出、完成狀態的即時更新，並讓投影片連結沿用頁面語言。各章可分別下載當前語言的字幕。

## 2026-12-07 深化第 04～06 章

- PCIe 04（Data Link Layer）投影片改寫為 13 張，含 Ack／Nak 重送實例；依規格修正後重製影片。
- PCIe 05（Physical Layer 與 LTSSM）章節頁重寫：編碼與頻寬計算器、LTSSM 狀態圖、Equalization 四階段、可互動的 LTSSM 模擬器（含 x8、32 GT/s 等化失敗情境）；新投影片 15 張與中英文影片。
- CXL 05（HDM Decoder）章節頁重寫：IW／IG 編碼、規格範例的 Target 選擇與 HPA→DPA 換算、DPA Skip、多層交錯計算器（HB 1/2/4 路 × Switch 1/2/4/8 路）、Commit 與 Lock On Commit；新投影片 13 張與中英文影片。
- PCIe 06（中斷）投影片改寫為 14 張（INTx swizzle、MSI 排序保證、多向量、MSI-X Table 位址計算），並修正章節頁 MSI-X 圖的 BAR2 位移（18h）；重製影片。
- CXL 06（Link Layer 與 Flit）章節頁重寫：Flex Bus 分層、68B／Standard／LOpt 256B Flit 版面、Protocol ID、Credit 與 Ack、68B LLR 與 256B 實體層重送、ARB/MUX vLSM、Table 6-13 模式協商與互動模型；新投影片 14 張與中英文影片。
- 以上內容皆對照 PCIe 6.4／CXL 3.2 規格文字，並經 codex CLI 審閱後修正。

## 2026-12-19 深化第 07 章至最後一章

- PCIe 07（錯誤、AER、Reset）、08（電源管理）、09（虛擬化）、10（安全性：DOE、SPDM、IDE、TDISP）、11（世代演進與閱讀規格，含頻寬估算器與查規格練習）：章節頁、投影片（多為 14 張）與中英文影片。
- CXL 07（Switch、Pooling、Fabric）、08（Type 3 記憶體裝置）、09（Reset、初始化、電源）、10（RAS）、11（IDE 與 TSP，含 TE State 存取控制模擬器）、12（版本演進、效能與 Compliance，含頻寬／未完成請求估算器與 Compliance Mode DOE 流程）：章節頁、投影片與中英文影片。
- 修正 PCIe 11：NVMe 讀取的資料是 SSD 送出的 MWr（不是 CplD），上限約 14.4 GB/s。
- 以上內容皆對照 PCIe 6.4／CXL 3.2 規格文字，並經 codex CLI 審閱後修正。

## 2026-12-21 英文畫面＋中文配音版影片

- 25 章各新增一部 `videos/<slug>.zh-dub.mp4` 與字幕 `.zh-dub.vtt`：畫面是英文投影片，旁白和字幕沿用中文講稿，方便對照規格原文的英文術語。
- 章節頁影片上方新增「影片版本」切換：中文、英文、英文畫面・中文配音。選擇依頁面語系分別記在瀏覽器，換章時沿用。中文和中文配音版的旁白時間軸相同，切換時保留播放位置。
- edge-tts 每次合成的長度會有些微差異。CXL 00、01、02、06～10 的中文版因此用同一份語音快取重製，讓 25 章的 zh 與 zh-dub 影片長度和字幕檔完全相同。
- `PCIe/tools/build_video.py` 與 `CXL/tools/build_video.py` 新增 `zh-dub` 版本，預設一次產生 zh、en、zh-dub，也可用 `--lang zh-dub` 只產生配音版。離線 SAPI 工具（`tools/build_offline_videos.py`）未支援此版本。若 zh 與 zh-dub 長度不同，建置工具會提示兩者一起重製。

## 開啟課程

直接用瀏覽器開啟 [index.html](index.html)，即可閱讀教材、操作練習、開啟投影片及播放影片。投影片按 `L` 切換語系，按 `N` 開關講稿。

若要在播放器使用字幕，從儲存庫根目錄啟動本機 HTTP。

```powershell
python -m http.server 8000 --bind 127.0.0.1
```

開啟 `http://127.0.0.1:8000/` 後，使用播放器的字幕控制。建議先讀 PCIe 00–05，再進到 CXL 00。

## 離線重製旁白影片

[離線影片工具](tools/build_offline_videos.py) 讀取投影片的 `<aside class="notes">`。使用含繁中及英文 SAPI 語音的 Windows、Python 3.10 以上、Playwright 和 Chrome。FFmpeg 可使用 PATH 上的版本，或由 `imageio-ffmpeg` 提供。也可使用 `--browser msedge`。

```powershell
python -m pip install playwright imageio-ffmpeg
python tools/build_offline_videos.py
python tools/build_offline_videos.py 05-hdm-decoders --site CXL --force
```

影片和字幕都比投影片及其相依資源新時，工具會略過該語言。`--force` 可重製指定章節。需要將語音生成與瀏覽器編碼分開時，先用 `--phase speech`，再用 `--phase encode`，兩次採用相同的章節、語言和快取設定。原站的 `PCIe/tools/build_video.py` 和 `CXL/tools/build_video.py` 仍可用於線上神經語音流程。

## 驗證和 Git

- 用 Chrome 檢查 25 個章節的中英文、390 px 版面、下一章連結、測驗回饋與進度，並驗證 HDM 計算器的邊界值。
- 檢查 226 張投影片的中英文版面與講稿，共 452 個畫面。用本機 HTTP 驗證 50 部影片的播放及字幕載入，並檢查 VTT 時間區間。FFmpeg 也成功解碼 50 部影片的視訊與旁白，MP4 合計約 56 MiB。
- `.gitignore` 排除 `spec/`。本機規格只用於核對章節索引，教材以原創案例及官方來源連結為主。提交前以以下指令確認 Git 未追蹤規格目錄或 PDF。

```powershell
git check-ignore -v spec/
git ls-files -- spec/ '*.pdf'
```

## 主要參考

- [PCI Express Base Specification Revision 6.4](https://pcisig.com/PCIExpress/Spec/Base/_6.4)
- [CXL 3.2 Evaluation Copy](https://computeexpresslink.org/wp-content/uploads/2024/11/CXL-Specification_rev3p2_ver1p0_2024October2_evalcopy.pdf)
- [Linux CXL Driver Theory of Operation](https://docs.kernel.org/driver-api/cxl/theory-of-operation.html)
