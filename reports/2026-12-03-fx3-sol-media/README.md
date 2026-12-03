# FX3 7.02 Open Gate 实录判读

`audit-recording-media` 用 ffprobe 解码输入，独立比较可见帧栅格、MP4/MOV 的 `tkhd` 和 `stsd` 声明，以及 Sony XML 的 `VideoLayout`。本地真编码对照覆盖 3840×2160、3840×2560 和 4224×2816。公开 FX6 6.02 样片已通过整片验收，472 帧均为 3840×2560，sidecar 仍声明 3840×2160。经典 FX3 的 Open Gate 原片仍缺独立复核。 [整片回执](public-original-receipt.json)

## 入口

此前 Phase 70 的 `audit-proxy-clipname` 检查合成的 Sony sidecar 与主录/代理模型，Phase 122 的 `audit-mxf-mp4-tally` 检查合成的格式桥接契约。新命令沿用 firmware lab CLI，直接接受本地视频或裸流。 [Phase 70](../2026-11-14-phase70-proxy-clipname-xml-sidecar-auditor/README.md) · [Phase 122](../2026-11-14-phase122-mxf-mp4-ptpv2-tally-auditor/README.md)

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=outputs/fx3-firmware-lab \
  python3 -m fx3_firmware_lab audit-recording-media /path/to/T9287.MP4 \
  --sidecar /path/to/T9287M01.XML --role main --full-scan
```

- `input_sha256` 和 `input_size_bytes` 绑定实际读取的文件字节，SHA-256 按块计算。读取到的 Sony XML 也有单独的字节数和指纹。`--input-scope prefix` 标注调用者有意提供的原文件前缀。
- `video_stream.decode` 按 ffprobe 实际解出的帧统计尺寸和帧数。默认读取开头至多 64 个包，可用 `--sample-packets` 调整。`--full-scan` 将所选视频流读至 EOF，帧数比对优先使用 `nb_frames`。对于逐行 AVC MXF，时间基和平均帧率恰为倒数时，可用轨道时长的编辑单元数核对。ffprobe 的流字段、像素宽高比和旋转另列。多视频轨需用 `--stream INDEX` 选定。 [ffprobe 文档](https://ffmpeg.org/ffprobe.html) · [FFmpeg MXF demuxer](https://ffmpeg.org/doxygen/trunk/mxfdec_8c_source.html)
- 全扫描遇到诊断、零帧、已知帧数不符或调用者声明的前缀时返回非零，仍保留已解码的帧统计。`unconfirmed_frame_count` 表示解码读至 EOF、退出码为零，但缺可比对的声明帧数。`passed` 要求无诊断且帧数吻合，范围是所提供文件内选定的视频流。
- `container` 给出 demuxer 及可用的 brand 字段。对 BMFF 文件，工具用轨道 ID 对应 `tkhd` 显示尺寸和各 `stsd` 视觉样本条目。容器声明采用独立的二进制读取。 [FFmpeg MOV demuxer](https://ffmpeg.org/doxygen/trunk/mov_8c_source.html)
- `sony_xml` 可通过参数指定，也会按同目录同片名的 `<stem>M01.XML` 查找，匹配忽略大小写。尺寸、机身标识、录制入口、采集色彩描述和 `MonitoringDescriptions` 都是文件声明。识别 FX6 XML 中的 `Device/Element@software`，保留旧侧车的 `Device@ver`。同名匹配仅说明命名关系。`raster_comparison` 的 `null` 表示相应声明缺失或不可读。
- `--role main` 由调用者依据素材来源声明。`monitor`、`proxy` 和默认的 `unknown` 不给出主录栅格证据。3840×2560 与 4224×2816 是已报道的栅格候选。传感器实际覆盖、机身型号和固件、监看或机内回放几何都需要独立证据。`--full-scan` 的范围是所选视频流。

## 本地实测

以下对照片段由 FFmpeg 本地生成，视频留在 `agent-governor` 临时目录。已有回执记录首次对照，当前脚本也覆盖输入指纹和全扫描退出状态。 [首次对照回执](control-receipt.json)

| 对照 | 实测结果 |
| --- | --- |
| UHD AVC 原片配 3∶2 XML | 解出 4 帧 3840×2160，`tkhd`、`stsd` 均为 2160 高，XML 的 2560 高判为不一致。 |
| 3840×2560 AVC，容器字段和 XML 均留 2160 高 | 解出 4 帧 3840×2560，三处声明均判为不一致。测试只改生成文件的两个容器字段。 |
| 改名为 `.MP4` 的 Matroska 监看样例 | 识别为 Matroska/WebM demuxer，解出 3840×2560，主录证据为否。 |
| 4224×2816 HEVC 裸流 | 解出 4 帧 4224×2816，demuxer 为 HEVC。 |
| 混合栅格、双视频轨、伪 `.MP4` | 混合栅格单独标记。双轨要求指定索引，指定后校对选定轨的容器头。伪 `.MP4` 被拒绝。 |
| 声明 5 帧、实际可解 4 帧 | 旧 CLI 返回 0，更新后返回 1，保留 4 帧的栅格观察并标记全扫描失败。另有截断码流和显式前缀对照，均返回 1。 |

复跑需要带 libx264 与 libx265 的 FFmpeg 和同套 ffprobe。在仓库根目录运行，结果写入唯一临时目录。

```sh
media_scratch="$(agent-governor scratch --topic fx3-sol-media-controls --unique)"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=outputs/fx3-firmware-lab \
  python3 reports/2026-12-03-fx3-sol-media/verify_controls.py "$media_scratch" \
  > "$media_scratch/control-receipt.json"
