# PCM Agent Demo

> **中科睿智 · PCM 智能体演示平台** —— 面向油龙慧龙集成方的安全生产智能体演示
> （风险识别 Agent + 质量检查 Agent + 知识库 + 每日健康监控）

---

## 📋 速查卡（Ctrl+F 常用）

| 项目 | 值 |
|---|---|
| **公网 API** | `http://114.242.210.44:28080` |
| **内网服务器** | `192.168.192.53`（需 OpenVPN） |
| **SSH** | `ssh chenchen@192.168.192.53` / 密码 `***（见本地安全笔记，勿入库）` |
| **OpenVPN** | `114.242.210.44:1194` |
| **服务器项目路径** | `/home/chenchen/pcm-agent-demo/` |
| **监控脚本路径** | `/home/chenchen/pcm-monitor/` |
| **GitHub Repo** | `https://github.com/18615671199/pcm-agent-demo` |
| **Uvicorn** | `uvicorn --timeout-keep-alive 300` |
| **SQLite DB** | `/tmp/pcm_records.db` |

---

## 🏗️ 项目架构

```
┌─────────────────────────────────────────────────────────┐
│                    浏览器（集成方）                       │
│  risk.html ─┬─ quality.html ─┬─ checklist.html ─ embed.html│
└─────────────┴───────────────┴───────────────────────────┘
                              │ HTTP / SSE
                              ▼
┌─────────────────────────────────────────────────────────┐
│                  FastAPI Backend (uvicorn)               │
│                                                         │
│  ┌──────────────┐    ┌──────────────┐    ┌────────────┐ │
│  │ Risk Agent   │    │ Quality Agent│    │  Storage   │ │
│  │ （风险识别）  │    │ （质量检查）  │    │  (SQLite)  │ │
│  └──────┬───────┘    └──────┬───────┘    └────────────┘ │
│         │                   │                            │
│         ▼                   ▼                            │
│  ┌──────────────────────────────┐                        │
│  │       Agent Runtime          │                        │
│  │  ┌─────────┐ ┌─────────┐    │                        │
│  │  │   LLM   │ │  Tools  │    │                        │
│  │  └─────────┘ └─────────┘    │                        │
│  └──────────────┬───────────────┘                        │
│                 │                                        │
│                 ▼                                        │
│  ┌──────────────────────────────┐                        │
│  │       Knowledge Base         │                        │
│  │  FastEmbed + SQLite Vector   │                        │
│  │  JSA / 深基坑 / 临时用电 ...  │                        │
│  └──────────────────────────────┘                        │
└─────────────────────────────────────────────────────────┘
```

### 数据流

```
用户粘贴任务描述 → Agent 组装 Prompt + 检索知识库
                → SSE 流式返回思考过程
                → 保存结果到 SQLite (storage.py)
                → 前端轮询查询历史记录
```

---

## 📂 目录结构

```
pcm-agent-demo/
├── backend/
│   ├── main.py                  # FastAPI 入口（所有路由）
│   ├── models.py                # Pydantic 数据模型
│   ├── storage.py               # SQLite 持久化
│   ├── agents/
│   │   ├── risk_agent.py        # 风险识别 Agent
│   │   └── quality_agent.py     # 质量检查 Agent
│   ├── runtime/
│   │   ├── agent_base.py        # Agent 基类
│   │   ├── llm.py               # LLM 调用封装
│   │   └── tools.py             # 工具函数
│   ├── knowledge/
│   │   ├── kb.py                # 知识库主逻辑
│   │   ├── chunker.py           # 文档分块
│   │   └── sources/             # 原始文档（PDF/DOC）
│   ├── schemas/
│   │   ├── risk_tables.json     # 风险表结构
│   │   └── quality_checklist.json # 质量检查表
│   └── vector_db/               # 向量数据库文件
├── frontend/
│   ├── risk.html                # 风险识别页面
│   ├── quality.html             # 质量检查页面
│   ├── checklist.html           # 检查清单页面
│   └── embed.html               # 嵌入用 iframe
├── scripts/
│   ├── daily_check.py           # 每日健康检查（20 项测试）
│   ├── run_check.sh             # shell 包装（服务器用）
│   └── daily_run.ps1            # PowerShell 包装（本地用）
├── requirements.txt
└── .github/workflows/daily-check.yml  # GitHub Actions 定时任务
```

