# RAG Admin · 企业知识库管理系统

基于 **FastAPI + ChromaDB + Vue 3** 的 RAG（检索增强生成）知识库后台管理系统：从文档上传、解析、分块、向量化，到检索测试、RAG 问答和统计，全链路可视化操作。

<p>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776ab" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-0.104%2B-009688" alt="FastAPI">
  <img src="https://img.shields.io/badge/Vue-3.4-42b883" alt="Vue">
  <img src="https://img.shields.io/badge/ChromaDB-0.4%2B-ff6b35" alt="ChromaDB">
  <img src="https://img.shields.io/badge/Docker-Compose-2496ed" alt="Docker">
</p>

![系统总览](docs/screenshots/overview.png)

> 截图使用示例数据，展示系统的实际界面与交互。

---

## 界面预览

| 知识库管理 | 知识库详情 / 文档列表 |
| --- | --- |
| ![知识库管理](docs/screenshots/knowledge-bases.png) | ![知识库详情](docs/screenshots/kb-detail.png) |

| 文档预览（原文 / 分块） | 问答测试（含引用来源） |
| --- | --- |
| ![文档预览](docs/screenshots/preview.png) | ![问答测试](docs/screenshots/qa.png) |

---

## 功能特性

- **知识库管理** — 创建 / 编辑 / 删除知识库；每个知识库独立配置 Embedding 模型、Chunk 大小、重叠与 Top-K。
- **文档管理** — 支持 PDF / TXT / Markdown / DOCX 上传，自动解析、分块、向量化；支持单条处理与批量处理。
- **文档预览** — 查看原文内容与分块详情，核对切分效果。
- **检索测试** — 输入问题测试向量召回效果，查看命中的分块与相似度分数。
- **问答测试** — 执行完整 RAG 链路（检索 → 拼接上下文 → LLM 生成），界面展示答案及引用的参考资料。
- **统计分析** — 系统总览面板：知识库数、文档总数、已索引数、向量块总数；单库统计。
- **Reranker 精排** — 向量召回 top_k×4 候选后，用 CrossEncoder（默认 `BAAI/bge-reranker-base`）对「问题-分块」打分重排，再取 top_k；模型不可用时自动回退向量顺序。
- **向量库/模型可替换** — Embedding 支持本地 `sentence-transformers` 或 OpenAI 兼容接口；LLM 支持 OpenAI / DeepSeek 等 OpenAI 兼容服务；向量库为 ChromaDB 本地持久化。
- **一键部署** — Docker Compose 同时构建前端静态资源与后端服务；也可本地前后端分离开发。

---

## 系统架构

```mermaid
flowchart LR
    subgraph FE["前端 Vue 3 + Element Plus"]
        UI["总览 / 知识库管理 / 文档 / 问答测试"]
    end

    subgraph BE["后端 FastAPI"]
        API["REST API"]
        DOC["文档解析 & 分块\nPDF / TXT / MD / DOCX"]
        EMB["Embedding 服务"]
        RAG["RAG Chain"]
        ST["统计聚合"]
    end

    subgraph STORE["本地存储"]
        SQLite[("SQLite\n知识库 / 文档元数据")]
        Chroma[("ChromaDB\n向量持久化")]
        FS[("uploads/\n原始文件")]
    end

    RR["Reranker\nCrossEncoder · bge-reranker-base"]
    LLM["OpenAI 兼容 LLM\nDeepSeek / OpenAI"]
    EMBM["本地模型\nsentence-transformers"]
    EMP["Embedding API"]

    UI -->|HTTP /api| API
    API --> DOC --> FS
    DOC --> EMB --> Chroma
    EMB -.-> EMBM
    EMB -.-> EMP
    API --> ST --> SQLite
    API --> SQLite
    RAG --> Chroma
    RAG -.-> RR
    RAG --> LLM
    API --> RAG
```

### RAG 处理流程

