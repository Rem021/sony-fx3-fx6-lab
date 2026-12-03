# Phase 52 macOS CI 计时复核

PR17–20 的 macOS `closure-gates` 在同一个 `test_02_fast_execution_and_candidate_ready` 超过了 5 秒。失败版本的工作流、Phase 52 测试和集成器文件 Git blob 一致，且 CI 已配置 `FX3_LAB_TEST_JOBS=1`。本机剖面定位到合成沙箱子进程和完整文件哈希占用主要时间。两个测试基础设施改动把本机同版本对照中位数从 2.417 秒降至 2.250 秒，约 6.9%。PR21 的托管运行仍能复现墙钟超限。

## 历史运行

| PR | 检查的 head | macOS `closure-gates` |
| --- | --- | --- |
| 17 | `31b86e383` | [第一次 5.786 秒](https://github.com/Rem021/sony-fx3-fx6-lab/actions/runs/47084868048/job/144178107312)，[第二次分片通过](https://github.com/Rem021/sony-fx3-fx6-lab/actions/runs/47084868048/job/144211065288) |
| 18 | `ae03ec76c` | [6.217 秒](https://github.com/Rem021/sony-fx3-fx6-lab/actions/runs/47085980384/job/144182018303) |
| 19 | `7025cfc69` | [第一次 5.243 秒](https://github.com/Rem021/sony-fx3-fx6-lab/actions/runs/47086013232/job/144182133880)，[第二次 5.015 秒](https://github.com/Rem021/sony-fx3-fx6-lab/actions/runs/47086013232/job/144248493594) |
| 20 | `07a520d25` | [5.864 秒](https://github.com/Rem021/sony-fx3-fx6-lab/actions/runs/47088684567/job/144191524933) |

PR17 第一次还发生了独立的 Milestone 295 计时失败（15.260 秒，上限 15 秒）。PR19 仍开放，两次失败均保留。

## 本机对照

Apple M5 Max，macOS 27.2.1，合成洁净模式，每次一个新的 Python 进程，各模式交替运行。初测使用 CPython 3.12.14。最终对照采用与 PR19 runner 日志相同的 CPython 3.12.10、Unicorn 2.1.4 和 Capstone 5.0.9。临时文件都在同一处租用目录内。计时读原测试记录的 `build_elapsed_s`。计时外序列化并核对结果。

| 初测条件 | 5 次墙钟时间（秒） | 中位数 |
| --- | --- | ---: |
| 原测试实际 `setUpClass` | 2.775, 2.653, 2.676, 2.755, 2.760 | 2.755 |
| 复刻三层 `MagicMock` 记录器 | 2.629, 2.541, 2.555, 2.597, 2.757 | 2.597 |
| 单层直接记录并转发 | 2.412, 2.347, 2.421, 2.234, 2.318 | 2.347 |
| 无记录诊断对照 | 2.346, 2.428, 2.336, 2.437, 2.328 | 2.346 |

- 两种记录器均记录 188 次打开，完整构建的墙钟中位数相差约 0.25 秒。按调用另行计时，原模式底层 `os.open` 合计 3.7–5.2 毫秒。
- cProfile 单次观测中，原记录器的总窗为 2.739 秒，Phase 35 生命周期构建占 2.724 秒。剖面中观察到 14 次 Python 子进程创建、约 0.55 秒的哈希更新和约 0.11 秒的文件读取。跨线程时间包含重叠。这些阶段继续完整执行。
- Phase 35 的 BusyBox 测试替身在一次 Phase 52 构建中被调用 30 次，每次都启动 `mkdir` 和 `touch`，即使目录和四个普通日志文件已经在位。保留直接记录器，单独对照按需初始化与原初始化，5 次墙钟中位数为 2.368 秒和 2.409 秒，子进程 CPU 中位数为 0.772 秒和 0.824 秒。场景清理删去日志后，替身仍会重建。
- macOS 后台 QoS 的初测对照中，原记录器为 7.303–7.640 秒，直接记录器为 7.311–7.841 秒。该预算对主机调度敏感。PR17–20 的历史日志只给出总墙钟。

| CPython 3.12.10 实际测试设置 | 5 次墙钟时间（秒） | 中位数 |
| --- | --- | ---: |
| 基线 `bb4f8bd043b1dbc1e714eda93227e128b93aa44d` | 2.428, 2.402, 2.505, 2.346, 2.417 | 2.417 |
| 两处基础设施改动 | 2.210, 2.235, 2.266, 2.250, 2.315 | 2.250 |

前后所有样本的完整 JSON 字节一致，共 16,644 字节，SHA-256 为 `dbfe64226706cc00e10b28f891a59c427593b12b5904455ce4582cca97d2f734`。去除临时文件名的随机后缀后，46 组文件名和 flags 的计数一致。额外三组 `utility` QoS 对照的墙钟中位数为 2.460 → 2.337 秒，报告字节仍一致。

## PR21 托管证据

| 提交与运行 | 实际结果 |
| --- | --- |
| `95b9fd0fa` 正式验收 | 4/6 通过。macOS Phase 52 为 [5.676069 秒](https://github.com/Rem021/sony-fx3-fx6-lab/actions/runs/47114307947/job/144281057804)，Ubuntu Milestone 295 为 [15.257523 秒](https://github.com/Rem021/sony-fx3-fx6-lab/actions/runs/47114307947/job/144281057351)，均超过原阈值。 |
| `18d5fef1a` 正式验收 | [六项均通过](https://github.com/Rem021/sony-fx3-fx6-lab/actions/runs/47123785196)。[macOS](https://github.com/Rem021/sony-fx3-fx6-lab/actions/runs/47123785196/job/144314503266) 和 [Ubuntu](https://github.com/Rem021/sony-fx3-fx6-lab/actions/runs/47123785196/job/144314503445) 的 `closure-gates` 都通过原 5 秒与 15 秒断言。 |
| `18d5fef1a` 手动诊断的未插桩测试 | [macOS](https://github.com/Rem021/sony-fx3-fx6-lab/actions/runs/47123787413/job/144314521161) Phase 52 为 **6.966978 秒**，Milestone 295 通过。[Ubuntu](https://github.com/Rem021/sony-fx3-fx6-lab/actions/runs/47123787413/job/144314521689) Phase 52 通过，Milestone 295 为 **16.615834 秒**。 |

下表来自与原测试分开的资源采样。子进程 CPU 统计包含在窗口内回收的进程，可能因并行超过墙钟。

| 资源采样 | 墙钟秒 | 主进程 user / sys 秒 | 子进程 user / sys 秒 |
| --- | ---: | ---: | ---: |
| macOS Phase 52 | 5.910 | 1.882 / 1.262 | 0.785 / 1.551 |
| macOS Milestone 295 | 14.561 | 0.003 / 0.004 | 15.889 / 3.218 |
| Ubuntu Phase 52 | 2.960 | 2.183 / 0.467 | 0.283 / 0.597 |
| Ubuntu Milestone 295 | 16.728 | <0.001 / 0.001 | 25.347 / 4.094 |

macOS Phase 52 两次诊断都记录 188 次被测打开。资源遍历与剖面遍历的构建墙钟分别为 5.910 和 3.961 秒，主进程 CPU 分别为 3.144 和 3.096 秒，子进程 sys 则为 1.551 和 0.783 秒。Ubuntu Milestone 295 的 CLI 子树消耗了绝大部分 CPU，剖面中的 CLI 主进程缓冲读写约 10 毫秒。现有分项缺少对具体慢子进程及内部计算的归因，尚无证据支持进一步修改普通文件处理。[手动诊断完整运行](https://github.com/Rem021/sony-fx3-fx6-lab/actions/runs/47123787413)

正式六项成功对应当次提交与运行。相同提交在独立未插桩作业仍超限，说明耗时波动依然存在。原工作流已恢复，临时脚本的源码和手动触发配置仍可在历史提交中复核。[诊断源码与配置 `18d5fef1adfe147b3137a8e0e80197d1df8d58fe`](https://github.com/Rem021/sony-fx3-fx6-lab/commit/18d5fef1adfe147b3137a8e0e80197d1df8d58fe)

## Python 包初始化

恢复原工作流后的 `dc32404d2` 通过了 macOS `closure-gates`。Ubuntu 分片唯一失败为 Milestone 295，耗时 **15.628805 秒**，超过原 15 秒断言。同提交本机剖面测得 `fx6_closure` 根包导入 3.590 秒，argparse 构建约 67 毫秒。这里单独对包初始化进行冷进程对照。[macOS 验收](https://github.com/Rem021/sony-fx3-fx6-lab/actions/runs/47138236995/job/144366186117) · [Ubuntu 失败日志](https://github.com/Rem021/sony-fx3-fx6-lab/actions/runs/47138236995/job/144366186740)

保留根包的兄弟路径和 Unicorn 路径初始化。21 个后续验证器的根包导出在首次属性访问时加载，`__all__` 中 4,594 个名字的顺序保持原样。CLI 入口和所有测试代码沿用原提交。

在同一份 Git 归档中仅替换 `fx6_closure/__init__.py`，使用 CPython 3.12.10、Capstone 5.0.9 和 Unicorn 2.1.4。四组交替顺序为基线→候选、候选→基线、基线→候选、候选→基线。每次使用新进程和独立临时目录，直接执行洁净模式的 CLI。计时样本未启用剖面或预热。

| 统计量 | 基线四次（秒） | 候选四次（秒） | 中位数变化（秒） |
| --- | --- | --- | --- |
| 根包导入 | 3.408, 3.575, 3.527, 3.557 | 3.333, 3.272, 3.312, 3.441 | 3.542 → 3.323 |
| 顶层帮助进程 | 3.616, 3.794, 3.792, 3.768 | 3.485, 3.708, 3.486, 3.507 | 3.780 → 3.497 |
| Milestone 295 CLI 进程 | 4.792, 4.852, 4.841, 5.058 | 4.572, 4.623, 4.563, 4.583 | 4.847 → 4.578 |

八次 Milestone 295 CLI 都以 0 退出，stderr 为空。逐份重算的外层 `milestone295_sha256` 均与输出一致。原始结果的差异限于该字段、`/pillars/3/evidence/audit_digest_sha256` 和 `/pillars/4/evidence/p204_sim_report_sha256`，三个字段在原始输出中均保留。对照时排除这三个既有耗时派生摘要，八份归一结果的 SHA-256 均为 `865daf4a475b690545caf5b82ee8b7231749f899f83415086720655ba8065768`。本机 CLI 中位数少约 0.269 秒，托管验收需以新提交的实际运行核对。

根包初始加载的本包子模块从 80 个降到 59 个。显式导入、星号导入及公开别名均指向各自定义模块中的同一对象，原有 `dir` 名字、公开名字集合和未知属性错误一致。顶层帮助、Milestone 295/311 帮助、未知子命令和无效语言参数的输出与退出码一致。外围 UX、AP/CP 成像和 Stage B 候选三个洁净 CLI 的 stdout 和 stderr 逐字节一致。Phase 35/39/48/52、Stage A 生命周期、Milestone 295 全组及 Milestone 311 三项定向测试，共 192 项通过，BYOF 与洁净审计通过。

## 验证结果

- Phase 35、39、48、52 和 Stage A 的洁净生命周期定向测试共 113 项，全部通过。BYOF 验证确认 0 个供体文件，洁净审计通过。
- 增量验证确认模拟目录和被清理的日志可重建，已有日志字节保留。对普通临时文件注入 `O_WRONLY` 打开，原只读断言仍报错。
- 将修复后原测试置于 macOS 后台 QoS，真实墙钟为 7.559 秒，原 `assertLess(..., 5.0)` 按预期失败。正常运行保留同一单调时钟、完整计算与既有负例。
- 撤去临时诊断后，以上 113 项与 Milestone 295 原 CLI 用例一起复测，共 114 项通过。BYOF 与洁净审计再次通过。

## 复测

在基线与修复检出中分别运行下列命令至少三次。将 `python3.12` 指向包含同版 Unicorn 和 Capstone 的解释器。

```sh
export FX3_FX6_FORCE_CLEAN_ROOM=1 GITHUB_ACTIONS=true FX3_LAB_TEST_JOBS=1
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=outputs/fx3-safety:outputs/fx3-recovery-adapter:outputs/fx6-on-fx3-closure:outputs/fx6-on-fx3-closure/tests
for sample in 1 2 3; do
  python3.12 -B -c '
import hashlib
from test_phase52_stage_b_candidate_integrator import TestPhase52StageBCandidateIntegrator as Test
Test.setUpClass()
data = Test.dossier_json_str.encode()
assert Test.dossier.verification_mode == "CLEAN_ROOM_SYNTHETIC"
assert Test.dossier.candidate_ready
print(Test.build_elapsed_s, len(Test.recorded_opens), len(data), hashlib.sha256(data).hexdigest())
'
done
```