---

## 🔌 API 接口

| Method | Path | 说明 |
|---|---|---|
| GET | `/api/health` | 健康检查 |
| GET | `/openapi.json` | OpenAPI Schema |
| POST | `/api/risk/identify` | 风险识别（SSE 流式）|
| POST | `/api/quality/check` | 质量检查（SSE 流式）|
| GET | `/api/risk/list` | 风险记录列表 |
| GET | `/api/risk/{id}` | 风险记录详情 |
| GET | `/api/quality/list` | 质量记录列表 |
| GET | `/api/quality/{id}` | 质量记录详情 |
| GET | `/api/quality/{id}/query` | 二次查询 Agent 结果 |
| POST | `/api/kb/rebuild` | 重建知识库 |
| GET | `/api/kb/status` | 知识库状态 |

---

## 🚀 部署 & 启动

### 服务器（192.168.192.53）

```bash
# 1. SSH 登录
ssh chenchen@192.168.192.53

# 2. 进入项目
cd /home/chenchen/pcm-agent-demo/

# 3. 启动后端（已在运行中）
uvicorn backend.main:app --host 0.0.0.0 --port 28080 \
    --timeout-keep-alive 300 --reload &

# 4. 停止（如果需要）
pkill -f "uvicorn backend.main:app"
```

### 环境变量（可选 `.env`）

```
# 服务器上 uvicorn 跑在 0.0.0.0:28080，公网映射已配好
# 知识库文件需要首次运行自动构建（访问 /api/kb/rebuild）
```

### 服务器 Node.js / agently-cli（监控用）

```bash
# Node.js 装在用户目录（无 sudo）
export PATH=$HOME/.local/node/bin:$PATH

# agently-cli 已全局装在 ~/.local/node/bin/
agently-cli auth status   # 看是否已登录
```

---

## 🌐 远程开发指南（回家/出差）

### 方案一：OpenVPN + Trae Remote SSH（推荐）

```
家里电脑 → OpenVPN 连上公司内网 → Trae Remote SSH → 192.168.192.53
```

**步骤：**

1. **装 OpenVPN**：双击 `Win.zip` 里的安装包
2. **导入配置**：导入 `OpenVPN-Client.ovpn`（目标 `114.242.210.44:1194`）
3. **连接 VPN** → 浏览器访问 `http://192.168.192.53:28080/api/health` 验证
4. **Trae Remote SSH**：
   - `Ctrl+Shift+P` → "Remote-SSH: Connect to Host"
   - 添加：`Host pcm-server` / `HostName 192.168.192.53` / `User chenchen`
   - 密码：`***（见本地安全笔记，勿入库）`
5. **在 Trae 里打开** `/home/chenchen/pcm-agent-demo/`

> **Trae 远程开发特性：** AI 补全、Agent 对话全功能可用，和本地开发体验一致。
> 官方文档：https://docs.trae.cn/ide_ssh-remote

### 方案二：直接公网调试（不需要 VPN）

- **API**：`http://114.242.210.44:28080/api/health`
- 公网映射已配好，但**只能调 API，不能 SSH 进去改代码**

### 关键提醒

- 服务器 **24/7 在线**，不依赖公司电脑开机
- GitHub PAT 已配好，SSH 有两种：公网 VPN 进内网 `192.168.192.53`
- 回家后第一时间验证 OpenVPN + Trae Remote SSH 通不通

---

## ⏰ 每日健康监控（双轨保障）

### 测试清单（20 项）

| 类别 | 数量 | 检查点 |
|---|---|---|
| 📡 基础连通 | 3 | health, openapi.json (16 paths), schema 含 work_task_desc |
| 📄 静态页面 | 4 | risk.html, quality.html, checklist.html, embed.html |
| 🔥 风险识别 SSE | 4 | HTTP 200, 事件完整, ≥5 条, 已保存 |
| 📋 质量检查 SSE | 6 | iframe query, SSE 200, 事件完整, ≥5 条, 已保存, 二次 query=found |
| 🗃️ 记录查询 | 3 | risk 列表, quality 列表, quality 详情 |

