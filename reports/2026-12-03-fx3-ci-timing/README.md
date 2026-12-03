# Phase 52 macOS CI 计时复核

PR17–20 的 macOS `closure-gates` 在同一个 `test_02_fast_execution_and_candidate_ready` 超过了 5 秒。失败版本的工作流、Phase 52 测试和集成器文件 Git blob 一致，且 CI 已配置 `FX3_LAB_TEST_JOBS=1`。本机剖面定位到合成沙箱子进程和完整文件哈希占用主要时间。两个测试基础设施改动把本机同版本对照中位数从 2.417 秒降至 2.250 秒，约 6.9%。GitHub 托管 runner 的同一分片仍待验证。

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
- macOS 后台 QoS 的初测对照中，原记录器为 7.303–7.640 秒，直接记录器为 7.311–7.841 秒。说明该预算对主机调度敏感。托管 runner 的 CPU、文件系统与子进程分项没有历史剖面，无法从现有 CI 日志判定各因素的占比。

| CPython 3.12.10 实际测试设置 | 5 次墙钟时间（秒） | 中位数 |
| --- | --- | ---: |
| 基线 `bb4f8bd043b1dbc1e714eda93227e128b93aa44d` | 2.428, 2.402, 2.505, 2.346, 2.417 | 2.417 |
| 两处基础设施改动 | 2.210, 2.235, 2.266, 2.250, 2.315 | 2.250 |

前后所有样本的完整 JSON 字节一致，共 16,644 字节，SHA-256 为 `dbfe64226706cc00e10b28f891a59c427593b12b5904455ce4582cca97d2f734`。去除临时文件名的随机后缀后，46 组文件名和 flags 的计数一致。额外三组 `utility` QoS 对照的墙钟中位数为 2.460 → 2.337 秒，报告字节仍一致。

## 验证结果

- Phase 35、39、48、52 和 Stage A 的洁净生命周期定向测试共 113 项，全部通过。BYOF 验证确认 0 个供体文件，洁净审计通过。
- 增量验证确认模拟目录和被清理的日志可重建，已有日志字节保留。对普通临时文件注入 `O_WRONLY` 打开，原只读断言仍报错。
- 将修复后原测试置于 macOS 后台 QoS，真实墙钟为 7.559 秒，原 `assertLess(..., 5.0)` 按预期失败。正常运行保留同一单调时钟、完整计算与既有负例。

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
