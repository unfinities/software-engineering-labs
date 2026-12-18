# 实验五　API 设计与 Docker 容器化

校园二手交易系统，公共约定 v0.1，项目标识 `market`，契约标识 `common-v1`。实验四的 Win32 程序保持原样，HTTP 版本按 Linux 环境独立构建。两者不共用数据库文件。

## 从前序实验到 HTTP

- `code/app/schema.sql` 沿用 `lab4/project/src/service.cpp` 的整段 items 表定义。`Market.add_item` 复用 ApplyItem 的参数化草稿 INSERT，保留 seller_id、price_fen 和版本号等字段。服务端取当前管理员为卖家，生成标题并补全分类、描述、成色和地点。
- 将原有注册、登录、角色校验和商品操作所需逻辑移植到 Python 标准库，隔离 Win32 和 Windows 专有系统调用。`app/main.py` 负责 HTTP、JSON、状态码和事务，`app/market.py` 负责账号及商品操作。没有复制整个 GUI、预约和交接流程。预约接口仅按题目要求进行设计。
- 按本次约定，商品标价是 0 至 1000000 的整数，单位为分。JSON 数字按十进制精确校验，990.0 和 990 等价。拒绝隐式零值、布尔值和未声明字段。公共记录中买家可查看全部未删除商品，管理员可写入。此规则独立于原桌面端的上架审核流程。
- 每个请求一个 SQLite 连接。写事务使用 BEGIN IMMEDIATE 串行处理并发写入，初始化标记和管理员同事务提交。密码使用独立随机盐派生，独立会话按摘要索引。退出只撤销当前会话，角色或状态实际变化时撤销目标的所有会话。初始化令牌仅在运行时从环境变量读取。

## 复测

按手册保留 `code/wheels/`。当前仅使用基础镜像内的标准库和项目源码，`requirements.txt` 不含第三方包，离线下载结果为 0 个 wheel。打包时保留目录和其中的说明文件。若后续引入第三方库，应在 linux/amd64 环境备齐所需 wheel，同步调整 .dockerignore 和 Dockerfile 的离线安装步骤。

从本目录执行。Windows 直接使用 Python 3.12，无需 Docker 和第三方包。测试仅绑定回环地址，使用临时空目录和随机凭据，重复运行不会重用之前的数据。

```powershell
python -X utf8 -B test_market.py
```

在已缓存课程 `python:3.12-slim` 的 Linux/amd64 Docker 环境下执行以下命令。最后一行的路径应指向解压后的原版评测器。

```sh
docker build --network=none --pull=false -t lab5:local code
python3 -B test_market.py --image lab5:local
python3 /path/to/lab5-offline-judge/lab5.py --image lab5:local
```

自测器的 `--report` 参数可指定私有目录中的 JSON 输出路径。两个测试器均使用临时容器与卷，在重建验证完成后清理本次资源。不要对日常使用的数据库运行测试。

需要手动调用时可单独创建新卷。以下 Bash 命令仅用于首次启动。保留同一终端变量和数据卷即可重建。不要把密码或令牌写进源码、镜像或报告。

```sh
export COURSE_BOOTSTRAP_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
volume=$(docker volume create)
docker run -d --name market-lab5 -p 127.0.0.1:8080:8080 -e COURSE_BOOTSTRAP_TOKEN -v "$volume:/data" lab5:local
curl http://127.0.0.1:8080/v1/ready
```

## 接口

| 方法与路径 | 调用条件与输入 | 成功结果 |
| --- | --- | --- |
| GET /v1/ready | 无需登录 | 200，含 initialized |
| POST /v1/bootstrap | 初始化 Bearer 令牌，username、password | 201，初始管理员 |
| POST /v1/accounts | 已初始化，username、password，可选 displayName | 201，启用的 buyer |
| POST /v1/auth/login | username、password | 200，accessToken、tokenType、user |
| GET /v1/me | 登录 | 200，当前账号 |
| POST /v1/auth/logout | 登录 | 204，空正文 |
| GET /v1/accounts | 管理员 | 200，按 ID 的 ASCII 序列出所有账号 |
| PUT /v1/accounts/{accountId}/access | 管理员，完整 role 和 status，不能修改本人或初始管理员 | 200，更新后的账号 |
| POST /v1/item | 管理员，value | 201，新 id |
| GET /v1/item | 登录 | 200，items 数组 |
| GET /v1/item?id=I1 | 登录 | 200，id 和 value |
| PATCH /v1/item?id=I1 | 管理员，value | 200，原 id 和新 value |
| DELETE /v1/item?id=I1 | 管理员 | 204，空正文 |

受保护接口先校验登录，再检查权限，最后校验参数。响应按约定区分 400、401、403、404、409、415、422。支持 admin 和 buyer 两种角色。

## 本地验证和交接

2026-12-18，课程评测包 common-v1+061be47f66fb9a393354 的 SET 通过，P0 至 P5 全部通过。Docker 27.5.1，linux/amd64，基础镜像清单摘要 `sha256:4a68d3169325c47e1bafbb86425220f03fbdff6f079a419e8d39407183288217`。Windows 本地进程和 Docker 各通过 102 项补充检查，包括并发初始化与注册、越权拒绝、登录会话撤销、金额边界、删除后 ID 不复用和重建持久化。

本人确认网站测试通过。正式包沿用 v2 测试包的全部 code/ 文件，逐文件核对一致。报告由本人编辑的 Word 只读导出。正式 ZIP 根目录仅含 `report.pdf` 与 `code/`，保留 `code/wheels/README.txt`。从最终 ZIP 解压后，在禁用网络和构建缓存的条件下重建镜像，102 项自测、SET 和 6 组公开样例全部通过。

个人报告、压缩包、课程附件和测试截图只在本地保存。交接记录和文件校验清单位于被忽略的 `private/lab5/`，正式提交包另存于 `private/submission/`。
