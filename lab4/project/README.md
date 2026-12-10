# CampusMarket 实验四代码

Windows C++20、Win32 GUI、SQLite。以实验三为基线，新增输入编码校验、数据库初始化异常资源回收，及边界/回归/集成测试。

从仓库根目录运行 `cmake -S lab4/project -B build-lab4 -DBUILD_TESTING=ON`，然后 `cmake --build build-lab4 --config Release` 和 `ctest --test-dir build-lab4 -C Release --output-on-failure -V`。
程序为 `build-lab4/Release/CampusMarket.exe`（MSVC），MinGW 在构建目录根部。
第一次运行通过注册页初始化管理员，默认没有固定密码。可使用 `--data-dir <独立目录>` 隔离测试数据。
SQLite 源码可通过 `-DSQLITE_SOURCE_DIR=<离线目录>` 指定，未指定则按哈希校验下载。
`validation.cpp` 为生产价格与日期校验，供应用和两种模糊测试驱动共用。
`../analyze/injected` 存放独立的积分、库存与折扣业务样本。应用构建只使用 `project/` 内的代码。
