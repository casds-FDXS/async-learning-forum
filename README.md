# AI 协作学习论坛

这是一个面向课程讨论场景的本地原型项目。项目通过静态论坛页面承载学生讨论，并由 Django 后端提供 API、JSON 数据存储和 AI 智能体调用。

## 核心功能

- 首页、板块列表、板块帖子列表、发帖、帖子详情与评论。
- 勾选一条或多条评论，让 AI 定向识别讨论内容。
- `@学生`、`@专家`、`@答疑` 在评论中触发对应智能体。
- “三类协同”按顺序调用学生讨论、专家评估、答疑三个智能体，降低连续 API 请求失败风险。
- 独立“想法打磨与思考区”，使用苏格拉底提问智能体进行私有预览，不写入公共评论区。
- 未配置 DeepSeek API Key 时会使用模拟 AI 回复，保证课堂演示不断流。
- 首页提供轻量后台管理入口，可进行用户管理、发言记录查看与内容隐藏/恢复。

## 目录说明

```text
backend/             Django 后端与 API
Tzy1234/             前端页面与静态资源
read/                项目说明、启动、API、测试与展示文档
scripts/             Anaconda 启动与检查脚本
environment.yml      Conda 环境定义
项目本地化说明.md     给学弟部署用的根目录说明
```

## 最快启动命令

后端终端：

```powershell
Set-Location -LiteralPath "C:\Users\wei\Desktop\作业与资料\ai产品开发\ai产品工程与提示词工程\zero"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\start_backend_conda.ps1
```

前端终端：

```powershell
Set-Location -LiteralPath "C:\Users\wei\Desktop\作业与资料\ai产品开发\ai产品工程与提示词工程\zero"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\start_frontend_conda.ps1
```

本机前端首页：`http://127.0.0.1:5500/index.html`

本机管理员后台：`http://127.0.0.1:5500/admin.html`

局域网访问：脚本会打印 `LAN frontend`，手机或另一台电脑打开 `http://你的IPv4:5500/index.html` 即可；后端 API 对应 `http://你的IPv4:8080/api/`。

如果 8080 已被旧后端占用，可以临时用其他后端端口，例如 `http://你的IPv4:5500/index.html?apiPort=8081`；也可以传完整地址：`?apiBaseUrl=http://你的IPv4:8081/api`。

更完整说明见 `read/01_启动说明.txt`。

## Anaconda 快速启动

本项目不要求手动进入 `base`，也不建议污染 `base`。推荐直接在项目根目录运行脚本，脚本会自动选择独立环境：

1. 优先使用项目内 `.conda_ai_forum` 环境。
2. 如果项目内环境不存在，则使用 Conda 环境名 `ai_forum`。

如果学弟电脑还没有环境，先在项目根目录执行一次：

```powershell
conda env create -f environment.yml
```

后续不需要 `conda activate`，直接用脚本。

## 启动后端

在项目根目录打开 PowerShell：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\start_backend_conda.ps1
```

后端地址：

```text
http://127.0.0.1:8080/api/
http://你的IPv4:8080/api/
```

健康检查：

```text
http://127.0.0.1:8080/api/ping
http://你的IPv4:8080/api/ping
```

## 启动前端

另开一个 PowerShell，同样在项目根目录执行：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\start_frontend_conda.ps1
```

前端首页：

```text
http://127.0.0.1:5500/index.html
http://你的IPv4:5500/index.html
```

脚本默认监听 `0.0.0.0`，支持同一局域网内双端访问。若只想本机访问，可追加 `-BindHost 127.0.0.1`。

## 运行检查

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\check_conda.ps1
```

该脚本会检查：

- Django `check`
- Python 编译
- Django 后端测试
- 前端 JS 语法

## 配置真实 AI Key

复制后端环境变量模板：

```powershell
Copy-Item backend\.env.example backend\.env
```

然后修改 `backend/.env`：

```env
DEEPSEEK_API_KEY=你的真实Key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-flash
AI_MIN_INTERVAL_SECONDS=0.8
AI_ALLOW_MOCK_FALLBACK=true
```

注意：不要把真实 `backend/.env` 发给别人，不要把 API Key 写到前端代码里。


## 管理系统

首页提供“管理员进入”按钮，进入 `admin.html`。管理系统不是 Django 默认后台，而是本项目的轻量本地管理台。

后端管理接口需要请求头：

```text
X-Admin-Token: 管理员口令
```

管理员口令配置在 `backend/.env`：

```env
ADMIN_ACCESS_TOKEN=admin123
```

可管理内容：

- 查看统计概览。
- 查看按昵称聚合的用户列表。
- 限制或解除某个昵称继续发言。
- 查看帖子、普通评论、AI 回复等发言记录。
- 隐藏或恢复帖子、评论。隐藏内容不会在普通论坛页面显示，但管理台仍可恢复。

管理员口令只从 `backend/.env` 读取；请在本地自行设置，不要写入前端代码或提交到 Git。

## 不使用 Anaconda 启动

如果电脑没有 Anaconda，也可以用普通 Python 运行。建议 Python 3.10 或以上。

脚本会自动创建项目内 `.venv` 并安装依赖。首次运行需要联网。

后端：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\start_backend_plain.ps1
```

前端另开终端：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\start_frontend_plain.ps1
```

检查：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\check_plain.ps1
```
## 当前状态

- 后端测试：26 条，已覆盖健康检查、发帖、评论、AI 生成、AI 预览不落库、@ 答疑触发、非法 agentType、selectedCommentIds 校验、后台口令、用户限制和内容隐藏等关键路径。
- 前端 JS：所有页面脚本可用 `node --check` 检查。
- 数据文件：`backend/data/data.json` 使用 UTF-8 中文演示数据。
- 轻量后台：`admin.html` 可用，管理 API 需要 `X-Admin-Token`。
- Django 调试管理端：`/admin/` 不暴露，需要调试时通过 `ENABLE_DJANGO_ADMIN=true` 开启 `/debug-admin/`。

## 展示入口

推荐演示帖子：

```text
课程讨论区 -> 如何理解协作学习中的知识建构？
```

推荐演示动作：

1. 勾选两条普通评论。
2. 输入“请分析这两条评论的分歧点和可改进方向。”
3. 点击“专家评估”。
4. 在评论框输入 `@答疑 我不太理解共同认识是如何形成的，可以解释一下吗？`
5. 点击“三类协同”。
6. 在“想法打磨与思考区”输入一个未成熟想法并点击“开始追问”。










后台 CORS 说明：管理系统会使用 X-Admin-Token 请求头，后端已在 CORS 配置中允许该请求头。如果修改后端配置或 .env，请重启后端服务。