```

## 发布者证据

- 11 月 24 日经典 FX3 `ILME-FX3` 7.02 报告列出 `YM_1701.MP4`、`YM_1702.MP4` 和 `YM_1702M01.XML` 的完整 SHA-256。原报告说明原始录像未随文提供。本轮按片名、哈希和项目素材核对，未找到能与这些哈希相互印证的媒体或 XML，因此这两段的解码与视野结果仍归该报告。 [11 月 24 日原报告](https://github.com/ArcaneLantern/fx3-open-gate-test/blob/924b16ecc5bf6087f668023252ff0266d546ea23/FX3-UPSTREAM-TEST-REPORT-2026-11-24.md)
- Titu63 在 12 月 2 日报告 ILME-FX3 7.02 的 T9283、T9285、T9286（23.976p）和 T9287（25p）皆为 3840×2560，MP4 轨头与样本条目一致，四段均通过视频解码。作者在 NTSC 三段下记录 Sony XML 仍报 3840×2160，在 PAL 段下记录 T9287 为 552 帧、22.08 秒。3∶2 取景观察也来自该作者。评论正文和该 issue 的评论列表未提供原片下载链接。本地工作树和 `Projects/Mac` 范围内也未找到对应片号的媒体。 [12 月 2 日原帖](https://github.com/ArcaneLantern/fx3-open-gate-test/issues/15#issuecomment-7357680924) · [评论 API](https://api.github.com/repos/ArcaneLantern/fx3-open-gate-test/issues/15/comments)
- 同日的回放报告另有一份公开附件。检查其 ZIP 目录得到 341 项，常见视频、裸流和嵌套 ZIP 扩展名均无匹配。11 月 29 日的 4224×2816 与 12 月 2 日的机内回放也只采用发布者报告，本线结果仅覆盖文件解析。 [回放报告及附件](https://github.com/ArcaneLantern/fx3-open-gate-test/issues/20) · [4224×2816 发布者记录](https://github.com/ArcaneLantern/fx3-open-gate-test/issues/13)

## 公开 FX6 样片前缀

从发布者链接重新读取 ZIP 的前 12 MiB，解压出首个成员 `THICCFX6-0143.MXF` 的 14,003,122 字节前缀。该前缀 SHA-256 为 `fffba72da452ee1393513867b71829b19f3b94c56f7aee899e2fc8a57ee3c69b`，与项目先前记录一致。Sony `ILME-FX6V` 6.02 和原文件 472 帧是发布者标注。文件已读部分的指纹只绑定该前缀。 [发布者报告](https://github.com/ArcaneLantern/fx6-open-gate-test/issues/2) · [公开样片](https://drive.google.com/file/d/14EGkxqqqSgyiey3yXhSgbRKi45BtQPVk/view) · [项目先前记录](../2026-12-03-fx3-fx6-research-direction/README.md)

| 本轮 CLI | 实际结果 |
| --- | --- |
| `--input-scope prefix --sample-packets 6` | 退出码 0，6 帧均为 3840×2560、H.264 High 4:2:2 Intra、10-bit，轨道帧率 24000/1001。 |
| `--input-scope prefix --full-scan` | 退出码 1，解出 10 帧 3840×2560，随后遇到截断前缀的解码诊断。MXF 轨道声明 472 个编辑单元，全扫描失败。 |

回执中解码器对象地址已省略。复跑用公开 HTTP Range，无需账户。文件和解压产物保留在唯一临时目录。 [公开样片回执](public-prefix-receipt.json)

```sh
media_scratch="$(agent-governor scratch --topic fx3-sol-media-public --unique)"
curl -fLsS --retry 2 --max-time 180 --range 0-12582911 --max-filesize 12582912 \
  -o "$media_scratch/asset.zip.part" \
  'https://drive.usercontent.google.com/download?id=14EGkxqqqSgyiey3yXhSgbRKi45BtQPVk&export=download&confirm=t' && \
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=outputs/fx3-firmware-lab \
  python3 reports/2026-12-03-fx3-sol-media/verify_public_prefix.py "$media_scratch/asset.zip.part" \
  > "$media_scratch/public-prefix-receipt.json"
