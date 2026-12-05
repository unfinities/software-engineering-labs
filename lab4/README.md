# 实验四：软件分析、测试与修复

基线为本仓库实验三提交 `4f5864ddc6bf0e83d8ec0aac153f4d2263f9d200`。
`project/` 为独立的实验四 C++20 桌面程序副本，保留实验一至三冻结材料。

- `analyze/CppCheck`：Cppcheck 2.22.0 XML 和抽样核验 JSON。
- `analyze/ChatGPT`：本次模型分析提示、判断及复核证据。
- `analyze/ESBMC`：ESBMC 8.8.0 的三组反例及修复后验证。
- `analyze/injected`：三类刻意植入的缺陷，只供分析与测试，不进入应用构建。
- `test/`：分析重现脚本、libFuzzer 目标及测试记录。
- `.github/workflows/ci.yml`：Windows 全部测试和 Linux libFuzzer/ASan/UBSan。

报告先交付本地 `private/lab4/实验报告.docx` 供本人修订。当前为阶段成果，尚未制作最终 PDF、正式提交 ZIP 或最终标签。

## 复现

Windows：`cmake -S lab4/project -B build-lab4 -DBUILD_TESTING=ON`，
`cmake --build build-lab4 --config Release`，
`ctest --test-dir build-lab4 -C Release --output-on-failure -V`。
可通过 `-DSQLITE_SOURCE_DIR=...` 指定实验三相同的 SQLite 离线源码。

分析：`python lab4/test/run_analysis.py --cppcheck <工具绝对路径> --esbmc <工具绝对路径>`。
模糊测试的完整编译、种子、运行次数及崩溃重放命令见工作流。

形式化验证仅覆盖独立的三种内存缺陷样本，并不代表验证了整个 Win32/SQLite 应用。
生产代码的解析器直接提取为 `validation.cpp`，由 GUI、单元测试与 libFuzzer 共用，避免测试复制算法。

## 工具文档

- [Cppcheck 官方手册](https://cppcheck.sourceforge.io/manual.html)
- [ESBMC 官方仓库与发布](https://github.com/esbmc/esbmc)
- [LLVM libFuzzer 文档](https://llvm.org/docs/LibFuzzer.html)

测试仅使用隔离临时目录和随机生成的测试凭据，公开日志不含真实账号、联系方式或运行数据库。