1. **上传文档** → 原文件保存到 `uploads/`，元数据写入 SQLite，状态为「待处理」。
2. **异步/手动处理** → 解析文本 → 按 Chunk 大小与重叠切分 → Embedding → 写入 ChromaDB，状态变为「已索引」。
3. **检索 + 精排** → 用户问题向量化，在 ChromaDB 中按相似度召回 Top-K×4 候选；再用 CrossEncoder Reranker（默认 `BAAI/bge-reranker-base`）对「问题-分块」逐对打分，精排后取 Top-K。Reranker 不可用时自动回退到向量顺序。
4. **问答** → 将召回的分块作为上下文与问题一起提交给 LLM，返回答案并展示引用来源。
5. **统计** → SQLite 元数据 + ChromaDB 向量计数，汇总到总览与单库面板。

---

## 技术栈

| 层级 | 技术 |
| --- | --- |
| 后端框架 | Python · FastAPI · SQLAlchemy |
| 向量数据库 | ChromaDB（本地持久化） |
| Embedding | sentence-transformers（本地，默认 `BAAI/bge-small-zh-v1.5`，384 维）或 OpenAI 兼容 API |
| Reranker | sentence-transformers CrossEncoder（本地，默认 `BAAI/bge-reranker-base`），可选开关 |
| LLM | OpenAI 兼容 API（DeepSeek / OpenAI 等） |
| 前端 | Vue 3 · Vue Router · Element Plus · Axios · Vite |
| 元数据存储 | SQLite |
| 文档解析 | PyMuPDF · python-docx · pdfminer.six |
| 部署 | Docker Compose · Nginx 可选 |

---

## 快速开始

### 方式一：Docker Compose（推荐）

```bash
# 1. 准备配置
cp .env.example .env
# 编辑 .env，填入 LLM_API_KEY / LLM_API_BASE / LLM_MODEL
# 也可直接编辑 config.yaml（两者都支持，环境变量优先）

# 2. 启动
docker compose up -d

# 3. 访问
# http://localhost:8000
```

数据持久化：`./uploads`（原始文件）、`./data`（SQLite + ChromaDB）、`./config.yaml`。

### 方式二：本地开发

> 需要 Python 3.10+、Node.js 18+。

```bash
# 后端（在项目根目录执行）
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
pip install sentence-transformers  # 使用本地 Embedding 时需要

# 可选：首次运行会从 HuggingFace 下载 Embedding 模型
uvicorn backend.main:app --reload --port 8000
```

```bash
# 前端（新终端）
cd frontend
npm install
npm run dev
# 访问 http://localhost:3000（Vite 自动代理 /api 到 8000）
```

生产构建：

```bash
cd frontend
npm run build          # 生成 frontend/dist
# 回到项目根目录启动后端，FastAPI 会自动挂载 frontend/dist
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

---

## 配置说明

配置来源优先级：**环境变量（`.env`） > `config.yaml` > 代码默认值**。

`config.yaml` 示例：

```yaml
# ---- Embedding ----
embedding_provider: "local"        # local | openai
embedding_model: "BAAI/bge-small-zh-v1.5"

# 使用 OpenAI 兼容 Embedding 时：
# embedding_provider: "openai"
# openai_api_key: "sk-xxx"
# openai_api_base: "https://api.openai.com/v1"
# openai_embedding_model: "text-embedding-3-small"

# ---- LLM（问答）----
llm_provider: "openai"
llm_model: "deepseek-chat"
# llm_api_key: "sk-xxx"
# llm_api_base: "https://api.deepseek.com"

# ---- 分块默认值 ----
default_chunk_size: 512
default_chunk_overlap: 64
default_top_k: 5

# ---- 服务 ----
host: "0.0.0.0"
port: 8000
```

`.env` 常用变量：

| 变量 | 说明 | 示例 |
| --- | --- | --- |
| `EMBEDDING_PROVIDER` | Embedding 来源：`local` / `openai` | `local` |
| `EMBEDDING_MODEL` | 本地 Embedding 模型 | `BAAI/bge-small-zh-v1.5` |
| `OPENAI_API_KEY` / `OPENAI_API_BASE` | OpenAI 兼容 Embedding 凭证 | `sk-...` / `https://api.openai.com/v1` |
| `OPENAI_EMBEDDING_MODEL` | OpenAI Embedding 模型 | `text-embedding-3-small` |
| `RERANK_ENABLED` | 是否开启 Reranker 精排 | `true` |
| `RERANK_MODEL` | 本地 CrossEncoder 模型 | `BAAI/bge-reranker-base` |
| `RERANK_CANDIDATES` | 召回倍数（召回 top_k×N 再精排） | `4` |
| `LLM_API_KEY` / `LLM_API_BASE` / `LLM_MODEL` | 问答 LLM 配置 | `sk-...` / `https://api.deepseek.com` / `deepseek-chat` |
| `HOST` / `PORT` | 后端监听地址 | `0.0.0.0` / `8000` |

