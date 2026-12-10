# 实验四　软件分析、测试与修复

实验三基线为 `4f5864ddc6bf0e83d8ec0aac153f4d2263f9d200`。实验四在 `project/` 延续 Win32、C++20 和 SQLite 应用。2026-12-10 本地续作以 `6ccdac7` 为交接起点，按用户确认把植入样本更新为三类业务逻辑。

## 目录与证据

| 路径 | 内容 |
| --- | --- |
| `project/` | 完整应用源代码、CMake 和四组 CTest |
| `analyze/CppCheck/` | 生产扫描、植入样本前后 XML、核对后的 TP/FP |
| `analyze/ChatGPT/` | 复核问题、五项缺陷结论和相关证据 |
| `analyze/ESBMC/` | 三项业务性质的反例、修复后验证、TP/FP |
| `analyze/injected/` | 积分阈值 B01、库存状态 B02、折扣舍入 B03。定义 `BROKEN` 构建原缺陷版本 |
| `test/` | 历史基线复现、本地测试记录、模糊测试脚本与保存的输入 |
| `.github/workflows/ci.yml` | Windows 构建并执行全部 CTest，Linux 用 libFuzzer 测试生产解析器及 B01 |

## 本地复现

从仓库根目录执行。Windows 使用 MSVC 或 MinGW，离线时将 `<SQLite源码目录>` 替换为含 `sqlite3.c` 与 `sqlite3.h` 的目录。MinGW 配置需加 `-G "MinGW Makefiles"`。

```powershell
cmake -S lab4/project -B build-lab4 -DBUILD_TESTING=ON "-DSQLITE_SOURCE_DIR=<SQLite源码目录>"
cmake --build build-lab4 --config Release --parallel 4
ctest --test-dir build-lab4 -C Release --output-on-failure -V
python lab4/test/reproduce_baseline.py --work <新空目录> --sqlite <SQLite源码目录>
python lab4/test/run_analysis.py --cppcheck <Cppcheck路径> --esbmc <ESBMC路径>
python lab4/test/run_local_fuzz.py --compiler <GCC或Clang路径> --work <新空目录>
```

基线复现脚本需从当前仓库读实验三的两个原始文件，在独立副本替换。默认使用 MinGW，可通过 `--generator` 指定 MSVC。当前环境在已有离线工具目录使用 MinGW GCC 16.2.0、CMake 4.4.5、SQLite 3.54.1。分析使用 Cppcheck 2.22.0、ESBMC 8.8.0。

## 本地结果

- 基线负向回归两项失败。修复后 CTest 4/4 通过，覆盖 21 个价格用例、11 个日期用例，一条跨 7 个模块的集成链，以及原业务规则测试。
- Cppcheck、ESBMC、ChatGPT 分别识别出 2/3、3/3、3/3 个植入样本。ESBMC 修复后在三条性质限定的输入区间 [0,10000] 内验证通过。
- 本地变异驱动同时用于生产解析器和隔离样本。生产解析器与修复后的积分样本各执行 50,007 个输入。保存的 `test/loyalty-counterexample.txt` 可在修复前触发积分断言，修复后同一输入通过。

## 报告与提交交接

1. 本人已修改实验四报告并授权后续交付。以本人修改的 Word 为报告原件，另存插入 CI 截图的版本。`private/lab4/` 保存个人报告与运行证据。
2. GitHub 使用本仓库 `origin` 的 `main`。按仓库流程审阅差异并运行提交检查。课程截图取对应代码提交的 [GitHub Actions 工作流](https://github.com/unfinities/software-engineering-labs/actions/workflows/ci.yml)，核对推送事件、工作流名和完成状态。
3. 将含真实 CI 截图的 Word 转为正式 PDF。课程包 `实验4_学号_姓名.zip` 的顶层文件夹含 `实验报告.pdf`、`project/`、`analyze/` 和 `test/`。离线源代码交付沿用实验三的 SQLite 版本。个人报告、运行截图及课程 ZIP 保存在本地。课程平台由本人提交，截止时间为 2026-12-19 00:10。
