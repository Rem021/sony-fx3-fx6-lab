# 用同机位参考照片测量视频画面覆盖率

工具输入一张独立拍摄的、未裁切的参考照片和一帧视频，输出视频有效画面在参考照片坐标中的水平和垂直覆盖率。比如 3:2 照片中央的 16:9 区域被拉成 3:2 录像，画面比例仍然是 3:2，覆盖率仍应是 100% × 84.375%。实跑数据见[对照报告](../../reports/2026-12-03-fx3-frame-coverage/README.md)。

## 运行

需要 Python 3.11 或更新版本、`opencv-python-headless` 和 NumPy。从视频取帧需要 PATH 上的 FFmpeg，生成对照素材还需要 FFmpeg 的 `libx264` 编码器。在已有 Python 虚拟环境中安装依赖即可。传入本地文件，`--reference-source` 和 `--frame-source` 可填写来源链接、文件标识或拍摄条件。

```sh
python -m pip install opencv-python-headless
python -B outputs/fx3-framing/measure_coverage.py reference.jpg \
  --video take.mp4 --frame-index 25 \
  --reference-source '机位 A，3:2 静态照片' --frame-source '机位 A，录像原件' > coverage.json

python -B outputs/fx3-framing/measure_coverage.py reference.jpg \
  --frame-image decoded-frame.png > coverage.json
```

视频取首条非封面视频流。`--frame-index` 是 FFmpeg 依解码输出送入过滤器的零基索引，默认为 0。索引靠后的帧需要顺序解码，结果也记录过滤器处的 PTS（能读取时）。照片和已解码帧使用 OpenCV 读取亮度图。使用 JPG/PNG 等常规可解码图像；RAW 照片需先导出完整画幅的渲染图，再记录导出来源。

- 返回码 `0` 表示 `status: measured`，`coverage.horizontal` 和 `coverage.vertical` 为 0–1 的比例。`1` 表示证据不足，JSON 中 `coverage: null` 并附拒测原因。`2` 表示调用参数或解码错误，诊断写入 stderr。
- 尺寸以解码后朝向计，坐标采用像素边界系。左上角边界为 `(0,0)`，首个像素中心为 `(0.5,0.5)`。`active_frame_edges_px` 和 `projected_photo_edges_px` 的顺序为 `[左, 上, 右, 下]`。以 `photo_xy = frame_xy * scale_xy + offset_xy` 复算投影边界，再与照片矩形取交集并沿各轴除以照片宽、高。
- 通过时，`inliers_px` 记录每对帧/照片关键点的解码像素中心坐标，矩阵和原始投影边界可复算。JSON 同时记录源文件与解码灰度像素 SHA-256、取帧信息、软件版本和质量统计。残差 p95 以缩放后的参考照片工作像素计。

## 质量判据与适用范围

使用互为最近邻且通过距离比筛选的 SIFT 对应点，以 RANSAC 拟合一般仿射，先检验旋转和剪切，再拟合水平、垂直独立正比例缩放与平移。这允许识别非等比拉伸。接受结果需有至少 32 对唯一内点和 55% 的内点率，内点凸包覆盖有效帧至少 45%、分布于至少七个九宫格分区，并在四边 6% 范围内各有至少两个内点。一般仿射与轴对齐模型的角点差须低于照片尺寸的 0.4%，映射中心偏差不超过 2%，向参考照片边界外延最多 0.5%。配准后以 4×4 区块比对两图的局部亮度细节。至少 12 格相关系数达到 0.55、每条外边至少两格达标，至多一格有细节但不一致。阈值是本工具的保守判断条件。

画面边缘近黑且平坦的连续行、列会从录像有效区域扣除。已检出的黑边可朝有效区延伸最多四行或列，以容纳压缩交界的低亮度振铃。参考照片带明显黑边，或推回照片的黑带也可能属于场景时，工具拒测。灰边、彩边、渐变边、很薄的边条或异常暗的场景边缘仍可能使有效区边界不确定。需要完整解码原件和清楚的同机位证据。

适用于固定机位、同一场景、边缘有足够细节且轴对齐配准成立的素材。明显改构图、透视、焦点变化、畸变、局部运动或重复纹理可导致拒测。小幅运动、拍摄距离变化、镜头变焦、电子防抖及后期处理，若产生相同的配准变换，无法仅从这两幅像素判断成因。结论只对当前帧和参考照片的相对画面覆盖有效。对照误差只描述报告中的已知输入。

## 复跑已知对照

```sh
case_dir=$(agent-governor test-dir --topic fx3-framing-controls --unique)
mkdir "$case_dir/fixtures"
python -B outputs/fx3-framing/verify_controls.py "$case_dir/fixtures"
```

对照脚本生成几何已知的 JPG、PNG 和 H.264/MP4 素材，在该目录留下逐例 JSON。通过条件包括覆盖率误差每轴小于 0.2 个百分点、参考照片投影边界误差小于 2 像素，以及拒测例没有覆盖率。