```

## 公开 FX6 样片整片复核

复用总控下载并通过 ZIP CRC 的两个完整成员，独立重算哈希和 CRC。MXF 前 14,003,122 字节也复现了此前的前缀 SHA-256。下表的 SHA-256 分别绑定整个 MXF 和整个 XML。 [发布者报告](https://github.com/ArcaneLantern/fx6-open-gate-test/issues/2) · [公开 ZIP](https://drive.google.com/file/d/14EGkxqqqSgyiey3yXhSgbRKi45BtQPVk/view) · [整片回执](public-original-receipt.json)

| ZIP 成员 | 字节 | CRC32 | 完整 SHA-256 |
| --- | ---: | --- | --- |
| `THICCFX6-0143.MXF` | 602,286,128 | `a18ed79c` | `095c38ad75f3ff9782c08a5eed2bae86889e3d0661802167874ab3fae3bbe06d` |
| `THICCFX6-0143M01.XML` | 3,415 | `116d3bac` | `01a2afb50af8057dc34430ef4728bae1768127111dc19b99f3bec8965e23035c` |

- **视频和音频。** CLI 全扫描解出 472 帧，均为 3840×2560，匹配 MXF 的 472 个编辑单元。画面为逐行 H.264 High 4:2:2 Intra、`yuv422p10le`、24000/1001 fps，SAR 1∶1，DAR 3∶2。独立 FFmpeg 在 `-xerror -err_detect explode` 下解码视频和全部音轨，退出码 0，最终计数 472 帧、19.686333 秒。八条音轨均为单声道 PCM 24-bit、48 kHz。
- **时序。** 用 ffprobe 导出首视频轨的 `packet=pts,duration,flags`。472 个包都带关键标志，PTS 从 0 到 471，相邻差值和每包时长均为 1 个 `1001/24000` 秒时间单位。该结果与总控独立复核一致。
- **Sony XML。** 侧车声明 `ILME-FX6V`、`Device/Element@software=6.02`、`DIRECT`、472 帧、8 个音频通道，视频规格仍写 `AVC_3840_2160_H422IP@L51`、3840×2160、16∶9。采集标签为 `s-log3-cine` 和 `s-gamut3-cine`，编码矩阵标签为 `rec709`。这些字段记录文件声明和来源，整片视频解码确认的是 3840×2560。
- **像素和监看边界。** 从严格解码的第 30、200、400 帧（从 0 起算）提取 10-bit Y 平面。比较从第 0 行和第 2304 行起各 256 行，横纵每 8 像素取一点，每帧 15,360 对。两行带的 Pearson 相关系数分别为 0.201、0.174、−0.417。将顶部样本复制后交替加减一个 10-bit 码值并钳位到 0–1023，正对照的相关系数均大于 0.999。计算与总控独立抽检一致。这三帧在 2160 行之后都有亮度变化，未观察到指定顶部行带在底部重复。结论限于该 FX6 样片与抽检范围。传感器读出覆盖、其他几何缺陷、机身 LCD 或外部监看的表现仍需各自取证，经典 FX3 和恢复行为也无本轮实测。

在仓库根目录以已解包的两个完整成员复跑。脚本仅在临时目录存放抽样亮度数据，回执记录文件指纹和汇总测量。

```sh
media_scratch="$(agent-governor scratch --topic fx3-sol-media-full --unique)"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=outputs/fx3-firmware-lab \
  python3 reports/2026-12-03-fx3-sol-media/verify_public_original.py \
  /path/to/THICCFX6-0143.MXF /path/to/THICCFX6-0143M01.XML "$media_scratch" \
  > "$media_scratch/public-original-receipt.json"
```
