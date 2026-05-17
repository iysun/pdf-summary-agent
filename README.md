# PDF Summary Agent

基于 **uv + FastAPI + OpenAI SDK + SQLite** 的 PDF 关键信息提取与摘要服务。

## 快速开始

```bash
cd pdf-summary-agent
cp .env.example .env   # 填入 OPENAI_API_KEY
uv sync
uv run pdf-agent       # 或: uv run uvicorn app.main:app --reload
```

服务默认：`http://127.0.0.1:8000`，交互文档：`/docs`。

## API

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查 |
| POST | `/api/v1/documents` | 上传 PDF，后台异步分析 |
| POST | `/api/v1/documents/{id}/analyze` | 同步重新分析 |
| GET | `/api/v1/documents/{id}` | 查询单条结果 |
| GET | `/api/v1/documents` | 列表（`skip` / `limit`） |

上传示例：

```bash
curl -F "file=@report.pdf" http://127.0.0.1:8000/api/v1/documents
curl http://127.0.0.1:8000/api/v1/documents/1
```

## 项目结构

- `app/pdf_extractor.py` — pypdf 文本提取
- `app/agent.py` — GPT 结构化摘要与关键信息
- `app/services.py` — 业务与持久化
- `app/main.py` — FastAPI 路由
- `data/` — SQLite 与上传文件（自动创建）
