"""
[ZH] 总接口测试：走真正的路由，流水线用假的 / [EN] Orchestrator route tests, with the pipeline stubbed

Run with: pytest tests/test_run_pipeline_endpoint.py -v
"""
import asyncio
import os
import sys

import pytest
import httpx
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "module_d_langgraph"))

import master_graph

COMPOSE = os.path.join(os.path.dirname(__file__), "..", "docker-compose.yml")
URL = "/api/v1/run_pipeline"
SEARCH = {"keywords": "intern", "location": "Boston", "num_results": 2, "resume_text": "Python"}


class _FakePipeline:
    """Returns the search it was given as its only job."""

    async def ainvoke(self, state):
        return {**state, "jobs": [{k: state[k] for k in SEARCH}]}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(master_graph, "pipeline", _FakePipeline())
    monkeypatch.setattr(master_graph.settings, "api_key", "")
    return TestClient(master_graph.app, raise_server_exceptions=False)


def test_search_returns_jobs(client):
    response = client.post(URL, json=SEARCH)
    assert response.status_code == 200
    assert response.json()["jobs"] == [SEARCH]


@pytest.mark.parametrize("scout_fails", [False, True])
def test_graph_keeps_each_error_once(monkeypatch, scout_fails):
    jobs = [{"company": "X", "job_title": "Intern"}]

    async def post(self, url, **kwargs):
        if url.endswith("/scout") and not scout_fails:
            return httpx.Response(200, json={"jobs": jobs}, request=httpx.Request("POST", url))
        raise RuntimeError("offline")

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    result = asyncio.run(master_graph.pipeline.ainvoke({**SEARCH, "errors": ["prior"]}))
    assert result["jobs"] == ([] if scout_fails else jobs)
    expected = "Agent 1 (scout_jobs)" if scout_fails else "Agent 2 (generate_questions)"
    assert sorted(result["errors"]) == sorted([
        "prior", "Module A (retrieve_tips) failed: offline", f"{expected} failed: offline",
    ])
    if scout_fails:
        update = asyncio.run(master_graph.scout_jobs({**SEARCH, "errors": ["prior"]}))
        assert update["errors"] == ["Agent 1 (scout_jobs) failed: offline"]


def test_evaluate_cost_keeps_notes(monkeypatch):
    notes = {"city_note": "Using Boston", "salary_note": "Using market average"}

    async def post(self, url, **kwargs):
        return httpx.Response(200, json={"notes": notes}, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    result = asyncio.run(master_graph.evaluate_cost({"jobs": [{"job_title": "Intern"}]}))
    assert result["cost_of_living"][0].get("notes") == notes


def test_api_key_is_still_checked(client, monkeypatch):
    monkeypatch.setattr(master_graph.settings, "api_key", "expected")
    for headers, status in [({}, 401), ({"X-API-Key": "wrong"}, 401), ({"X-API-Key": "expected"}, 200)]:
        assert client.post(URL, json=SEARCH, headers=headers).status_code == status


def test_compose_passes_the_deploy_settings():
    yaml = pytest.importorskip("yaml")
    with open(COMPOSE, encoding="utf-8") as f:
        services = yaml.safe_load(f)["services"]
    env = {name: dict(item.split("=", 1) for item in services[name]["environment"])
           for name in ("module-d", "frontend")}
    for name in ("API_KEY", "ALLOWED_ORIGINS", "RATE_LIMIT"):
        assert env["module-d"].get(name, "").startswith("${" + name)
    assert env["frontend"].get("API_KEY") == env["module-d"]["API_KEY"]
