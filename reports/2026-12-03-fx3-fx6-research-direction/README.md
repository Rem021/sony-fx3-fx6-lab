# 经典 FX3 上的 FX6 系统菜单：Open Gate、机内扩展与恢复研究（2026-12-03）

**当前产品目标是在经典 FX3 7.02 的机身屏幕上用机身按键操作 FX6 的专业电影菜单，保留拍摄能力，并能可靠返回原厂。** 本项目也研究 FX6 的 RAW 处理与底层色彩科学。早期已比较过整套固件；现有混合方案由 FX3 管理硬件和拍摄，由适配后的 FX6 应用提供菜单。QEMU 用来确认这两部分能够怎样配合。实机装载、故障后恢复和原片效果仍待证明。[用户对移植目标的说明](../../conversations/04-fx3-vm-menu-and-gpe/FX3｜虚拟机菜单修复续接-claude_9e4c5.md#L702) · [供体研究与色彩证据](../../work/fx3-color-port-20261027/FX6-donor-assessment-20261103/README.md) · [项目规则](../../AGENTS.md)

## 项目实际走到哪里

| 取证位置 | 截至盘点时的进度 | 证据范围 |
|---|---|---|
| 远端 main，`ef16d615f`（11 月 25 日） | 功能已到 Phase 383、Stage 88、Round 81，最近两次主线提交调整协作规则。 | Stage 88 是确定性软件协同仿真。Round 28–81 累计记录 162 次 QEMU 运行、108 个 PNG。本次逐文件做 SHA-256，得到 4 种内容，各出现 27 次。首页合成图和透明层可检验渲染回归，仅凭这批图无法识别各项功能的执行结果。[Phase 383](../2026-11-21-phase383-vm-stage88-flexexp-shutterangle-activeibis-catalyst-photocap-srt-hil/README.md) · [Round 81 图像说明](../2026-11-21-round81-pixelmap-monitor-recallhold-hdmi-recctrl-qemu/README.md) |
| 待合并成果 | PR #13 到 Stage 89、Round 82。本地整合分支 `6f9d25b0b` 包含 Phase 387 和 Wave 88。独立工作树分别保有 Phase 386、Wave 89、Phase 388（Stage 90）、Phase 389（第 28 次台架预检）。 | 分支包含关系按提交核对。预检记录的是台架准备状态。把各分支最高编号拼在一起会高估已集成的范围。[PR #13](https://github.com/Rem021/sony-fx3-fx6-lab/pull/13) |
| 11 月 21 日留存的菜单运行 | 同一次启动从拍摄 HUD 进 BIG6、全菜单、二级和三级，再回 BIG6、HUD，重新进入全菜单。三次运行共留 29 张检查点图。 | 本次从本地留存的 `closed` 与 `replay-hud` 逐项比对，12 个帧哈希一致。原运行的 PNG 第 3/10、2/11、5/12 步分别一致。第 12/13 步按键回调成功、画面也相同，所以这一按键不能算页面变化。逐步回执保存在研究工作树的 `work/retained/fx6-menu-session-20261121/`，未随主线分发。[公开的菜单基线](../../outputs/fx6-native-presenter-closure/README.md) |
| 参数与成片 | Round 7c 已在同一会话看见选中 S-Cinetone 后的菜单字形变化。Round 29 找到 11 个 libmpr 符号，测试代码把快门设为固定 180°，并写出一个 640 字节的 MXF 命名样本。 | 代码直接写入三段固定标记并完成文件收尾。现有回执可验证菜单选择和临时文件生命周期，尚缺 FX3 拍摄端独立读回，也缺由这一操作产生的可解码画面。[Round 7c](../../outputs/fx6-native-presenter-closure/README.md) · [Round 29 参数与文件实现](../../outputs/fx6-native-presenter-closure/libgrm-fbinit9.c#L802-L868) |

本次在上述 main 基线重跑 Milestone 375 的 clean-room 检查，结果为 6/6，安全检查离线 159/162，`ready_attach=False`。该命令复核本地模型与归档记录。此次没有新启动 QEMU 或连接相机。既有实机通信记录只达到受限信息读取和端口返回；同一物理 FX3 上的 FX6 菜单、机身控制交接、独立恢复和录制回放仍缺回执。[主线验证入口](../../Makefile#L189-L191)

## FX3 的 Open Gate 改到了哪里

**Arcane Lantern 沿用 FX3 自身的拍摄程序和 XAVC 编码器，在运行时调整电影模式的传感器读出窗口、图像处理和缩放尺寸，使编码器收到更高的画面，再让 MP4 封装记录相应尺寸。** 后屏取景、机内回放与 XML 各有自己的尺寸解释。11 月 24 日一台经典 FX3 7.02 的 3840×2560 原片，与同机位全幅照片配准后，垂直视野约覆盖 99.7% 以上；人为裁切拉伸的对照约为 84.3%。这验证了额外上下视野。逐个感光点如何读出、完整 RAW 成像算法和长录稳定性仍未由该实验证实。[原始视野与解码记录](https://github.com/ArcaneLantern/fx3-open-gate-test/blob/924b16ecc5bf6087f668023252ff0266d546ea23/FX3-UPSTREAM-TEST-REPORT-2026-11-24.md#field-of-view-not-just-pixel-count)

| 实机记录 | 观察 | 工程含义 |
|---|---|---|
| FX3 7.02，11 月 24 日 | 回放早期样片时死机。拔电池冷启后，测试者确认启动标识变化、189 个原值及 38 个保护字段通过核对、普通远控恢复。 | 在该次试验中，运行时改动可退出。被核对字段以外的存储状态、单拨电源开关的效果及启动系统损坏后的恢复需要各自取证。[测试者的恢复记录](https://github.com/ArcaneLantern/fx3-open-gate-test/blob/924b16ecc5bf6087f668023252ff0266d546ea23/FX3-UPSTREAM-TEST-REPORT-2026-11-24.md#observed-problems-and-recovery) |
| FX3 7.02，11 月 29 日至 12 月 2 日 | 有 4224×2816、23.976p 的限定模式实拍。随后另一批 3840×2560 片段中，23.98p 的 XAVC S、HS、S-I 和 25p 的 XAVC S 均报告完整解码；25p 样片 552 帧、22.08 秒，MP4 高度已正确，Sony XML 仍报 2160。切换至此前记为 50p 的模式时仍可崩溃。 | 即使同一机身，一条格式切换路径会影响另一条。文件头、解码尺寸、模式切换、下次开机均要分开观察。[高分辨率样片报告](https://github.com/ArcaneLantern/fx3-open-gate-test/issues/13) · [四段样片与切换负例](https://github.com/ArcaneLantern/fx3-open-gate-test/issues/15#issuecomment-7357680924) |
| 机内回放与坏点校正，12 月 2–3 日 | 维护者汇总 FX3 7.02 与 FX3A 2.02 已有 3840×2560 回放记录。FX3A 测试者可反复播到片尾，也能看到比例失真。12 月 3 日上游合入回放比例和 Open Gate 坏点坐标修正，截至本次检索，两项修正仍缺对应机身复验。 | 改变读出窗口后，坏点位置要和新坐标对齐。即使解码完全成功，也要另验机屏几何与暗部固定缺陷。这直接关系 FX3 自身的校准和色彩链。[回放实录](https://github.com/ArcaneLantern/fx3-open-gate-test/issues/20#issuecomment-7347583089) · [比例修正](https://github.com/ArcaneLantern/fx3-open-gate-test/pull/22) · [坏点复验状态](https://github.com/ArcaneLantern/fx3-open-gate-test/pull/24#issuecomment-7369530778) |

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

## 对 FX6 菜单上机路线的决定

1. **继续以 FX3 原厂拍摄系统承载 FX6 菜单。** FX3 Open Gate 已给出同型号改变真实成片的先例；FX2 与 α1 II 分别补上机身按键操作新菜单、由卡承载扩展的先例。本次查到的公开材料尚未在同一台经典 FX3 上将这些能力连起来。目前本项目能运行原 FX6 菜单程序的证据来自 QEMU。
2. **装载与恢复是当前两项待解问题。** 对机内候选逐项记录何时载入、机内或卡上有何持久状态、谁拥有 LCD 和按键、退出后由谁恢复原厂拍摄、主应用失效后还能依赖哪个独立恢复通道。若方案依赖原厂更新器，应明确更新器失效时的边界。现行项目约束继续禁止在物理 FX3 做跨机型整分区刷写及 USB/SD 烧录。[项目约束](../../AGENTS.md)
3. **功能验收选一个有专业菜单意义的页面。** 例如以 FX6 的 Paint/Look 为样例，在固定 FX3 的模拟环境确认原 FX6 页面呈现、按键进入和退出、读回来自哪个组件；监看路径与主录路径分别记证。后续只有受控原片才能验证主录像素。快门角度可作为参数传递的辅助测试。平台启动、机内安装和恢复的可信度，仍由上述各自的证据决定。

本次新增外部案例为原作者及测试者的公开记录，未运行其工具、操作相机或写入卡。已合并的软件修正与实机测试按 2026-12-03 09:16 UTC 检索时点标记。
