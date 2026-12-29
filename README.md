# Job Scout AI

[English](#english) | [中文](#中文)

---

## English

AI-powered job search and interview preparation platform built with an **Agent-to-Agent (A2A)** architecture. The system chains multiple specialized agents through a LangGraph orchestrator to deliver end-to-end job discovery and personalized interview coaching.

### Architecture

```
Frontend (Streamlit)
    ├──► Agent 2 (Answer feedback)
    ▼
Module D (LangGraph Orchestrator)
    │
    ├──► Agent 1 (Job Scout)        — SerpAPI + Gemini LLM
    ├──► Module A (Vector DB)       — Resume tips via ChromaDB
    ├──► Agent 2 (Interview Prep)   — Gemini LLM question generation
    └──► Agent B (Cost of Living)   — City cost analysis + Gemini AI insights
```

Module D orchestrates the full pipeline: **Agent 1** runs first, then **Module A**, **Agent 2**, and **Agent B** run in parallel, minimizing total latency.

| Service | Port | Description |
|---------|------|-------------|
| Agent 1 | 8080 | Searches jobs via SerpAPI, structures results with Gemini |
| Agent 2 | 8081 | Generates tailored interview questions per job + resume |
| Agent B | 8083 | Evaluates cost of living and salary affordability per city |
| Module A | 8000 | Vector database for resume tips (ChromaDB + SentenceTransformers) |
| Module D | 8082 | LangGraph StateGraph orchestrator, chains all agents |
| Frontend | 8501 | Streamlit web UI with job cards, salary display, interview chat |

### Features

- **Job Search** — Real-time web search with structured extraction (title, company, salary, skills, apply link)
- **Interview Prep** — 3 tailored questions per job (Technical / Behavioral / Role-Specific) with rationale; a job is skipped if generation fails
- **Resume Tips** — Vector similarity search against curated tips database
- **Resume Upload** — PDF/TXT parsing for personalized question generation
- **Caching** — 10-min TTL cache on Agent 1 to save API quota on repeated searches
- **Cost of Living** — Agent B evaluates salary affordability per city (Comfortable / Moderate / Tight)
- **AI Interview Coach** — Submit answers and receive LLM-generated feedback with a 1-10 score
- **Demo Mode** — The frontend shows sample data when it can't connect to Module D; grading answers still needs Agent 2
- **Orchestrator** — Module D handles CORS, logs request IDs, and rate-limits pipeline calls. To enable pipeline authentication, set the same nonempty `API_KEY` in Module D and the frontend.
- **Linode Deployment** — See the [deployment guide](docs/DEPLOY_LINODE.md) for HTTPS deployment with Caddy

### Quick Start

#### Prerequisites

- Python 3.11+
- API keys: `GOOGLE_API_KEY` (Gemini) and `SERPAPI_API_KEY`

#### Option 1: Local (Windows)

1. Create a `.env` file in the project root:
   ```
   GOOGLE_API_KEY=your_google_api_key
   SERPAPI_API_KEY=your_serpapi_key
   ```

2. Install dependencies:
   ```bash
   pip install -r frontend_ui/requirements.txt
   pip install -r agent1_scout/requirements.txt
   pip install -r agent2_questions/requirements.txt
   pip install -r module_d_langgraph/requirements.txt
   pip install -r agent_b_cost/requirements.txt
   pip install -r module_a_vectordb/requirements.txt
   ```

   To run the [tests](tests/README.md) from the repository root:
   ```bash
   pip install pytest pytest-asyncio
   pytest tests/ -v
   ```

3. Build the vector database (first time only):
   ```bash
   cd module_a_vectordb
   python build_db.py
   cd ..
   ```

4. On Windows with Python 3.14, uninstall `aiodns` only if it's installed and aiohttp has DNS issues.
   ```bash
   pip uninstall aiodns -y
   ```

5. Double-click `run_all.bat`, or start the services by hand: open one terminal per service, `cd` from the project root into its folder, and run the command.

   | Folder | Command | Port |
   |---|---|---|
   | `agent1_scout` | `python main.py` | 8080 |
   | `agent2_questions` | `python workflow.py` | 8081 |
   | `agent_b_cost` | `python main.py` | 8083 |
   | `module_a_vectordb` | `uvicorn main:app --port 8000` | 8000 |
   | `module_d_langgraph` | `python master_graph.py` | 8082 |
   | `frontend_ui` | `streamlit run app.py` | 8501 |

6. Open http://localhost:8501

To stop all services, press any key in the `run_all.bat` window, or double-click `stop_all.bat`.

#### Option 2: Docker Compose

1. Create a `.env` file in the project root (same as above).

2. Build and start all services:
   ```bash
   docker-compose up --build
   ```

3. Open http://localhost:8501

#### Run Agent 1 Standalone

Agent 1 can be independently deployed and demonstrated:

```bash
cd agent1_scout
# Create .env with GOOGLE_API_KEY and SERPAPI_API_KEY
docker-compose up --build
```

Test it directly:
```bash
curl -X POST http://localhost:8080/api/v1/scout \
  -H "Content-Type: application/json" \
  -d '{"keywords": "AI Intern", "location": "Boston", "num_results": 2}'
```

### API Endpoints

#### Agent 1 — Job Scout
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/scout` | Search and structure job listings |
| GET | `/health` | Health check |

#### Agent 2 — Interview Prep
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/prep_json` | Generate interview questions (JSON body) |
| POST | `/api/v1/prep` | Generate interview questions (multipart form) |
| POST | `/api/v1/feedback` | Send `question` and `answer` as JSON to get `score` and `feedback` |
| GET | `/health` | Health check |

#### Agent B — Cost of Living
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/evaluate` | Evaluate cost of living for a job + city |
| GET | `/api/v1/cities` | List supported cities |
| GET | `/health` | Health check |

#### Module A — Vector DB
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/search` | Semantic search for resume tips |
| GET | `/health` | Health check |

#### Module D — Orchestrator
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/run_pipeline` | Returns jobs, resume tips, interview questions, `cost_of_living`, and nonfatal `errors` |
| GET | `/health` | Health check |

### Tech Stack

- **LLM**: Google Gemini (`gemini-2.5-flash` by default). Set `GEMINI_MODEL` to use a different model.
- **Search**: SerpAPI
- **Orchestration**: LangGraph StateGraph
- **Vector DB**: ChromaDB + SentenceTransformers (all-MiniLM-L6-v2)
- **Backend**: FastAPI + Uvicorn
- **Frontend**: Streamlit
- **Containerization**: Docker Compose

### Project Structure

```
├── agent1_scout/           # Agent 1: Job search
│   ├── main.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── docker-compose.yml  # Standalone deployment
├── agent2_questions/       # Agent 2: Interview prep
│   ├── workflow.py
│   ├── requirements.txt
│   └── Dockerfile
├── agent_b_cost/           # Agent B: Cost of living calculator
│   ├── main.py
│   ├── agent.py
│   ├── tools.py
│   ├── requirements.txt
│   └── Dockerfile
├── module_a_vectordb/      # Module A: Resume tips vector DB
│   ├── main.py
│   ├── build_db.py
│   ├── resume_tips.txt
│   └── Dockerfile
├── module_d_langgraph/     # Module D: LangGraph orchestrator
│   ├── master_graph.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend_ui/            # Streamlit web UI
│   ├── app.py
│   ├── api_client.py
│   ├── style.css
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml      # Full-stack orchestration
├── run_all.bat             # Windows one-click launcher (press any key to stop all)
├── stop_all.bat            # Standalone service shutdown script
└── .env                    # API keys (not tracked by git)
```

### Team

AAI 5025 Group Project

---

## 中文

基于 **Agent-to-Agent (A2A)** 架构的 AI 求职搜索与面试准备平台。系统通过 LangGraph 编排器串联多个专业化 Agent，实现从岗位发现到个性化面试辅导的端到端流程。

### 系统架构

```
前端 (Streamlit)
    ├──► Agent 2（答题反馈）
    ▼
Module D (LangGraph 编排器)
    │
    ├──► Agent 1 (岗位搜索)       — SerpAPI + Gemini LLM
    ├──► Module A (向量数据库)     — 基于 ChromaDB 的简历建议
    ├──► Agent 2 (面试准备)       — Gemini LLM 生成面试题
    └──► Agent B (生活成本)       — 城市生活成本分析 + Gemini AI 洞察
```

Module D 编排完整流水线：**Agent 1** 先执行搜索，随后 **Module A**、**Agent 2** 和 **Agent B** 三者并行执行，最大限度降低总延迟。

| 服务 | 端口 | 说明 |
|------|------|------|
| Agent 1 | 8080 | 通过 SerpAPI 搜索岗位，使用 Gemini 结构化解析结果 |
| Agent 2 | 8081 | 根据岗位 + 简历生成定制面试题 |
| Agent B | 8083 | 评估各城市生活成本及薪资负担能力 |
| Module A | 8000 | 简历建议向量数据库（ChromaDB + SentenceTransformers）|
| Module D | 8082 | LangGraph StateGraph 编排器，串联所有 Agent |
| 前端 | 8501 | Streamlit Web 界面，含岗位卡片、薪资显示、面试聊天 |

### 功能特性

- **岗位搜索** — 实时网络搜索 + 结构化提取（职位、公司、薪资、技能、申请链接）
- **面试准备** — 每个岗位生成 3 道定制面试题（技术 / 行为 / 岗位相关），附推荐理由；生成失败的岗位会跳过
- **简历建议** — 基于向量相似度匹配的简历优化建议
- **简历上传** — 支持 PDF/TXT 解析，用于个性化面试题生成
- **缓存机制** — Agent 1 内置 10 分钟 TTL 缓存，节省 API 配额
- **生活成本** — Agent B 评估各城市薪资负担能力（舒适 / 适中 / 紧张）
- **AI 面试教练** — 提交回答，由模型点评并打 1–10 分
- **演示模式** — 前端连不上 Module D 时显示演示数据；答题评分仍需 Agent 2
- **编排器** — Module D 处理 CORS、记录请求 ID，并对流水线请求限流。要启用流水线鉴权，请为 Module D 和前端设置相同的非空环境变量 `API_KEY`。
- **Linode 部署** — 用 Caddy 部署 HTTPS，详见 [部署指南](docs/DEPLOY_LINODE.md)。

### 快速开始

#### 前置要求

- Python 3.11+
- API 密钥：`GOOGLE_API_KEY`（Gemini）和 `SERPAPI_API_KEY`

#### 方式一：本地运行（Windows）

1. 在项目根目录创建 `.env` 文件：
   ```
   GOOGLE_API_KEY=你的_google_api_key
   SERPAPI_API_KEY=你的_serpapi_key
   ```

2. 安装依赖：
   ```bash
   pip install -r frontend_ui/requirements.txt
   pip install -r agent1_scout/requirements.txt
   pip install -r agent2_questions/requirements.txt
   pip install -r module_d_langgraph/requirements.txt
   pip install -r agent_b_cost/requirements.txt
   pip install -r module_a_vectordb/requirements.txt
   ```

   在仓库根目录运行[测试](tests/README.md)：
   ```bash
   pip install pytest pytest-asyncio
   pytest tests/ -v
   ```

3. 首次运行需构建向量数据库：
   ```bash
   cd module_a_vectordb
   python build_db.py
   cd ..
   ```

4. 仅当 Windows + Python 3.14 下已安装 `aiodns` 且 aiohttp 出现 DNS 问题时，才卸载它。
   ```bash
   pip uninstall aiodns -y
   ```

5. 双击 `run_all.bat`，或者手动启动：每个服务开一个终端，从项目根目录 `cd` 进对应的文件夹，再运行命令。

   | 文件夹 | 命令 | 端口 |
   |---|---|---|
   | `agent1_scout` | `python main.py` | 8080 |
   | `agent2_questions` | `python workflow.py` | 8081 |
   | `agent_b_cost` | `python main.py` | 8083 |
   | `module_a_vectordb` | `uvicorn main:app --port 8000` | 8000 |
   | `module_d_langgraph` | `python master_graph.py` | 8082 |
   | `frontend_ui` | `streamlit run app.py` | 8501 |

6. 打开 http://localhost:8501

关闭所有服务：在 `run_all.bat` 窗口按任意键，或双击 `stop_all.bat`。

#### 方式二：Docker Compose

1. 在项目根目录创建 `.env` 文件（同上）。

2. 构建并启动所有服务：
   ```bash
   docker-compose up --build
   ```

3. 打开 http://localhost:8501

#### 单独运行 Agent 1

Agent 1 支持独立部署和演示：

```bash
cd agent1_scout
# 创建 .env 文件，写入 GOOGLE_API_KEY 和 SERPAPI_API_KEY
docker-compose up --build
```

直接测试：
```bash
curl -X POST http://localhost:8080/api/v1/scout \
  -H "Content-Type: application/json" \
  -d '{"keywords": "AI Intern", "location": "Boston", "num_results": 2}'
```

### API 接口

#### Agent 1 — 岗位搜索
| 方法 | 接口 | 说明 |
|------|------|------|
| POST | `/api/v1/scout` | 搜索并结构化岗位列表 |
| GET | `/health` | 健康检查 |

#### Agent 2 — 面试准备
| 方法 | 接口 | 说明 |
|------|------|------|
| POST | `/api/v1/prep_json` | 生成面试题（JSON 格式）|
| POST | `/api/v1/prep` | 生成面试题（表单上传）|
| POST | `/api/v1/feedback` | JSON 必填 `question` 和 `answer`，返回 `score` 和 `feedback` |
| GET | `/health` | 健康检查 |

#### Agent B — 生活成本
| 方法 | 接口 | 说明 |
|------|------|------|
| POST | `/api/v1/evaluate` | 评估岗位 + 城市的生活成本 |
| GET | `/api/v1/cities` | 返回支持的城市列表 |
| GET | `/health` | 健康检查 |

#### Module A — 向量数据库
| 方法 | 接口 | 说明 |
|------|------|------|
| POST | `/api/v1/search` | 语义搜索简历建议 |
| GET | `/health` | 健康检查 |

#### Module D — 编排器
| 方法 | 接口 | 说明 |
|------|------|------|
| POST | `/api/v1/run_pipeline` | 返回岗位、简历建议、面试题、生活成本 `cost_of_living` 和非致命错误 `errors` |
| GET | `/health` | 健康检查 |

### 技术栈

- **大语言模型**：Google Gemini（默认 `gemini-2.5-flash`，可用环境变量 `GEMINI_MODEL` 更改）
- **搜索引擎**：SerpAPI
- **编排框架**：LangGraph StateGraph
- **向量数据库**：ChromaDB + SentenceTransformers（all-MiniLM-L6-v2）
- **后端框架**：FastAPI + Uvicorn
- **前端框架**：Streamlit
- **容器化**：Docker Compose

### 项目结构

```
├── agent1_scout/           # Agent 1：岗位搜索
│   ├── main.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── docker-compose.yml  # 独立部署配置
├── agent2_questions/       # Agent 2：面试准备
│   ├── workflow.py
│   ├── requirements.txt
│   └── Dockerfile
├── agent_b_cost/           # Agent B：生活成本计算器
│   ├── main.py
│   ├── agent.py
│   ├── tools.py
│   ├── requirements.txt
│   └── Dockerfile
├── module_a_vectordb/      # Module A：简历建议向量数据库
│   ├── main.py
│   ├── build_db.py
│   ├── resume_tips.txt
│   └── Dockerfile
├── module_d_langgraph/     # Module D：LangGraph 编排器
│   ├── master_graph.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend_ui/            # Streamlit Web 界面
│   ├── app.py
│   ├── api_client.py
│   ├── style.css
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml      # 全栈编排配置
├── run_all.bat             # Windows 一键启动（按任意键关闭所有服务）
├── stop_all.bat            # 独立服务关闭脚本
└── .env                    # API 密钥（不纳入 Git 追踪）
```

### 团队

AAI 5025 课程小组项目
