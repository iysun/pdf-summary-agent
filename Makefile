.PHONY: help install sync env run dev stop health db-reset test-pdf check clean free-port-8000

SNAP_GW_UNIT := snap.snap-store-proxy.snapdevicegw.service

UV ?= uv
HOST ?= 127.0.0.1
PORT ?= 8000
APP ?= app.main:app

.DEFAULT_GOAL := help

help: ## 显示可用命令
	@grep -E '^[a-zA-Z0-9_.-]+:.*##' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

install: sync ## 安装依赖（uv sync）

sync: ## 同步依赖并安装可编辑包
	$(UV) sync

env: ## 从 .env.example 复制 .env（已存在则跳过）
	@test -f .env || cp .env.example .env
	@echo ".env 已就绪"

run: ## 启动 API 服务
	$(UV) run uvicorn $(APP) --host $(HOST) --port $(PORT)

dev: ## 开发模式（热重载）
	$(UV) run uvicorn $(APP) --host $(HOST) --port $(PORT) --reload

stop: ## 停止占用 PORT 的进程
	@fuser -k $(PORT)/tcp 2>/dev/null && echo "已停止端口 $(PORT)" || echo "端口 $(PORT) 无运行中的服务"

free-port-8000: ## 停止并禁用占用 8000 的 snap-store-proxy 服务（需 sudo）
	sudo systemctl stop $(SNAP_GW_UNIT)
	sudo systemctl disable $(SNAP_GW_UNIT)
	@ss -tln | grep -q ':8000 ' && echo "警告: 8000 仍被占用" || echo "端口 8000 已释放"

health: ## 健康检查
	@curl -sf "http://$(HOST):$(PORT)/health" | $(UV) run python -m json.tool

db-reset: ## 重置 SQLite 数据库（删除 data/pdf_agent.db）
	rm -f data/pdf_agent.db
	@echo "数据库已删除，下次启动将自动重建"

test-pdf: ## 生成测试 PDF（data/test.pdf）
	$(UV) run python scripts/make_test_pdf.py

check: ## 校验应用可导入
	$(UV) run python -c "from app.main import app; print('ok:', app.title)"

clean: ## 清理缓存与构建产物
	rm -rf .pytest_cache .ruff_cache dist build *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
