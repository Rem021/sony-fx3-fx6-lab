# FX3 上的 FX6 菜单适配：截至 2026-12-03 的进度与研发方向

**主线选定为固定 FX3 7.02 平台，在 QEMU 里让 FX6 6.01 菜单实际控制一项 FX3 拍摄参数。首项选快门角度。** 菜单往返已有逐帧记录，原厂 FX3 支持快门角度，固定帧率下还有可独立计算的预期曝光时间。三项条件让我们能准确判断一次选择究竟只改变了屏幕、到达了 FX3 端，还是进一步改变了拍摄输出。[Sony 快门模式说明](https://helpguide.sony.net/ilc/2210/v1/en/contents/TP1001690662.html)

## 项目实际走到哪里

| 取证位置 | 截至盘点时的进度 | 证据范围 |
|---|---|---|
| 远端 main，`ef16d615f`（11 月 25 日） | 功能已到 Phase 383、Stage 88、Round 81，最近两次主线提交调整协作规则。 | Stage 88 是确定性软件协同仿真。Round 28–81 累计记录 162 次 QEMU 运行、108 个 PNG。本次逐文件做 SHA-256，得到 4 种内容，各出现 27 次。首页合成图和透明层可检验渲染回归，仅凭这批图无法识别各项功能的执行结果。[Phase 383](../2026-11-21-phase383-vm-stage88-flexexp-shutterangle-activeibis-catalyst-photocap-srt-hil/README.md) · [Round 81 图像说明](../2026-11-21-round81-pixelmap-monitor-recallhold-hdmi-recctrl-qemu/README.md) |
| 待合并成果 | PR #13 到 Stage 89、Round 82。本地整合分支 `6f9d25b0b` 包含 Phase 387 和 Wave 88。独立工作树分别保有 Phase 386、Wave 89、Phase 388（Stage 90）、Phase 389（第 28 次台架预检）。 | 分支包含关系按提交核对。预检记录的是台架准备状态。把各分支最高编号拼在一起会高估已集成的范围。[PR #13](https://github.com/Rem021/sony-fx3-fx6-lab/pull/13) |
| 11 月 21 日留存的菜单运行 | 同一次启动从拍摄 HUD 进 BIG6、全菜单、二级和三级，再回 BIG6、HUD，重新进入全菜单。三次运行共留 29 张检查点图。 | 本次从本地留存的 `closed` 与 `replay-hud` 逐项比对，12 个帧哈希一致。原运行的 PNG 第 3/10、2/11、5/12 步分别一致。第 12/13 步按键回调成功、画面也相同，所以这一按键不能算页面变化。逐步回执保存在研究工作树的 `work/retained/fx6-menu-session-20261121/`，未随主线分发。[公开的菜单基线](../../outputs/fx6-native-presenter-closure/README.md) |
| 参数与成片 | Round 7c 已在同一会话看见选中 S-Cinetone 后的菜单字形变化。Round 29 找到 11 个 libmpr 符号，测试代码把快门设为固定 180°，并写出一个 640 字节的 MXF 命名样本。 | 代码直接写入三段固定标记并完成文件收尾。现有回执可验证菜单选择和临时文件生命周期，尚缺 FX3 拍摄端独立读回，也缺由这一操作产生的可解码画面。[Round 7c](../../outputs/fx6-native-presenter-closure/README.md) · [Round 29 参数与文件实现](../../outputs/fx6-native-presenter-closure/libgrm-fbinit9.c#L802-L868) |

本次在上述 main 基线重跑 Milestone 375 的 clean-room 检查，结果为 6/6，安全检查离线 159/162，`ready_attach=False`。该命令复核本地模型与归档记录。此次没有新启动 QEMU 或连接相机。既有实机通信记录只达到受限信息读取和端口返回；同一物理 FX3 上的 FX6 菜单、机身控制交接、独立恢复和录制回放仍缺回执。[主线验证入口](../../Makefile#L189-L191)

## 网上新证据怎样影响选择

- **原厂拍摄起点。** Sony 当前列经典 FX3 为 7.02、FX3A 为单独发布的 2.02，均于 3 月 17 日发布。FX3 已有 BIG6 和快门角度，实际拍摄可直接使用 HOME、电影 Fn、My Menu；外部监看和控制可按 Monitor & Control 的机型表核项。研发要验证的是来自 FX6 菜单的一次操作能走多远。SDK 提供的状态或 OSD 可供以后对照，但读值能力仍须按机型与模式确认。[FX3 更新](https://www.sony.com/electronics/support/software/00298561) · [FX3A 下载页](https://www.sony.com/electronics/support/product/ilme-fx3a/downloads) · [原厂 HOME](https://helpguide.sony.net/ilc/2210/v1/en/contents/TP1002071061.html) · [M&C 矩阵](https://helpguide.sony.net/promobile/mc/v1/en/contents/supported_camera.html) · [Sony SDK](https://support.d-imaging.sony.co.jp/app/sdk/en/)
- **FX6 的版本差异。** Sony 11 月 5 日发布 6.02，修复双卡并录时一个卡槽出错可能连带另一槽停止录制的问题。现有菜单运行的供体仍是 6.01。保留这条可复现基线，将 6.02 的卡槽故障行为另行标注。FX5 使用 BIONZ XR2 和不同的堆栈传感器，其 Open Gate 可作成片规格参照，公开资料不足以推导 FX3 的移植兼容性。[FX6 更新](https://www.sony.com/electronics/support/software/00259043) · [FX5 官方规格](https://electronics.sony.com/imaging/cinema-line-cameras/all-cinema-line-cameras/p/ilmefx5b)
- **同代机身已出现可核对的 3:2 录片。** 11 月 24 日 FX3 7.02 测试者给出 3840×2560 片段的哈希、解码帧数和固定机位的照片视野对照；早期文件的部分 MP4 字段仍标 2160。11 月 29 日另有 4224×2816 的条件性成功，同时出现重启和不可解码文件。12 月 2 日有 FX3A 2.02 的 25p 录制自报。这些结果分别属于对应机身、模式和测试者。本次检索到的材料尚不能确认经典 FX3 的机内 LCD 和拍摄链已由 FX6 菜单接管。[FX3 原片测量报告](https://github.com/ArcaneLantern/fx3-open-gate-test/blob/924b16ecc5bf6087f668023252ff0266d546ea23/FX3-UPSTREAM-TEST-REPORT-2026-11-24.md#field-of-view-not-just-pixel-count) · [FX3 测试者记录](https://github.com/ArcaneLantern/fx3-open-gate-test/issues/15) · [FX3A 测试者记录](https://github.com/ArcaneLantern/fx3-open-gate-test/issues/8#issuecomment-7347268091)
- **外部样片可以独立检验。** 对测试者标为 FX6 6.02 的 THICCFX6-0143，只取公开 ZIP 的前 12 MiB。本机读到 14,003,122 字节 MXF 前缀，ffprobe 识别 H.264、3840×2560、10-bit 4:2:2、24000/1001 fps，ffmpeg 解出前 6 帧。前缀 SHA-256 为 `fffba72da452ee1393513867b71829b19f3b94c56f7aee899e2fc8a57ee3c69b`。这里只验了片头和六帧；机身型号及版本来自提供者，也没有据此测量整片、传感器视野或长录稳定性。[公开测试样片](https://drive.google.com/file/d/14EGkxqqqSgyiey3yXhSgbRKi45BtQPVk/view)

## 下一项验收：从菜单选择到 FX3 读回

1. **固定条件。** 沿用既有 FX3 7.02 内核和设备配置、FX6 6.01 菜单及既有输入校验。设普通电影、手动曝光、Angle、24000/1001 fps。记录初始值，在同一菜单依次选 180°、90°、180°，另做一次进入后取消。每步保留输入、画面与菜单状态。
2. **验证参数到达。** 在与菜单和兼容层变量独立的 FX3 参数接收组件读取实际接受的角度或曝光时间，同时记录读值来源、单位及量化精度。名义时间由“角度 ÷ 360 × 帧周期”得出，180° 约 20.854 ms，90° 约 10.427 ms。选择、恢复及取消三个结果均须与读回匹配。若回执只到兼容层，记录最后可观测组件，优先补这个组件的读回。
3. **分清软件和拍摄结论。** 软件验收交付一份能复跑的逐步记录，包括原始帧哈希、接收端读值和失败样例。将来验证光学效果时，另取固定帧率、光圈、ISO、照明和运动速度的成对原片，解码对比运动模糊。两份写有不同快门值的元数据，本身不足以测得传感器积分时间。

优先级由这个实验的结果决定。若 FX3 端能随菜单变化并恢复，再把同一方法用于第二项参数；若只能重现界面变化，就集中解决参数交接。Open Gate 保留作公开原片和画质方法的对照。实机跨机型整分区刷写及 USB/SD 烧录仍遵循项目 NO-GO 约束。[项目规则](../../AGENTS.md)
