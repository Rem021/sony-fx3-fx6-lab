# 经典 FX3 上的 FX6 原生专业菜单与拍摄色彩研究（2026-12-03）

**在经典 FX3 7.02 上移植整套 FX6 原生专业电影菜单，以及整套 FX6 拍摄色彩处理，是两个同等目标。** 菜单要能以 FX3 机身按键操作并显示在机身屏幕上。拍摄色彩覆盖 RAW 解读、适配这台 FX3 的机身个体校准、颜色变换、监看和主录。当前 QEMU 方案在固定的 FX3 平台上运行 FX6 应用。实机装载、可靠回到原厂及原片效果仍待证明。[用户对完整 RAW、底层色彩与专业菜单的原话](../../conversations/04-fx3-vm-menu-and-gpe/FX3｜虚拟机菜单修复续接-claude_9e4c5.md#L702) · [FX6 供体与色彩研究](../../work/fx3-color-port-20261027/FX6-donor-assessment-20261103/README.md#L44-L50) · [项目规则](../../AGENTS.md)

## 项目实际走到哪里

| 取证位置 | 截至盘点时的进度 | 证据范围 |
|---|---|---|
| 远端 main，`ef16d615f`（11 月 25 日） | 功能已到 Phase 383、Stage 88、Round 81，最近两次主线提交调整协作规则。 | Stage 88 是确定性软件协同仿真。Round 28–81 累计记录 162 次 QEMU 运行、108 个 PNG。本次逐文件做 SHA-256，得到 4 种内容，各出现 27 次。首页合成图和透明层可检验渲染回归，仅凭这批图无法识别各项功能的执行结果。[Phase 383](../2026-11-21-phase383-vm-stage88-flexexp-shutterangle-activeibis-catalyst-photocap-srt-hil/README.md) · [Round 81 图像说明](../2026-11-21-round81-pixelmap-monitor-recallhold-hdmi-recctrl-qemu/README.md) |
| 待合并成果 | PR #13 到 Stage 89、Round 82。本地整合分支 `6f9d25b0b` 包含 Phase 387 和 Wave 88。独立工作树分别保有 Phase 386、Wave 89、Phase 388（Stage 90）、Phase 389（第 28 次台架预检）。 | 分支包含关系按提交核对。预检记录的是台架准备状态。把各分支最高编号拼在一起会高估已集成的范围。[PR #13](https://github.com/Rem021/sony-fx3-fx6-lab/pull/13) |
| 11 月 21 日留存的 FX6 菜单运行 | 同一次 QEMU 启动从 FX6 拍摄 HUD 经 FX6 BIG6 进入全菜单及二、三级页面，再回 FX6 BIG6 和拍摄 HUD，之后重新进入全菜单。三次运行共留 29 张检查点图。 | 本次从本地留存的 `closed` 与 `replay-hud` 逐项比对，12 个帧哈希一致。原运行的 PNG 第 3/10、2/11、5/12 步分别一致。第 12/13 步按键回调成功、画面也相同，所以这一按键不能算页面变化。逐步回执保存在研究工作树的 `work/retained/fx6-menu-session-20261121/`，未随主线分发。[公开的菜单基线](../../outputs/fx6-native-presenter-closure/README.md) |
| 参数与成片 | Round 7c 已在同一会话看见选中 S-Cinetone 后的菜单字形变化。Round 29 找到 11 个 libmpr 符号，测试代码把快门设为固定 180°，并写出一个 640 字节的 MXF 命名样本。 | 代码直接写入三段固定标记并完成文件收尾。现有回执可验证菜单选择和临时文件生命周期，尚缺 FX3 拍摄端独立读回，也缺由这一操作产生的可解码画面。[Round 7c](../../outputs/fx6-native-presenter-closure/README.md) · [Round 29 参数与文件实现](../../outputs/fx6-native-presenter-closure/libgrm-fbinit9.c#L802-L868) |

本次在上述 main 基线重跑 Milestone 375 的 clean-room 检查，结果为 6/6，安全检查离线 159/162，`ready_attach=False`。该命令复核本地模型与归档记录。此次没有新启动 QEMU 或连接相机。既有实机通信记录只达到受限信息读取和端口返回；同一物理 FX3 上的 FX6 菜单、机身控制交接、独立恢复和录制回放仍缺回执。[主线验证入口](../../Makefile#L189-L191)

## FX6 原生菜单与拍摄色彩的验收范围

以 Sony 的 **ILME-FX6 软件版本 6.0 操作手册**第 84–85 页完整菜单层级为目录。历史原生菜单运行基线记录的是 **FX6 6.01 AppFw**，混合环境使用 **FX3 7.02 内核**。Sony 将 **FX6 6.02** 的本次变更列为双卡同时录制的稳定性修正。下文有 6.02 实拍文件的独立复核，尚缺对应版本的菜单运行回执。[Sony FX6 6.0 完整菜单层级](https://pro.sony/support/res/manuals/5024/c3bfbc891ee0f149e46d142754fd6aa7/50244581M.pdf#page=84) · [FX6 6.01 历史运行基线](../../outputs/fx6-native-presenter-closure/README.md#L1-L5) · [Sony FX6 6.02 发行说明](https://www.sony.com/electronics/support/software/00259043)

| 验收层 | 已有证据 | 仍缺 |
|---|---|---|
| **菜单导航** | 11 月 14 日 Round 19 汇整的 QEMU 画面覆盖拍摄模式可见的 User、Shooting、Project、Paint/Look、TC/Media、Monitoring、Audio、Thumbnail、Technical、Network、Maintenance。Thumbnail 在拍摄模式仅显示灰显列表。早期回执另有 Shooting → ISO/Gain/EI、Cine EI 的 Base Look/LUT 对话框、简中 Status Check 与 Paint/Look → Scene File。11 月 21 日的独立往返档案到「用户 → 基本设定」，可退出至 FX6 拍摄 HUD 后重新进菜单。[11 月 14 日类别与图片](../2026-11-14-round19-fx6-on-fx3-menu-11cat-fullsweep/README.md#L21-L45) · [Round 7 页面运行](../../outputs/fx6-native-presenter-closure/README.md#L31-L37) · [Round 13 画廊](../2026-11-14-round13-fx6-on-fx3-status-4lang-closure/README.md#L42-L46) · [PR #18 的 11 月 21 日档案回执](https://github.com/Rem021/sony-fx3-fx6-lab/blob/91adbcff338dc4b528bb7ee2d62dbbf82f087192/reports/2026-12-03-fx6-paint-look-roundtrip/historical-verification.json) | 手册另列从 User 进入的 Edit User Menu。本次核对的档案缺编辑操作、Thumbnail 在回放模式下的操作、其余子项及各拍摄模式的完整导航。实机按键与屏幕的控制交接仍待证明。[Sony FX6 用户菜单与编辑页](https://pro.sony/support/res/manuals/5024/c3bfbc891ee0f149e46d142754fd6aa7/50244581M.pdf#page=88) |
| **参数生效** | Round 7c 在 QEMU 的 FX6 应用侧提交 S-Cinetone，记录到备份写入和重新进入后的字形变化。12 月 3 日实跑在首键超时，未完成 Paint/Look 往返。[Round 7c 写入与画面](../../outputs/fx6-native-presenter-closure/README.md#L459-L482) · [PR #18 实跑回执](https://github.com/Rem021/sony-fx3-fx6-lab/blob/91adbcff338dc4b528bb7ee2d62dbbf82f087192/reports/2026-12-03-fx6-paint-look-roundtrip/receipt.json) | 仍缺 FX3 拍摄后端独立读到新值、实际应用该值、退出恢复原厂取景以及冷启动后的参数读回。 |
| **硬件适配与个体校准** | 供体研究记录了 ND、SDI 等硬件差异及部分平台结构比对。外部经典 FX3 Open Gate 案例另指出读出窗口变更会涉及坏点坐标复验。[供体与 FX3 接口边界](../../work/fx3-color-port-20261027/FX6-donor-assessment-20261103/README.md#L36-L48) | 仍缺 FX3 的机身个体校准在适配后有效的实证，含黑电平、坏点与镜头校准。FX6 专属硬件项需要逐项确定支持状态，不能仅凭页面出现确认可用。 |
| **RAW、颜色变换、监看与主录** | 离线比对确认 30 组 VENICE 描述与数据相同，并观察到局部构造和数据流。整片 FX6 文件复核给出解码尺寸与元数据。[FX6 供体实验证据](../../work/fx3-color-port-20261027/FX6-donor-assessment-20261103/README.md#L5-L17) · [PR #20 整片回执](https://github.com/Rem021/sony-fx3-fx6-lab/blob/133c177d3e2dd0c3e69e15a6d8f61e26b2471156/reports/2026-12-03-fx3-sol-media/public-original-receipt.json) | 完整 RAW 解读、实际颜色变换与处理先后仍未知。需分别获得 FX3 机屏或输出的监看画面、同次拍摄的主录原片及回放，方可核验各输出实际应用的设置与像素效果。 |

**12 月 3 日色彩文件复核。** 所查公开来源未提供可配对的同机、同景、同曝光 RAW 与机内主录。两份 FX6 实拍 MXF 均被 ffprobe 判为 `tv`，各自首个 H.264 access unit 的 SPS 却标为 full range。原生首帧像素一致仅说明提取裸流未改变解码码值，FX6 的真实采集范围与 ISP 仍待验证。[色彩回执、数值与复算](fx6-color-input/REPORT.md)

## FX3 的 Open Gate 改到了哪里

**Arcane Lantern 沿用 FX3 自身的拍摄程序和 XAVC 编码器，在运行时调整电影模式的传感器读出窗口、图像处理和缩放尺寸，使编码器收到更高的画面，再让 MP4 封装记录相应尺寸。** 后屏取景、机内回放与 XML 各有自己的尺寸解释。11 月 24 日的公开报告记录，测试者将一台经典 FX3 7.02 的 3840×2560 原片与同机位全幅照片配准，得到约 99.7% 以上的垂直视野覆盖。人为裁切拉伸的对照约为 84.3%。测试者据此确认额外的上下视野。逐个感光点如何读出、完整 RAW 成像算法和长录稳定性仍未由该实验证实。[原始视野与解码记录](https://github.com/ArcaneLantern/fx3-open-gate-test/blob/924b16ecc5bf6087f668023252ff0266d546ea23/FX3-UPSTREAM-TEST-REPORT-2026-11-24.md#field-of-view-not-just-pixel-count)

**12 月 3 日补记 · 视野测量。** 离线工具把同为 960×640 的合成 H.264 帧与参考照片配准，测得全高和 16∶9 裁切后拉回 3∶2 的垂直覆盖分别为 99.9833% 和 84.3757%。8 个正对照通过，9 个负对照拒测，结果仅覆盖合成样本。11 月 24 日上游报告把 `DSC04630.JPG` 标为 S 模式参考照，其对应的 XAVC S 4K 录像是 `YM_1702.MP4`。发布者给出的 SHA-256 分别为 `5d35222c8903ddb17bd5a2edeccfef7b2e7fa859910460747fbb638c8539dae9` 和 `7bc4d55d4d8d9db13333479cfd949468613342405294d69a4a16ac5933cab63e`。该文档贡献未附录像或照片，取得原件后可先核对指纹，再做配准复测。[PR #23 合成回执](https://github.com/Rem021/sony-fx3-fx6-lab/blob/4947432b17417edee7844969963d2af2a6b07332/reports/2026-12-03-fx3-frame-coverage/control_results.json) · [上游文件配对与指纹](https://github.com/ArcaneLantern/fx3-open-gate-test/blob/924b16ecc5bf6087f668023252ff0266d546ea23/FX3-UPSTREAM-TEST-REPORT-2026-11-24.md#recorded-files) · [原件提供范围](https://github.com/ArcaneLantern/fx3-open-gate-test/blob/924b16ecc5bf6087f668023252ff0266d546ea23/FX3-UPSTREAM-TEST-REPORT-2026-11-24.md#suggested-maintainer-follow-up)

| 实机记录 | 观察 | 工程含义 |
|---|---|---|
| FX3 7.02，11 月 24 日 | 回放早期样片时死机。拔电池冷启后，测试者确认启动标识变化、189 个原值及 38 个保护字段通过核对、普通远控恢复。 | 在该次试验中，运行时改动可退出。被核对字段以外的存储状态、单拨电源开关的效果及启动系统损坏后的恢复需要各自取证。[测试者的恢复记录](https://github.com/ArcaneLantern/fx3-open-gate-test/blob/924b16ecc5bf6087f668023252ff0266d546ea23/FX3-UPSTREAM-TEST-REPORT-2026-11-24.md#observed-problems-and-recovery) |
| FX3 7.02，11 月 29 日至 12 月 2 日 | 有 4224×2816、23.976p 的限定模式实拍。随后另一批 3840×2560 片段中，23.98p 的 XAVC S、HS、S-I 和 25p 的 XAVC S 均报告完整解码；25p 样片 552 帧、22.08 秒，MP4 高度已正确，Sony XML 仍报 2160。切换至此前记为 50p 的模式时仍可崩溃。 | 即使同一机身，一条格式切换路径会影响另一条。文件头、解码尺寸、模式切换、下次开机均要分开观察。[高分辨率样片报告](https://github.com/ArcaneLantern/fx3-open-gate-test/issues/13) · [四段样片与切换负例](https://github.com/ArcaneLantern/fx3-open-gate-test/issues/15#issuecomment-7357680924) |
| 机内回放与坏点校正，12 月 2–3 日 | 维护者汇总 FX3 7.02 与 FX3A 2.02 已有 3840×2560 回放记录。FX3A 测试者可反复播到片尾，也能看到比例失真。12 月 3 日上游合入回放比例和 Open Gate 坏点坐标修正，截至本次检索，两项修正仍缺对应机身复验。 | 改变读出窗口后，坏点位置要和新坐标对齐。即使解码完全成功，也要另验机屏几何与暗部固定缺陷。这直接关系 FX3 自身的校准和色彩链。[回放实录](https://github.com/ArcaneLantern/fx3-open-gate-test/issues/20#issuecomment-7347583089) · [比例修正](https://github.com/ArcaneLantern/fx3-open-gate-test/pull/22) · [坏点复验状态](https://github.com/ArcaneLantern/fx3-open-gate-test/pull/24#issuecomment-7369530778) |

**12 月 3 日补记 · 经典 FX3 7.02 PAL 真机用片。** 测试者报告，默认 Open Gate 状态以 XAVC S、3840×2560、25p 交付拍摄，共 113 段、67 分钟，最长单段 10:52，所有片段完整解码无错误。另一次 4224×2816、25p 只试录 420 帧、16.8 秒，全片解码无错误，Sony XML 仍为 3840×2160，该档尚缺长录和 XAVC HS 验证。两组时长均由测试者报告，本团队未独立复核原件。[上游 Issue #30](https://github.com/ArcaneLantern/fx3-open-gate-test/issues/30)

**同机暗场对照。** 同一测试者以热机、相同曝光、ISO 12800 和镜头盖录制原厂 3840×2160 与 Open Gate 4224×2816。两段对齐到中央同一 16∶9 区域，各取 100 帧的亮度均值。以 10-bit 码值衡量，亮度残差超过 100 的固定亮点簇在原厂与 Open Gate 中分别为 0 和 227。亮点也出现在中央区域，支持把读出窗口、缩放与本机坏点坐标一并验收的判断。测试者尚未上机验证合入的坏点修正，也未对默认 3840×2560 档做镜头盖对照。[上游 PR #24 真机暗场对照](https://github.com/ArcaneLantern/fx3-open-gate-test/pull/24#issuecomment-7387357934)

还要区分营销型号与相机内实际的软件版本。11 月 30 日另一台同标 7.02 的 FX3 有 7 项软件指纹中的 4 项与参照机不同。这使“同型号、同菜单版本就兼容”成为要检验的假设。部分 Mac 和 Android 工具也由作者明确说明是同一套件的机外前端，应按底层实现和实际测试机身计数。[FX3 同版本差异记录](https://github.com/ArcaneLantern/fx3-open-gate-test/blob/main/FX3-7.02-VARIANT-REPORT-2026-11-30.md) · [机外工具作者说明](https://www.reddit.com/r/FX3/comments/1y6wq7w/i_made_a_free_mac_android_app_to_turn_on_open/)

**项目此前对公开 FX6 样片的抽查。** 对测试者标为 FX6 6.02 的 THICCFX6-0143，只取公开 ZIP 的前 12 MiB。本机读到 14,003,122 字节 MXF 前缀，ffprobe 识别 H.264、3840×2560、10-bit 4:2:2、24000/1001 fps，ffmpeg 解出前 6 帧。前缀 SHA-256 为 `fffba72da452ee1393513867b71829b19f3b94c56f7aee899e2fc8a57ee3c69b`。这里只验了片头和六帧；机身型号及版本来自提供者，也没有据此测量整片、传感器视野或长录稳定性。[公开测试样片](https://drive.google.com/file/d/14EGkxqqqSgyiey3yXhSgbRKi45BtQPVk/view)

## 哪些机内菜单先例接近我们的目标

- **FX2 1.01 的真机菜单扩展。** 11 月 29 日 PAL 机身测试者在原厂 De-Squeeze Display 页看到选项从 3 个扩至 9 个，并用机身操作逐项切换。同期录得 8.6 秒 3840×2560、25p、10-bit 4:2:2 片段。可借鉴的是让用户通过原厂输入和显示操作新选项。此例覆盖 FX2 原有菜单中的一页；加载 FX6 自己的程序，以及让它获得、释放 FX3 机身按键和显示控制，仍要在 FX3 上证明。[测试者实录](https://github.com/ArcaneLantern/fx2-open-gate-test/issues/21)
- **α1 II 4.00 的 SD 扩展与机内菜单。** 作者在相机上展示过自定义多重曝光菜单。扩展内容放在卡上，启动仍依赖机内的持久组件。当时拍摄后端尚未接通，菜单导航与休眠唤醒也未完全验证；撤回成功时相机仍能与电脑通信。由此可把三个承诺分别列出：从卡加载、拔卡后正常拍摄、机内程序故障后仍能恢复。[菜单作者的演示](https://www.reddit.com/r/SonyAlpha/comments/1xo8scz/progress_on_incamera_multiexposure/) · [加载与撤回的实测边界](https://www.reddit.com/r/SonyAlpha/comments/1xoyycu/loading_sd_card_extensions_at_startup_on_the_sony/)
- **α7C II 2.01 的 FL2/FL3。** 一台机身冷启动后出现新增外观选项，有使用者报告可拍照。原片色彩符合预期、视频路径和多机身复现仍各需证据。对应本项目，FX3 与 FX6 中已有 30 组相同的 VENICE 描述和数据，下一问是具体哪段处理进入监看、哪段进入主录。[α7C II 验证表](https://github.com/wu-hongjun/A7C2#current-validation-status) · [本项目色彩数据比对](../../work/fx3-color-port-20261027/FX6-donor-assessment-20261103/README.md#L7-L8)

## 救砖案例按故障发生时还活着的通道判断

| 机型及来源 | 真实前提与结局 | 与经典 FX3 7.02 的距离 |
|---|---|---|
| FX3 原厂更新 | Sony 对指定更新报错给出续更处理。旧版有机主在黑屏后仍能用电脑更新并恢复，也有 4.00 升至 6.02 后最终送修换主板的报告。 | 同一种外观故障可能是更新器仍能运行，也可能需要维修。官方包没有替代每台机身的个体校准。[官方指引](https://www.sony.com/electronics/support/software/00298561) · [旧版恢复](https://www.reddit.com/r/FX3/comments/1edyf73/fx3_firmware_update/) · [换板结果](https://www.reddit.com/r/FX3/comments/1jwp86i/602_firmware_update_bricked_fx3/) |
| A7C II 黑屏 | 机主后续发现视频模式还能启动，切回拍照后可正常冷启，FL2/FL3 仍在。该跟帖更新了项目十月报告中“尚无救回结局”的早期记录。 | 证明一次模式故障可退出。主应用和维护通道都失效时，恢复能力仍属未知。[机主后续](https://github.com/QAQLeonard/a7c2-tools/issues/31#issuecomment-6442900646) |
| A7 IV 的 Erlla 项目 | 独立于正常拍摄界面的维护通道可用，机内更新器与相匹配的包也必须可用。维护者记录了同机更新完成、存储读回一致、恢复取景。原始机身日志未公开，公开适配版另做了离线验证。 | 可以采用同样的恢复验收证据。特定 A7 IV 环境中成功的记录不足以承诺经典 FX3 的启动恢复。[维护者证据表 E-004](https://github.com/Erlla/sony-a7m4-custom-firmware/blob/main/methods/00-sd-recovery/validation.md#L23-L29) |
| A74 Recovery Tools v0.1.59，11 月 27 日 | 项目提出用独立硬件维护连接，恢复事先保留的本机备份，或在机内更新器可用时恢复原厂。发布页直接支持 A7 IV 和 A7R V；其他带 Multi 口的机型仅提到连接硬件可能适用。 | 有同类接口和软件明确支持某机型是两级证据。本次未见该工具救回经典 FX3 7.02 的原始记录。[作者发行说明](https://github.com/happyfrog2026/a74-recovery-tools/releases/tag/latest) |

**对经典 FX3 的恢复判断按故障分级。** 主应用仍可回到原厂取景时，先验收同机退出、冷启动、设置和录制读回。主应用黑屏但官方更新器仍响应时，只能按 Sony 对应机型、灯态和报错判断是否可续更。若更新器也失效，经典 FX3 7.02 暂无已验证的用户独立恢复通道。A7 IV 的维护通道只证明其对应条件。FX3 从 4.00 升 6.02 后有机主最终由维修方更换主板，这给出送修的实际结局，原主板上的个体数据能否保全仍未知。[Sony FX3 官方更新故障指引](https://www.sony.com/electronics/support/software/00298561) · [FX3 换板机主记录](https://www.reddit.com/r/FX3/comments/1jwp86i/602_firmware_update_bricked_fx3/) · [PR #17 恢复证据](../2026-12-03-fx3-official-recovery/README.md#L9-L13)

## 对 FX6 原生菜单与拍摄色彩移植的决定

1. **推荐在经典 FX3 原厂平台上先验证可退出的适配。** FX2 先例提供机身按键操作和真片验收，α1 II 先例提供卡上扩展与机内启动依赖的验收要求，α7C II 先例把色彩选项出现、拍摄成功和原片色彩分开验证。以 FX6 原生目录为菜单范围，以 FX6 供体记录为色彩研究起点，保持经典 FX3 同机校准和拍摄能力的独立验收。现有公开材料尚未在同一台经典 FX3 上将这些能力连起来。
2. **把同机恢复作为机内持久装载的前置验证。** 对候选记录何时载入、持久状态、谁拥有屏幕和按键、退出后如何恢复原厂拍摄，以及主应用失效后哪个独立恢复通道仍可用。在经典 FX3 独立恢复获得回执之前，研究保留在离线与 QEMU 范围。现行项目约束继续禁止在物理 FX3 做跨机型整分区刷写及 USB/SD 烧录。[项目约束](../../AGENTS.md)
3. **Paint/Look 单页往返是早期验证。** 在固定 FX3 的模拟环境中，先确认按键进入、退出、重新进入与参数读回来源。完整菜单还须按 FX6 原生目录逐项验证各模式、子项与硬件支持状态。拍摄色彩须按 RAW 解读、机身个体校准、颜色变换、监看和主录逐项取得证据，主录像素需要受控原片验证。

新增外部案例均为原作者及测试者的公开记录。本团队未运行其工具、操作相机或写入卡。首次盘点的软件修正与实机测试按 2026-12-03 09:16 UTC 的状态记载，后续 PAL 用片与暗场对照按各自来源补记。

经典 FX3 7.02 的卡上设置、固件与许可证入口，以及 α1 II 作者演示和经典 FX3 实机按键／显示的证据，见[存储卡入口与机内菜单证据](fx3-sd-entry-evidence.md)。

## 2026-12-03 更新 · 四线合入前离线验收

**上文的六帧是早期前缀抽查。现已完整复核公开的 FX6 样片。经典 FX3 原生拍摄与 FX6 菜单在同一物理机身上的控制交接、成片和独立恢复仍待取证。** 以合入本报告的 `db218904f` 为基线，在新临时区分别纳入研究 `31b86e383`、菜单 `4460d0f94`、恢复 `7025cfc69` 和媒体 `7df7ddbea` 截至该提交的全部改动。四组补丁可无冲突叠加。这次组合复核通过离线入口完成，使用了留存的 QEMU 档案和媒体文件。

截至 2026-12-03 14:07 UTC，官方资料已随 PR #17 合入。菜单、文件恢复和媒体工作线仍各自等待合入，下列证据链接固定到核对时的提交。[PR #17](https://github.com/Rem021/sony-fx3-fx6-lab/pull/17) · [PR #18](https://github.com/Rem021/sony-fx3-fx6-lab/pull/18) · [PR #19](https://github.com/Rem021/sony-fx3-fx6-lab/pull/19) · [PR #20](https://github.com/Rem021/sony-fx3-fx6-lab/pull/20)

- **官方装载与恢复资料。** 官方 LUT 导入和远控的适用范围由各机型资料界定，FX6 6.02 的场景文件与配置恢复也遵循本机条件。在已核对的公开资料范围内，仍缺将 FX6 原生菜单装入经典 FX3 的官方入口，以及 FX3 更新器失效后由用户独立恢复的同版本实证。两则 FX6 黑屏自述分别止于首次设置后恢复拍摄、送检后结局未公开，适用于各自的故障状态。[官方资料与机主记录](../2026-12-03-fx3-official-recovery/README.md)
- **固定 FX3 平台上的 FX6 菜单，既有 QEMU 档案。** `menu-roundtrip --historical-session` 将按下／释放回执与串口 presenter 和 GPE0 像素逐步配对，核对了留存的 BYOF 输入指纹。第 7 步显示「用户 → 基本设定」，第 11 步恢复 FX6 拍摄 HUD，第 12 步重新进「用户」。第 12、13 步像素相同。旧 PNG 导出在默认和自定义底色下均与基线逐字节一致。替换第 7 步合成图或修改父 CPIO 的清单指纹均返回 1。原运行的临时启动 CPIO 未留存指纹。独立的 r13c 图像可读到「绘图／风格 → 场景文件」及 `S-Cinetone`，并复现 GPE0 指纹。Round 5c 与 7c 的两组 PNG 也各复现 1,928 个局部变化像素。FX3 原厂 HUD 接回、菜单新值在 FX3 拍摄端的独立读回及重启持久性仍未证实。12 月 3 日另一次实际 QEMU 运行使用基础 guest，已启动 FX6 AppFw，但等待第 0 步确认启动提示的按键 75 秒后超时。该次运行记录到 0 个按键事件和 0 个 presenter 检查点。旧 Round 19 回执仅覆盖当时的「用户」菜单往返，这次 Paint/Look 往返未完成。[PR #18 档案复核回执](https://github.com/Rem021/sony-fx3-fx6-lab/blob/91adbcff338dc4b528bb7ee2d62dbbf82f087192/reports/2026-12-03-fx6-paint-look-roundtrip/historical-verification.json) · [菜单入口与 Paint/Look 边界](https://github.com/Rem021/sony-fx3-fx6-lab/blob/91adbcff338dc4b528bb7ee2d62dbbf82f087192/outputs/fx6-native-presenter-closure/README.md#paintlook-read-only-vm-replay) · [PR #18 实际 QEMU 失败回执](https://github.com/Rem021/sony-fx3-fx6-lab/blob/91adbcff338dc4b528bb7ee2d62dbbf82f087192/reports/2026-12-03-fx6-paint-look-roundtrip/receipt.json)
- **经典 FX3 恢复流程，主机普通文件。** `fx3_recovery rollback` 对原件和候选两种合成输入均重开 `restored.p1`，回读 28 字节并核得 SHA-256 `5514e339a983a64da962dc6feaf233dd37a87279d92d2298c743b07e54c19252`，返回 `VERIFIED_LOCAL_FILE_RESTORE_ONLY`。截短写入与同长位翻转均返回 2，失败产物可查且无成功回执。错误机型或版本、损坏备份和未知输入也被拒绝。既有 `capture-local` 和 `verify-capture` 用 25,100,288 字节合成文件走通，落盘字节一致，错误外部 SHA-256 被拒绝。机身故障后的独立恢复和冷启动仍缺实测。[PR #19 文件回滚与合成样本复核](https://github.com/Rem021/sony-fx3-fx6-lab/blob/7025cfc69ad298c85de3842b0adc3763780a91fb/outputs/fx3-recovery-adapter/README.md#合成样本复核)
- **实拍文件，FX6 与 FX3 分别归属。** 本团队独立全片复核了公开样片 `THICCFX6-0143.MXF`。文件的完整 SHA-256 为 `095c38ad75f3ff9782c08a5eed2bae86889e3d0661802167874ab3fae3bbe06d`。`audit-recording-media --full-scan` 通过，472 帧全部为 3840×2560、H.264 10-bit 4:2:2、24000/1001 fps。独立严格解码读完视频及八轨音频，时长约 19.686 秒。发布者和关联 Sony XML 均标注机型 `ILME-FX6V`、版本 6.02。XML 的画面声明仍为 3840×2160、16∶9。留存 ZIP 前缀复现六帧抽查，全扫描正确返回 1。合成对照能识别容器／XML 尺寸滞后，拒绝截断与声明帧数不符的全扫描。旧 `audit-proxy-clipname` 和 `audit-mxf-mp4-tally` 的合成入口仍通过。经典 FX3 7.02 的 Open Gate 解码与视野仍沿用上文的发布者记录，缺可核对的同段原片。FX6 样片给出了文件层面的栅格和元数据证据，机内监看、传感器实际覆盖与色彩处理路径仍需各自取证。[PR #20 样片与对照说明](https://github.com/Rem021/sony-fx3-fx6-lab/blob/133c177d3e2dd0c3e69e15a6d8f61e26b2471156/reports/2026-12-03-fx3-sol-media/README.md) · [PR #20 整片回执](https://github.com/Rem021/sony-fx3-fx6-lab/blob/133c177d3e2dd0c3e69e15a6d8f61e26b2471156/reports/2026-12-03-fx3-sol-media/public-original-receipt.json)

以上范围内未复现组合回归。下一项菜单证据是同一会话内完成 FX6 Paint/Look 的操作和往返，记录 FX3 拍摄端的独立参数读回并确认退出后恢复 FX3 原厂取景。此项属于整套菜单的早期验证。拍摄色彩另需同一受控条件下的监看画面和 FX3 主录原片，并单独核对 RAW 解读、机身个体校准及颜色变换。恢复仍需对应故障场景的独立通道和冷启动回执。
