"""
[ZH] 总接口测试：走真正的路由，流水线用假的 / [EN] Orchestrator route tests, with the pipeline stubbed

Run with: pytest tests/test_run_pipeline_endpoint.py -v
"""
import os
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "module_d_langgraph"))

import master_graph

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


def test_api_key_is_still_checked(client, monkeypatch):
    monkeypatch.setattr(master_graph.settings, "api_key", "expected")
    for headers, status in [({}, 401), ({"X-API-Key": "wrong"}, 401), ({"X-API-Key": "expected"}, 200)]:
        assert client.post(URL, json=SEARCH, headers=headers).status_code == status
