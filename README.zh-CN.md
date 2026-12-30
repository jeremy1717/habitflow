# HabitFlow

[![CI](https://github.com/jeremy1717/habitflow/actions/workflows/ci.yml/badge.svg)](https://github.com/jeremy1717/habitflow/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

> 一款友好、数据保存在本地的习惯打卡应用，支持连续天数、打卡记录、每日洞察和现代化 Web 界面。

[English](README.md) | 简体中文

HabitFlow 是一个小巧的全栈应用：后端基于 FastAPI + SQLite，提供带 OpenAPI
文档的 JSON API，并由应用自身托管一个零外部依赖的 Web 界面。所有数据都保存在
本机的一个 SQLite 文件中——无需账号、无需云端、没有遥测。

## 功能特性

- **每日打卡** —— 在习惯卡片上点击最近七天中的任意一天即可打卡；可以补打卡
  （从习惯创建日期到今天的任意一天），再次点击即可取消。
- **真正的连续天数引擎** —— 当前连续天数（当天结束前不算断签）、最长连续天数、
  近 7 天打卡次数，以及从习惯创建之日起计算的 30 天完成率。
- **30 天活跃概览** —— 活跃习惯的每日打卡次数与完成率、今日打卡数、区间内打卡数、
  最佳当前连续天数，并以柱状图展示。
- **完整的习惯管理** —— 名称、表情符号与主题色；归档与恢复（归档后只读并保留历史）；
  删除时级联清理；活跃习惯名称大小写不敏感且唯一。
- **友好的 Web 界面** —— 响应式布局、带实时预览的原生 `<dialog>` 表单、无障碍控件、
  Toast 提示，不请求任何外部资源（无 CDN、无网络字体、无构建步骤）。
- **CSV 导出** —— 一键或一个请求即可导出全部打卡记录（包含已归档习惯）。
- **简洁的 JSON API** —— 在 `/api/docs` 提供交互式 Swagger UI，状态码语义清晰
  （`201`/`200`/`204`/`404`/`409`/`422`），错误响应统一为 `{"detail": ...}`。
- **本地优先的存储** —— 启用 WAL 模式的 SQLite，带外键约束与 schema 版本控制，
  默认存放于各平台用户数据目录，可通过命令行参数或环境变量配置。
- **经过测试、跨平台** —— 提供 pytest 测试套件与冒烟脚本，CI 覆盖 Linux、macOS、
  Windows 上的 Python 3.11 与 3.13。

## 安装

### 从源码安装

```bash
git clone https://github.com/jeremy1717/habitflow.git
cd habitflow

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e .
```

环境要求：Python 3.11 或更高版本。

## 快速开始

```bash
habitflow
```

```text
HabitFlow 0.1.0 is running at http://127.0.0.1:8000 (database: /home/you/.local/share/habitflow/habitflow.db)
```

在浏览器中打开 <http://127.0.0.1:8000>，创建一个习惯并开始打卡即可。
也可以用 `python -m habitflow` 启动同一个服务。

更习惯用 API？界面上的每个操作都有对应的 JSON 接口：

```bash
# 创建习惯
curl -X POST http://127.0.0.1:8000/api/habits \
  -H "Content-Type: application/json" \
  -d '{"name": "每天读书", "emoji": "📚"}'

# 今日打卡（幂等：新建返回 201，已存在返回 200）
curl -X PUT http://127.0.0.1:8000/api/habits/1/checkins/2026-12-30

# 近 30 天概览统计
curl "http://127.0.0.1:8000/api/stats/overview?days=30"

# 导出全部打卡记录为 CSV
curl -O http://127.0.0.1:8000/api/export.csv
```

## 使用说明

```text
habitflow [--host HOST] [--port PORT] [--db PATH] [--version]
```

| 选项 | 说明 |
| --- | --- |
| `--host HOST` | 监听地址（默认 `127.0.0.1`）。 |
| `--port PORT` | 监听端口，取值 `1`–`65535`（默认 `8000`）。 |
| `--db PATH` | SQLite 数据库文件路径。 |
| `--version` | 打印版本号后退出。 |

环境变量（命令行参数优先级更高）：

| 变量 | 说明 |
| --- | --- |
| `HABITFLOW_HOST` | 监听地址。 |
| `HABITFLOW_PORT` | 监听端口。 |
| `HABITFLOW_DB` | SQLite 数据库文件的完整路径（数据设置中优先级最高）。 |
| `HABITFLOW_HOME` | 存放 `habitflow.db` 的目录。 |

默认数据位置：

| 平台 | 默认数据库路径 |
| --- | --- |
| Windows | `%APPDATA%\habitflow\habitflow.db` |
| macOS | `~/Library/Application Support/habitflow/habitflow.db` |
| Linux | `$XDG_DATA_HOME/habitflow/habitflow.db`（或 `~/.local/share/habitflow/habitflow.db`） |

### HTTP API

基础路径为 `/api`。交互式文档位于 `/api/docs`，OpenAPI schema 位于
`/api/openapi.json`。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/health` | 存活检查：`{"status": "ok", "version": "0.1.0"}`。 |
| `GET` | `/api/habits?include_archived=false` | 列出习惯及其统计数据和最近七天状态。 |
| `POST` | `/api/habits` | 创建习惯（`201`）。请求体：`name`，可选 `emoji`（默认 `✅`）与 `color`（默认 `#6366f1`）。 |
| `GET` | `/api/habits/{habit_id}` | 获取单个习惯。 |
| `PATCH` | `/api/habits/{habit_id}` | 修改 `name`、`emoji`、`color` 和/或 `archived`。 |
| `DELETE` | `/api/habits/{habit_id}` | 删除习惯及其打卡记录（`204`）。 |
| `GET` | `/api/habits/{habit_id}/checkins?start=&end=` | 列出打卡日期，可选起止范围（含端点）。 |
| `PUT` | `/api/habits/{habit_id}/checkins/{day}` | 某天打卡。新建返回 `201`，已存在返回 `200`。 |
| `DELETE` | `/api/habits/{habit_id}/checkins/{day}` | 取消某天打卡（`204`）。 |
| `GET` | `/api/stats/overview?days=30` | 概览统计与每日序列（`days` 取值 `1`–`365`）。 |
| `GET` | `/api/export.csv` | 导出全部打卡记录为 UTF-8 CSV（`habit_id,habit_name,emoji,day,checked_at`）。 |

状态码：习惯或打卡不存在返回 `404`；活跃习惯重名、对已归档习惯修改打卡返回 `409`；
请求体、日期或范围非法返回 `422`。参数校验错误使用 FastAPI 标准的 `detail` 数组；
业务错误返回 `{"detail": "message"}`。

### 连续天数与完成率的计算规则

- **当前连续天数**：从今天往前数连续打卡的天数。如果今天尚未打卡，则从昨天开始数
  ——今天结束之前不算断签。
- **最长连续天数**：该习惯全部历史中最长的一段连续打卡天数。
- **近 7 天打卡数**：今天及之前六天内的打卡次数。
- **30 天完成率**：窗口内打卡次数除以有效天数，有效天数从 `today - 29` 与习惯创建日期
  两者中较晚的一天开始计算。当天创建的习惯，打卡后完成率为 `1.0`，未打卡为 `0.0`。
- **概览统计**：只统计活跃（未归档）习惯；即使请求的每日窗口更短，最佳当前连续天数
  仍按每个活跃习惯的完整历史计算。

## 项目结构

```text
habitflow/
├── .github/                        # CI 工作流、Issue 表单、PR 模板、Dependabot
├── scripts/
│   └── smoke.py                    # CI 使用的最小端到端冒烟检查
├── src/habitflow/
│   ├── __init__.py                 # 版本信息
│   ├── __main__.py                 # `python -m habitflow` 入口
│   ├── app.py                      # FastAPI 应用工厂
│   ├── cli.py                      # `habitflow` 命令行入口
│   ├── config.py                   # 环境变量与数据目录
│   ├── database.py                 # SQLite 连接、schema 与版本控制
│   ├── dependencies.py             # 每请求的服务装配
│   ├── errors.py                   # 领域异常及其 HTTP 映射
│   ├── repository.py               # 习惯、打卡与导出的 SQL 查询
│   ├── schemas.py                  # Pydantic 请求/响应模型
│   ├── services.py                 # 业务规则与校验
│   ├── streaks.py                  # 纯函数实现的连续天数与统计
│   ├── routers/                    # HTTP 路由（habits、check-ins、insights）
│   └── static/                     # HTML、CSS、原生 JS 与 favicon
├── tests/                          # pytest 测试套件
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── pyproject.toml
└── README.md
```

## 开发

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"

python -m pytest                 # 单元测试 + API 测试
python scripts/smoke.py          # 端到端冒烟检查
node --check src/habitflow/static/app.js   # 可选的 JS 语法检查
```

前端没有构建步骤：直接修改 `src/habitflow/static/` 下的文件并刷新页面即可。
更多约定请参阅 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可证

[MIT](LICENSE) © 2026 Jack Mart
