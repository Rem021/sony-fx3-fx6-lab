# FX6 拍摄色彩链的原始素材核验

2026-12-03。两份公开 FX6 机内 XAVC-I 和一张有拍摄说明的色卡 TIFF 已复算。所查来源未提供可逐帧配对的同机、同景、同曝光 RAW 与机内主录。实测覆盖文件的范围标记、解码码值与 TIFF 的数值网格。FX6 的真实采集范围、ISP 及其在 FX3 上的等价性仍待验证。

## 实际读取的素材

| 素材 | 来源和实测 | 可用范围 |
| --- | --- | --- |
| Optyczne `SFX6_-_film1.MXF` | 作者提供的 270,590,512 字节机内样片。现有 CLI 全解码 208 帧、4096×2160、50 fps、4.16 秒，H.264 High 4:2:2 Intra、10-bit。作者标为 S-Log3，下载文件没有对应 M01 XML。抽检第 1 秒画面为室外街景。 [拍摄者样片页](https://www.optyczne.pl/50.5-Inne_testy-Sony_FX6_-_test_kamery_Podsumowanie_i_filmy_przyk%C5%82adowe.html) | 标准尺寸 S-Log3 主录的容器、码流及像素对照。缺同场 RAW、色卡及此片独立可证的 EI、白平衡和色域设置。 |
| 项目 `THICCFX6-0143.MXF` 与 M01 | 两个文件的 SHA-256 与既有整片回执一致。发布者与 XML 指向 FX6V 6.02。实解 472 帧、3840×2560、10-bit 4:2:2。XML 声明 `s-log3-cine`、`s-gamut3-cine` 和 `CodingEquations=rec709`。抽检画面是玩具与切割垫。[发布者及其测试片](https://github.com/ArcaneLantern/fx6-open-gate-test/issues/2) · [PR #20 整片回执](https://github.com/Rem021/sony-fx3-fx6-lab/blob/133c177d3e2dd0c3e69e15a6d8f61e26b2471156/reports/2026-12-03-fx3-sol-media/public-original-receipt.json) | 对照主录解码与同名 XML 声明。场景无已定标色卡，也缺同场 RAW。 |
| Laposi `SONY_FX6_RAW_SG3C_SLOG3.tif` | 作者称测试用了统一光路、18% 灰对齐及首档 Base ISO，现场有 3200 K 主光和 5500 K 背景。FX6 下载目录有单帧 TIFF、参考 JPEG 与 LUT，未见相机原始 MXF 或 RAW 录像。下载的 TIFF 为 4096×2160、三通道 RGB16、无 ICC。 [研究方法](https://davidlaposi.com/camera-study/) · [FX6 发布目录](https://drive.google.com/drive/folders/1OWgOXkFmFS_xwTryIVcnn3wap_tqtJSs) | 有工具可独立复算的色卡导出码值。此文件欠缺关联的原始片号、机内元数据和导出映射，无法把数值归给某个机内阶段。 |

同场 RAW 对照中，CineD 的 ISO 800 实验最接近所需素材。作者给出 FX6 XAVC-Intra 与 Shogun 7 ProRes RAW HQ 的曝光和降噪设置，并说明 RAW 经 Premiere 15.2 显影到 S-Gamut3.Cine/S-Log3。公开文章提供图表和处理后图像，未见可下载的两端相机文件。Optyczne 的 Stouffer 阶梯实验也只公开分析和波形，独立样片下载页未标出对应阶梯原件。Filmplusgear 分开拍了 50p、ISO 12800 的 XAVC 与 25p、ISO 800 的外录 RAW，抽查下载链接另有 HTTP 404。以上素材不能互作配对。 [CineD 原实验](https://www.cined.com/sony-fx6-lab-test-external-prores-raw-vs-internal-xavc-intra/) · [Optyczne 阶梯实验](https://www.optyczne.pl/50.3-Inne_testy-Sony_FX6_-_test_kamery_U%C5%BCytkowanie.html) · [Filmplusgear 作者清单](https://filmplusgear.com/sony-fx6-test-files-for-download/)

## 输入域和像素复核

两份 MXF 在 ffprobe 9.1 中均显示 `color_range=tv`、`color_space=bt709`。两份无重编码提取的首个 AVC access unit 则均显示 `color_range=pc`。`trace_headers` 实读 SPS 的 `video_full_range_flag=1`，色原、传递和矩阵字段均为 2（unspecified）。每个 MXF 与自身裸流首帧解码均保留 `yuv422p10le`，原生像素逐字节相等。两段首帧 Y 码值分别为 173–898 和 70–653，均落在 64–940 内，场景极值不足以判定电平映射。实际进入 RGB 的映射仍要用已知灰阶或版本与参数明确的显影路径验证。EBU 的 FX6 S-Log3 全范围输入案例属于其自身测试条件。[EBU 电平案例](https://tech.ebu.ch/docs/other/r103cs.pdf)

在 Laposi 色卡 TIFF 的原始 RGB 像素上，24 个色块各取中心 24×24 窗口。右侧中性色阶自左至右的 G 中位数为 38784、35776、32448、27776、22656、16704。26,542,080 个原始 RGB 分量的低六位全为零，所以该导出占据 16-bit 容器的 10-bit 等间隔网格。这个结果只说明导出文件的数值网格。Sony S-Log3 的 18% 灰参考是 10-bit code 420。未知 TIFF 导出映射、灰卡实际位置与光线误差时，不用它反推机内曲线或 ADC 位深。 [Sony S-Log3 技术说明](https://www.sony.jp/ls-camera/knowledge/pdf/TechnicalSummary_for_S-Gamut3Cine_S-Gamut3_S-Log3_V1_00.pdf)

## 仍缺的观测

- 感光、模拟增益、黑电平和高光剪切需要同机 RAW 灰阶或曝光序列，以及可记录版本和参数的 RAW 显影结果。不同 EI、ND 或白平衡时的独立拍摄无法用一条变换消除曝光差。
- 去马赛克、时空降噪、锐化、镜头与白平衡需要同一帧的 RAW 与 XAVC，保留共同画面坐标、镜头及曝光，验证 RAW 解码器自身的处理。单张色卡只覆盖空间采样的端点。
- 机内矩阵、色域、色调及录制电平需要已知照明、已知曝光的真实色卡主录和同机 RAW 参考。先固定解码与范围，再分别比较线性灰阶、色块和近剪切区，验证应使用不同曝光或保留色块。既有项目的 ACES 表与矩阵是单段资产，无法补齐实拍输入。
- FX3 上的验证还需该机在目标配置下的真实主录，以及同一测试条件下的 FX6 参考和 FX3 原厂对照。监看 LUT 或匹配后的 TIFF 有独立用途，无法代替上述实拍文件。

## 复算

从仓库根目录运行。需要 Python 3.11 或更新版和带 `trace_headers` 的 FFmpeg/ffprobe。用上文原发布者提供的文件，依次传 Optyczne MXF、项目 MXF、Laposi TIFF。代码使用各文件名作为测量标签，复算时保留原文件名。

```sh
report_dir=reports/2026-12-03-fx3-fx6-research-direction/fx6-color-input
color_scratch="$(agent-governor test-dir --topic fx6-color-input --unique)"
python3 -B "$report_dir/measure_inputs.py" "$color_scratch" \
  /path/to/SFX6_-_film1.MXF /path/to/THICCFX6-0143.MXF \
  /path/to/SONY_FX6_RAW_SG3C_SLOG3.tif > "$color_scratch/measurements.json"
diff -u "$report_dir/measurements.json" "$color_scratch/measurements.json"
```

归档复核使用同版 FFmpeg/ffprobe 9.1，从留存的两个 MXF 和 TIFF 得到逐字节一致的测量 JSON。脚本测量原生解码像素，产物仅含文件、帧指纹、SPS 字段、ROI 坐标与数值等复算记录。不同 FFmpeg 版本可能改变判读字段，需对照源文件指纹、SPS 与首帧指纹。两份 MXF 另以 [PR #20 整片扫描入口](https://github.com/Rem021/sony-fx3-fx6-lab/blob/133c177d3e2dd0c3e69e15a6d8f61e26b2471156/reports/2026-12-03-fx3-sol-media/README.md#入口) 复扫，均与各自回执一致。[复算脚本](measure_inputs.py) · [测量 JSON](measurements.json) · [Optyczne 整片扫描回执](optyczne-fx6-audit.json)
