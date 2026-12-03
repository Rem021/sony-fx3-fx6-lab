# FX3 7.02 Open Gate 实录判读

本线新增 `audit-recording-media`。它用 ffprobe 解码输入，独立比较可见帧栅格、MP4/MOV 的 `tkhd` 和 `stsd` 声明，以及 Sony XML 的 `VideoLayout`。本地真编码对照覆盖 3840×2160、3840×2560 和 4224×2816。12 月 2 日四段 FX3 原片仍缺本线独立复核。

## 入口

此前 Phase 70 的 `audit-proxy-clipname` 检查合成的 Sony sidecar 与主录/代理模型，Phase 122 的 `audit-mxf-mp4-tally` 检查合成的格式桥接契约。新命令沿用 firmware lab CLI，直接接受本地视频或裸流。 [Phase 70](../2026-11-14-phase70-proxy-clipname-xml-sidecar-auditor/README.md) · [Phase 122](../2026-11-14-phase122-mxf-mp4-ptpv2-tally-auditor/README.md)

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=outputs/fx3-firmware-lab \
  python3 -m fx3_firmware_lab audit-recording-media /path/to/T9287.MP4 \
  --sidecar /path/to/T9287M01.XML --role main --full-scan
```

- `video_stream.decode` 按 ffprobe 实际解出的帧统计尺寸和帧数。默认读取开头至多 64 个包，`--full-scan` 将所选视频流读至 EOF，并在容器有声明帧数时提供对照。扫描错误或零帧时返回非零状态。ffprobe 的流字段、像素宽高比和旋转另列，多视频轨需用 `--stream INDEX` 选定。 [ffprobe 文档](https://ffmpeg.org/ffprobe.html)
- `container` 给出 demuxer 及可用的 brand 字段。对 BMFF 文件，工具用轨道 ID 对应 `tkhd` 显示尺寸和各 `stsd` 视觉样本条目。容器声明采用独立的二进制读取。 [FFmpeg MOV demuxer](https://ffmpeg.org/doxygen/trunk/mov_8c_source.html)
- `sony_xml` 可通过参数指定，也会按同目录同片名的 `<stem>M01.XML` 查找，匹配忽略大小写。XML 尺寸、机身标识和 `MonitoringDescriptions` 都是文件声明。同名匹配仅说明命名关系。`raster_comparison` 的 `null` 表示相应声明缺失或不可读。
- `--role main` 由调用者依据素材来源声明。`monitor`、`proxy` 和默认的 `unknown` 不给出主录栅格证据。3840×2560 与 4224×2816 是已报道的栅格候选。传感器实际覆盖、机身型号和固件、监看或机内回放几何都需要独立证据。`--full-scan` 的范围是所选视频流。

## 本地实测

所有片段由 FFmpeg 本地生成，视频留在 `agent-governor` 临时目录。回执含输入 SHA-256、实际解码尺寸和比对字段。 [对照回执](control-receipt.json)

| 对照 | 实测结果 |
| --- | --- |
| UHD AVC 原片配 3∶2 XML | 解出 4 帧 3840×2160，`tkhd`、`stsd` 均为 2160 高，XML 的 2560 高判为不一致。 |
| 3840×2560 AVC，容器字段和 XML 均留 2160 高 | 解出 4 帧 3840×2560，三处声明均判为不一致。测试只改生成文件的两个容器字段。 |
| 改名为 `.MP4` 的 Matroska 监看样例 | 识别为 Matroska/WebM demuxer，解出 3840×2560，主录证据为否。 |
| 4224×2816 HEVC 裸流 | 解出 4 帧 4224×2816，demuxer 为 HEVC。 |
| 混合栅格、双视频轨、伪 `.MP4` | 混合栅格单独标记。双轨要求指定索引，指定后校对选定轨的容器头。伪 `.MP4` 被拒绝。 |

复跑需要带 libx264 与 libx265 的 FFmpeg 和同套 ffprobe。在仓库根目录运行，结果写入唯一临时目录。

```sh
media_scratch="$(agent-governor scratch --topic fx3-sol-media-controls --unique)"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=outputs/fx3-firmware-lab \
  python3 reports/2026-12-03-fx3-sol-media/verify_controls.py "$media_scratch" \
  > "$media_scratch/control-receipt.json"
```

## 发布者证据

- Titu63 在 12 月 2 日报告 ILME-FX3 7.02 的 T9283、T9285、T9286（23.976p）和 T9287（25p）皆为 3840×2560，MP4 轨头与样本条目一致，四段均通过视频解码。作者在 NTSC 三段下记录 Sony XML 仍报 3840×2160，在 PAL 段下记录 T9287 为 552 帧、22.08 秒。3∶2 取景观察也来自该作者。评论正文和该 issue 的评论列表未提供原片下载链接。本地工作树和 `Projects/Mac` 范围内也未找到对应片号的媒体。 [12 月 2 日原帖](https://github.com/ArcaneLantern/fx3-open-gate-test/issues/15#issuecomment-7357680924) · [评论 API](https://api.github.com/repos/ArcaneLantern/fx3-open-gate-test/issues/15/comments)
- 同日的回放报告另有一份公开附件。检查其 ZIP 目录得到 341 项，常见视频、裸流和嵌套 ZIP 扩展名均无匹配。11 月 29 日的 4224×2816 与 12 月 2 日的机内回放也只采用发布者报告，本线结果仅覆盖文件解析。 [回放报告及附件](https://github.com/ArcaneLantern/fx3-open-gate-test/issues/20) · [4224×2816 发布者记录](https://github.com/ArcaneLantern/fx3-open-gate-test/issues/13)