### 轨道 A：服务器 crontab（主力，每日 3 人）

```
⏰ 07:00 北京时间 = 23:00 UTC（前一天）
📬 收件人：chenchen / liutianfeng / zhaozhen
```

crontab 配置（`crontab -e`）：
```
0 23 * * * PATH=$HOME/.local/node/bin:$PATH && \
  cd $HOME/pcm-monitor && \
  bash run_check.sh 2>&1 | tee cron_run.log && \
  agently-cli message +send \
    --to chenchen@zhongshuruizhi.com \
    --to liutianfeng@zhongshuruizhi.com \
    --to zhaozhen@zhongshuruizhi.com \
    --subject "[PCM Daily] Auto Report $(date +\%Y-\%m-\%d)" \
    --body-file scripts/test_report.md \
    --confirmed 2>&1 | tee cron_send.log
```

手动验证：
```bash
cd ~/pcm-monitor && bash run_check.sh   # 应该看到 20/20 PASS
```

### 轨道 B：GitHub Actions（备份，云端跑）

```
⏰ 同 crontab：0 23 * * *
📬 收件人：chenchen@zhongshuruizhi.com（Resend 测试模式限制）
🔐 Secret：RESEND_API_KEY = re_***（已存 GitHub Secret，Resend 测试模式）
```

手动触发：Actions → Run workflow → 查看 Run → Download artifact

### 为什么双轨？

| | 服务器 crontab | GitHub Actions |
|---|---|---|
| 邮件覆盖 | 3 人 ✅ | 1 人（测试模式）|
| 依赖 | 服务器在线 | GitHub 在线 |
| 网络 | 内网直接打 API | 走公网 `114.242.210.44:28080` |
| 告警粒度 | 服务器挂了就停 | GitHub 挂了就停 |

---

## 🔧 故障排查

### uvicorn 挂了

```bash
# 服务器上
ps aux | grep uvicorn          # 看还活着不
tail -f /tmp/pcm_records.db    # 看 DB 还在不在
# 重启
cd /home/chenchen/pcm-agent-demo && \
nohup uvicorn backend.main:app --host 0.0.0.0 --port 28080 --timeout-keep-alive 300 > /tmp/uvicorn.log 2>&1 &
```

### 知识库未构建

```bash
curl http://114.242.210.44:28080/api/kb/rebuild -X POST
```

### agently-cli 没邮件（OAuth 过期）

```bash
export PATH=$HOME/.local/node/bin:$PATH
agently-cli auth login          # 输出 URL + code，本地浏览器打开授权
```

### crontab 没跑

```bash
crontab -l                      # 看配置还在不
ls -la ~/pcm-monitor/cron_*.log # 看最近的日志
date                            # 确认服务器时区是 UTC
```

### GitHub Actions 没发邮件

- 确认 Secret `RESEND_API_KEY` 还在
- Resend 测试模式**只能发到注册邮箱**（chenchen@zhongshuruizhi.com）
- 要发 3 人需在 Resend Dashboard 验证 `zhongshuruizhi.com` 域名 + 加 DNS 记录

---

## 🔑 敏感信息速查（注意安全）

| 凭据 | 值 | 备注 |
|---|---|---|
| 服务器 SSH 密码 | `***（见本地安全笔记，勿入库）` | |
| GitHub PAT | （已存 GitHub Secret，缺 workflow scope，更新 workflow 需重新生成带 scope 的 PAT） | |
| Resend API Key | `re_***（已存 GitHub Secret，Resend 测试模式）` | 测试模式，已存 GitHub Secret |
| agently-cli token | 服务器 `~/.agently-cli/` | 每台机器单独 OAuth（DPAPI vs keyring 不通用）|

---

## 📞 联系人

- **项目 owner**：chenchen（中科睿智）
- **集成方**：油龙慧龙
- **需求驱动**：油龙慧龙催进度，演示优先

---

## 📝 待办

- [ ] Resend 域名验证 → GitHub Actions 也能发 3 人
- [ ] GitHub PAT 加 `workflow` scope → 修复 workflow 自动更新
- [ ] 服务器加 systemd service → uvicorn 自动重启（不用 nohup）
- [ ] 项目推完整备份到 GitHub（当前只有监控脚本推了）
