import sys
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

UI = Path(__file__).resolve().parents[1] / "frontend_ui"
sys.path.insert(0, str(UI))
import api_client


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setattr(api_client, "RETRY_DELAY", 0)
    monkeypatch.setattr(api_client.requests, "request", Mock(side_effect=api_client.requests.ConnectionError))
    monkeypatch.setattr(api_client.requests, "post", Mock(
        return_value=Mock(status_code=200, json=lambda: {"score": 8, "feedback": "Nice example."})
    ))
    at = AppTest.from_file(str(UI / "app.py"), default_timeout=10).run()
    assert not at.exception
    return at


def search(app, result=None):
    if result is not None:
        api_client.requests.request.side_effect = None
        api_client.requests.request.return_value.json.return_value = result
    app.button[0].click().run()
    assert not app.exception


@pytest.mark.parametrize("replacement", [None, b"\xff", b"  \n", b"broken pdf"])
def test_resume_cleared(app, monkeypatch, replacement):
    upload = BytesIO(b"resume")
    upload.type, upload.name = "text/plain", "resume.txt"
    monkeypatch.setattr("streamlit.file_uploader", Mock(return_value=upload))
    app.run()
    assert app.session_state["resume_text"] == "resume"
    if replacement is None:
        monkeypatch.setattr("streamlit.file_uploader", Mock(return_value=None))
    else:
        if replacement == b"broken pdf":
            upload.type, upload.name = "application/pdf", "resume.pdf"
        upload.seek(0)
        upload.truncate()
        upload.write(replacement)
        upload.seek(0)
    search(app)
    assert api_client.requests.request.call_args.kwargs["json"]["resume_text"] == ""
    assert app.session_state["resume_text"] == ""


def test_rerun_reads_whole_resume(app, monkeypatch):
    upload = BytesIO(b"resume")
    upload.type, upload.name = "text/plain", "resume.txt"
    monkeypatch.setattr("streamlit.file_uploader", Mock(return_value=upload))
    app.run()
    upload.seek(0, 2)
    search(app)
    assert api_client.requests.request.call_args.kwargs["json"]["resume_text"] == "resume"


@pytest.mark.parametrize("timeout", [True, False])
def test_new_search_clears_results(app, timeout):
    search(app, api_client._mock_pipeline_response(2))
    assert app.session_state["is_live"]
    if timeout:
        api_client.requests.request.side_effect = api_client.requests.Timeout()
        search(app)
    else:
        search(app, {"jobs": [], "errors": ["Scout failed", "Tips failed"]})
        assert all(any(msg in w.value for w in app.warning) for msg in ("Scout failed", "Tips failed"))
    for key in ("jobs", "resume_tips", "cost_of_living", "interview_prep", "chat_history"):
        assert app.session_state[key] == []
    assert app.session_state["selected_job"] is None
    assert not app.session_state["is_live"]
    assert not app.metric
    assert not any("Connected to live server" in m.value for m in app.sidebar.markdown)


def test_interview_progress_and_reset(app):
    search(app)
    prep = app.session_state["interview_prep"]
    questions = [q["question"] for q in prep[0]["questions"]]
    assert [m["content"] for m in app.session_state["chat_history"]] == questions[:1]
    post = api_client.requests.post
    for i, question in enumerate(questions):
        app.chat_input[0].set_value(f"answer {i}").run()
        assert not app.exception
        assert post.call_args.kwargs["json"] == {
            "question": question, "answer": f"answer {i}",
            "job_title": prep[0]["job_title"], "company": prep[0]["company"],
        }
        assert "Nice example." in str(app.session_state["chat_history"])
    assert post.call_count == 3
    assert app.chat_input[0].disabled
    assert "complete" in app.session_state["chat_history"][-1]["content"].lower()
    app.selectbox[0].select(1).run()
    assert len(app.chat_message) == 1
    app.chat_input[0].set_value("new answer").run()
    payload = post.call_args.kwargs["json"]
    assert payload["question"] == prep[1]["questions"][0]["question"]
    assert payload["company"] == prep[1]["company"]
    assert payload["job_title"] == prep[1]["job_title"]
    search(app)
    assert app.selectbox[0].index == 0
    assert [m["content"] for m in app.session_state["chat_history"]] == questions[:1]


def test_answer_is_not_graded_for_another_job(app):
    search(app)
    app.selectbox[0].select(1)
    app.chat_input[0].set_value("answer for the first job").run()
    assert not app.exception
    api_client.requests.post.assert_not_called()
    assert len(app.chat_message) == 1


def test_unscored_answer_can_be_retried(app):
    search(app)
    question = app.session_state["interview_prep"][0]["questions"][0]["question"]
    post = api_client.requests.post
    post.side_effect = [api_client.requests.ConnectionError(), post.return_value]
    app.chat_input[0].set_value("answer").run()
    assert not app.exception
    message = app.session_state["chat_history"][-1]["content"]
    assert "Agent 2" in message and "Score:" not in message
    app.chat_input[0].set_value("answer").run()
    assert [c.kwargs["json"]["question"] for c in post.call_args_list] == [question, question]
    assert "Score: 8/10" in app.session_state["chat_history"][-2]["content"]


def test_cost_notes_escaped(app):
    data = api_client._mock_pipeline_response(1)
    data["cost_of_living"][0]["notes"] = {
        "city_note": "Unknown <city>", "salary_note": "Average & estimate",
    }
    search(app, data)
    card = next(m.value for m in app.markdown if "Cost of Living:" in m.value)
    assert "Unknown &lt;city&gt;" in card and "Average &amp; estimate" in card
    assert "<city>" not in card


def test_duplicate_jobs_and_missing_prep(app):
    data = api_client._mock_pipeline_response(3)
    data["jobs"][2] = dict(data["jobs"][0], summary="Other team")
    first = data["interview_prep"][0]
    data["interview_prep"] = [first, dict(first, questions=["Other team?"])]
    costs = data["cost_of_living"]
    costs[1] = {"monthly_cost_range": "Middle cost"}
    costs[2] = dict(costs[0], monthly_cost_range="Other cost")
    search(app, data)
    cards = [m.value for m in app.markdown if "Cost of Living:" in m.value]
    assert len(cards) == 3 and "Middle cost" in cards[1]
    assert "Other cost" in cards[2] and "Other cost" not in cards[0]
    app.selectbox[0].select(2).run()
    assert app.session_state["selected_job"]["summary"] == "Other team"
    assert [m["content"] for m in app.session_state["chat_history"]] == ["Other team?"]
    app.selectbox[0].select(1).run()
    assert not app.chat_message
    assert any("this job" in m.value.lower() and "will appear" not in m.value for m in app.info)
