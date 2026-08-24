# OJ_html · 在线测评系统（Web 版）

模仿 `OJ_web` 的在线测评系统，前后端 + 题库功能对齐，适合课程展示与第二人复现。

## 功能

- 用户系统：注册 / 登录 / 退出，JWT 鉴权（admin / contestant / judger 三角色）
- 题库：21 道题（1001 A+B … 1021 矩阵转置），分页、搜索、详情（描述 / 输入输出 / 样例 / 限制）
- 代码编辑器：C++ / C，支持 Tab 缩进
- 运行样例：服务端 g++ 编译运行当前输入，即时看输出与编译错误
- 提交评测：排队 → 编译 → 评测 → 终态（AC / WA / CE / TLE / MLE / RE / SE），真实 g++ 逐测试点比对
- 我的提交：历史列表 + 详情弹窗（源码、编译信息、运行信息、错误原因）

## 技术栈

- 后端：Python FastAPI + SQLAlchemy + SQLite + JWT（`backend/`，结构同 OJ_web）
- 评测机：`judge/judge_daemon.py`（零第三方依赖，真实 g++ 编译运行）
- 前端：单文件 `index.html`（原生 HTML/JS，由后端静态托管，无需 Node 构建）

## 启动（Windows PowerShell，从仓库根目录）

```powershell
# 一键启动：后端（8000）+ 评测机，各开一个新窗口
powershell -ExecutionPolicy Bypass -File scripts/start_all.ps1
```

浏览器打开 `http://localhost:8000`，登录 `demo_user / demo123`。

- 首次运行：`start_backend.ps1` 自动创建虚拟环境、安装依赖、建库并 seed 21 题。
- 分步启动：`scripts/start_backend.ps1` + `scripts/start_judge.ps1`。
- 停止：各窗口 `Ctrl+C`；端口占用按端口杀：
  `Get-NetTCPConnection -LocalPort 8000 -State Listen | % { Stop-Process -Id $_.OwningProcess -Force }`

## 前置条件

- Python 3.11+
- 真实评测需要 g++（本机已装 w64devkit / MinGW 或系统 g++）；没有则提交回传 `judge_error`（降级路径）。可用环境变量 `CXX` 指向编译器路径。

## 数据与重置

- 数据库：`backend/data/app.db`（由 seed 生成）
- 重置：删除该文件后重新运行 `start_backend.ps1`（自动 seed 3 账号 + 21 题）

## API 摘要

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/v1/auth/register` | 注册 |
| POST | `/api/v1/auth/login` | 登录拿 token |
| GET | `/api/v1/auth/me` | 当前用户 |
| GET | `/api/v1/problems` | 题库分页（`?page=&page_size=&keyword=`） |
| GET | `/api/v1/problems/{pid}` | 题目详情 |
| POST | `/api/v1/submissions` | 提交代码 |
| GET | `/api/v1/submissions` | 我的提交列表 |
| GET | `/api/v1/submissions/status?ids=` | 批量状态轮询 |
| GET | `/api/v1/submissions/{sid}` | 提交详情（含错误信息） |
| POST | `/api/v1/run` | 运行样例（编译 + 运行输入，返回输出/编译错误） |

完整契约见 OJ_web 的 `docs/api.md`（OJ_html 后端接口与其一致）。
