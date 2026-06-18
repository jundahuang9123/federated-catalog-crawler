.PHONY: install test up graphdb-repo crawl demo api reset

install:
	python3 -m venv .venv
	.venv/bin/pip install -e ".[dev]"

test:
	.venv/bin/pytest

up:
	docker compose up -d graphdb
	@echo "GraphDB is expected at http://localhost:7200"
	@echo "Run 'make graphdb-repo' once GraphDB is healthy."

graphdb-repo:
	.venv/bin/python scripts/create_graphdb_repo.py

crawl:
	.venv/bin/fedcat crawl

demo:
	.venv/bin/fedcat demo

api:
	@echo "Discovery UI is expected at http://127.0.0.1:8000/"
	.venv/bin/uvicorn fedcat.discovery.api:app --reload

reset:
	.venv/bin/fedcat reset