**请不要把真实 API Key 提交到仓库**，`.env` 已被 `.gitignore` 忽略。

### 推荐 Embedding 模型

| 模型 | 维度 | 说明 |
| --- | --- | --- |
| `BAAI/bge-small-zh-v1.5` | 384 | 轻量中文，速度快，默认推荐 |
| `shibing624/text2vec-base-chinese` | 768 | 中文效果均衡 |
| `shibing624/text2vec-large-chinese` | 1024 | 效果更好，占用更高 |

---

## API 文档

启动后访问：

- Swagger UI：<http://localhost:8000/docs>
- ReDoc：<http://localhost:8000/redoc>

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查 |
| GET | `/api/knowledge-bases` | 知识库列表 |
| POST | `/api/knowledge-bases` | 创建知识库 |
| GET | `/api/knowledge-bases/{id}` | 知识库详情 |
| PUT | `/api/knowledge-bases/{id}` | 更新知识库 |
| DELETE | `/api/knowledge-bases/{id}` | 删除知识库 |
| GET | `/api/documents?kb_id={id}` | 知识库下的文档列表 |
| POST | `/api/documents/upload` | 上传文档（multipart） |
| POST | `/api/documents/{id}/process` | 处理单个文档（解析 + 分块 + 向量化） |
| POST | `/api/documents/batch-process` | 批量处理知识库下待处理文档 |
| GET | `/api/documents/{id}` | 文档详情 |
| GET | `/api/documents/{id}/chunks` | 文档分块列表 |
| GET | `/api/documents/{id}/content` | 文档原文 |
| DELETE | `/api/documents/{id}` | 删除文档 |
| POST | `/api/search/retrieve` | 向量检索测试（返回 chunk + score） |
| POST | `/api/search/qa` | RAG 问答 |
| POST | `/api/search/qa/stream` | 流式 RAG 问答（SSE） |
| GET | `/api/stats/overview` | 全局统计 |
| GET | `/api/stats/kb/{id}` | 单个知识库统计 |

---

## 项目结构

```text
rag-admin/
├── backend/
│   ├── main.py              # FastAPI 入口、路由注册、静态前端挂载
│   ├── config.py            # 配置加载（yaml + .env）
│   ├── database.py          # SQLite / SQLAlchemy 数据访问
│   ├── models.py            # Pydantic 模型
│   ├── vectordb.py          # ChromaDB 封装
│   ├── document.py          # 文档解析、分块
│   ├── rag_chain.py         # 检索 + LLM 问答链
│   ├── routes/
│   │   ├── knowledge_base.py
│   │   ├── documents.py
│   │   ├── search.py
│   │   └── stats.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.vue          # 侧栏 + 主区域布局
│   │   ├── router/          # 路由：总览 / 知识库 / 详情 / 问答
│   │   ├── api/             # Axios API 封装
│   │   └── views/           # 页面组件
│   ├── vite.config.js       # 开发代理 /api → 8000
│   └── package.json
├── docs/screenshots/        # README 界面截图
├── config.yaml              # 默认配置
├── .env.example             # 环境变量示例
├── docker-compose.yml
├── Dockerfile
├── uploads/                 # 上传文件（gitignore）
├── data/                    # SQLite + ChromaDB（gitignore）
└── README.md
```

---

## 后续计划

- [x] 向量召回 + CrossEncoder Reranker 精排（`backend/reranker.py`，不可用时自动回退）
- [ ] 知识库检索支持 BM25 + 向量混合召回
- [ ] 文档增量更新（按文件 hash 跳过未变更内容）
- [ ] 多轮对话会话与历史记录持久化
- [ ] 用户认证与知识库级权限控制（RBAC）
- [ ] 文档解析异步任务队列（Celery / ARQ）与进度推送
- [ ] 问答评测集与召回率 / 准确率统计

---

## License

MIT
