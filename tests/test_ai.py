"""The AI assistant (ai.py, System > AI assistant, Explain this failure). Ollama is never reached:
httpx is replaced per test."""
import json

import httpx
import pytest

from previewer import ai, appsettings
from previewer.config import get_settings
from previewer.models import Build

from test_web_app import client, login, make_branch, make_project, make_user, user_client  # noqa: F401


def _on(s, **kw):
    appsettings.put(s, "ai_enabled", "1")
    for k, v in kw.items():
        appsettings.put(s, k, v)
    s.commit()


def _failed_build(s, tmp_path=None):
    p = make_project(s)
    b = make_branch(s, p)
    build = Build(branch_id=b.id, commit_sha="c" * 40, odoo_version="19.0", status="failed",
                  error_summary="ParseError in meal_cej_demo/data/cej_demo.xml:6",
                  install_plan={"install": ["meal", "meal_cej_demo"]},
                  diagnosis=[{"kind": "data_file", "title": "Error loading a data file", "module": "meal_cej_demo",
                              "file": "data/cej_demo.xml", "line": 6, "message": "cannot be reported as At Risk",
                              "hint": "Fix the record"}])
    s.add(build)
    s.commit()
    log = get_settings().logs_dir
    log.mkdir(parents=True, exist_ok=True)
    (log / f"{build.id}.log").write_text("INFO loading\n" * 50 + "odoo.tools.convert.ParseError: while parsing cej_demo.xml:6\n")
    return build


class Resp:
    def __init__(self, status=200, data=None):
        self.status_code, self._data = status, data or {}

    def json(self):
        return self._data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("bad", request=httpx.Request("GET", "http://x"),
                                        response=httpx.Response(self.status_code))


# --- settings and memory --------------------------------------------------------------------

def test_off_by_default_and_takes_no_memory_from_previews(s, monkeypatch):
    from previewer.worker import automation
    c = ai.config(s)
    assert (c.enabled, c.url, c.model) == (False, "http://ollama:11434", "qwen2.5-coder:1.5b")
    monkeypatch.setattr(automation, "host_memory", lambda: 12 * 1024**3)
    monkeypatch.setattr(automation, "_cached", lambda key, fn: None)
    appsettings.put(s, "max_running_previews", "20")
    s.commit()
    off = automation.running_limit()
    _on(s)
    assert automation.running_limit() == off  # it borrows the build slot instead


def test_answers_wait_for_running_builds_and_builds_wait_for_answers(s, user_client, monkeypatch):
    build = _failed_build(s)
    _on(s)
    other = Build(branch_id=build.branch_id, commit_sha="d" * 40, odoo_version="19.0", status="building")
    s.add(other)
    s.commit()
    monkeypatch.setattr(ai, "ask", lambda c, prompt: pytest.fail("must not ask while a build runs"))
    r = user_client.post(f"/builds/{build.id}/explain")
    assert "A build is running and needs the memory the assistant uses" in r.text

    from previewer.worker.main import Worker
    monkeypatch.setattr(ai, "model_loaded", lambda c: True)
    assert Worker()._ai_answering() is True
    monkeypatch.setattr(ai, "model_loaded", lambda c: False)
    assert Worker()._ai_answering() is False
    appsettings.put(s, "ai_enabled", "0")
    s.commit()
    monkeypatch.setattr(ai, "model_loaded", lambda c: True)
    assert Worker()._ai_answering() is False  # off: never holds builds


def test_ai_tab_saves_and_validates(s, user_client, monkeypatch):
    monkeypatch.setattr(ai, "status", lambda c: {"reachable": False, "version": "", "downloaded": False,
                                                 "size_gb": None, "loaded_gb": None, "error": "Cannot reach Ollama"})
    c = user_client
    page = c.get("/admin/system", params={"tab": "ai"}).text
    assert 'data-status="ai">Off' in page and "Not reachable" in page and "Download model" not in page
    r = c.post("/admin/system/ai", data={"ai_enabled": "on", "ai_url": "ollama:11434", "ai_model": "Bad Model!"})
    assert r.status_code == 400 and "Like http://ollama:11434" in r.text and "An Ollama model name" in r.text
    assert appsettings.get(s, "ai_enabled") == "0"
    r = c.post("/admin/system/ai", data={"ai_enabled": "on", "ai_url": "http://ollama:11434/",
                                         "ai_model": "qwen2.5-coder:3b"})
    assert r.status_code == 303
    s.expire_all()
    assert ai.config(s) == ai.Config(True, "http://ollama:11434", "qwen2.5-coder:3b")
    assert 'data-status="ai">On' in c.get("/admin/system", params={"tab": "ai"}).text


# --- Ollama ---------------------------------------------------------------------------------

def test_status_reads_version_models_and_memory(monkeypatch):
    answers = {"/api/version": {"version": "0.40.15"},
               "/api/tags": {"models": [{"name": "qwen2.5-coder:1.5b", "size": 986_000_000}]},
               "/api/ps": {"models": [{"name": "qwen2.5-coder:1.5b", "size": 1_400_000_000}]}}
    monkeypatch.setattr(ai.httpx, "get", lambda url, timeout: Resp(data=answers[url.split("11434")[1]]))
    st = ai.status(ai.Config(True, "http://ollama:11434", "qwen2.5-coder:1.5b"))
    assert st == {"reachable": True, "version": "0.40.15", "downloaded": True, "size_gb": 0.99,
                  "loaded_gb": 1.4, "error": ""}

    def down(url, timeout):
        raise httpx.ConnectError("refused")
    monkeypatch.setattr(ai.httpx, "get", down)
    st = ai.status(ai.Config(True, "http://ollama:11434", "m"))
    assert not st["reachable"] and "Cannot reach Ollama at http://ollama:11434" in st["error"]


def test_model_download_records_progress_and_failure(monkeypatch):
    class Stream:
        def __init__(self, lines):
            self.lines = lines

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def raise_for_status(self):
            pass

        def iter_lines(self):
            yield from self.lines

    c = ai.Config(True, "http://ollama:11434", "qwen2.5-coder:1.5b")
    monkeypatch.setattr(ai.httpx, "stream", lambda *a, **k: Stream(
        [json.dumps({"status": "pulling", "total": 100, "completed": 40}), json.dumps({"status": "success"})]))
    ai._pull_lock.acquire()
    ai._pull(c)
    assert ai.pull_progress()["state"] == "done" and ai.pull_progress()["total"] == 100

    monkeypatch.setattr(ai.httpx, "stream", lambda *a, **k: Stream([json.dumps({"error": "pull model manifest: file does not exist"})]))
    ai._pull_lock.acquire()
    ai._pull(c)
    assert ai.pull_progress()["state"] == "failed" and "file does not exist" in ai.pull_progress()["error"]
    assert not ai._pull_lock.locked()


def test_ask_errors_are_plain_and_one_question_at_a_time(monkeypatch):
    c = ai.Config(True, "http://ollama:11434", "qwen2.5-coder:1.5b")
    monkeypatch.setattr(ai.httpx, "post", lambda *a, **k: Resp(404))
    with pytest.raises(ai.AIError, match="not downloaded yet"):
        ai.ask(c, "q")

    def slow(*a, **k):
        raise httpx.ReadTimeout("slow")
    monkeypatch.setattr(ai.httpx, "post", slow)
    with pytest.raises(ai.AIError, match="No answer within"):
        ai.ask(c, "q")

    ai._ask_lock.acquire()
    try:
        with pytest.raises(ai.AIBusy):
            ai.ask(c, "q")
    finally:
        ai._ask_lock.release()

    sent = {}
    monkeypatch.setattr(ai.httpx, "post", lambda url, json, timeout: sent.update(json) or Resp(data={"response": " Fine. "}))
    assert ai.ask(c, "q") == "Fine." and sent["model"] == "qwen2.5-coder:1.5b" and sent["stream"] is False
    assert sent["keep_alive"] == 0  # the model is freed right after answering


def test_prompt_carries_diagnosis_summary_plan_and_log_tail():
    prompt = ai.build_prompt(project="MEAL", branch="main", version="19.0", edition="enterprise", commit="067b692abc",
                             findings=[{"title": "Error loading a data file", "module": "meal_cej_demo",
                                        "file": "data/cej_demo.xml", "line": 6, "message": "At Risk", "hint": "Fill it"}],
                             error_summary="ParseError", plan="meal, meal_cej_demo", log_tail="x" * 20000 + "END")
    assert "Project MEAL, branch main, Odoo 19.0 enterprise, commit 067b692." in prompt
    assert "- Error loading a data file in data/cej_demo.xml:6 (module meal_cej_demo): At Risk Hint: Fill it" in prompt
    assert "Install plan: meal, meal_cej_demo" in prompt and prompt.count("x") < 7100 and "END" in prompt


# --- Explain this failure ---------------------------------------------------------------------

def test_explain_answers_caches_and_escapes_html(s, user_client, monkeypatch):
    build = _failed_build(s)
    assert "Explain this failure" not in user_client.get(f"/builds/{build.id}").text  # assistant off
    r = user_client.post(f"/builds/{build.id}/explain")
    assert "The AI assistant is off" in r.text

    _on(s)
    asked = {}
    answer = ("## What went wrong\nThe demo loader marks a report **At Risk** <script>alert(1)</script>\n\n"
              "## How to fix it\n```xml\n<field name=\"delay_reason\">x</field>\n```")
    monkeypatch.setattr(ai, "ask", lambda c, prompt: asked.update(prompt=prompt) or answer)
    page = user_client.get(f"/builds/{build.id}").text
    assert "Explain this failure" in page and 'data-ai="answer"' in page
    r = user_client.post(f"/builds/{build.id}/explain")
    assert "<strong>At Risk</strong>" in r.text and "<script>" not in r.text and "&lt;script&gt;" in r.text
    assert "&lt;field name=&quot;delay_reason&quot;&gt;" in r.text or "&lt;field name=\"delay_reason\"&gt;" in r.text
    assert "cej_demo.xml:6" in asked["prompt"] and "ParseError: while parsing" in asked["prompt"]
    # kept with the build: the page shows it, with Ask again
    page = user_client.get(f"/builds/{build.id}").text
    assert "<strong>At Risk</strong>" in page and "Ask again" in page and "<script>alert" not in page


def test_explain_reports_busy_and_refuses_builds_that_did_not_fail(s, user_client, monkeypatch):
    build = _failed_build(s)
    _on(s)

    def busy(c, prompt):
        raise ai.AIBusy("The assistant is answering another question; try again in a minute.")
    monkeypatch.setattr(ai, "ask", busy)
    assert "try again in a minute" in user_client.post(f"/builds/{build.id}/explain").text
    build.status = "running"
    s.commit()
    assert "Only failed builds" in user_client.post(f"/builds/{build.id}/explain").text


def test_prompt_points_at_the_projects_own_code_and_forbids_scripts():
    log = '''Traceback (most recent call last):
  File "/usr/lib/python3/dist-packages/odoo/tools/convert.py", line 541, in _tag_root
  File "/mnt/src/meal_cej_demo/models/loader.py", line 212, in _load_demo
  File "/mnt/extra/0/meal_project/models/progress_report.py", line 388, in _check_at_risk_documented
odoo.exceptions.ValidationError: cannot be reported as At Risk'''
    assert ai.own_frames(log) == ["meal_cej_demo/models/loader.py:212 in _load_demo",
                                  "meal_project/models/progress_report.py:388 in _check_at_risk_documented"]
    prompt = ai.build_prompt(project="MEAL", branch="main", version="19.0", edition="enterprise", commit="abc1234",
                             findings=[], error_summary="", plan="", log_tail=log)
    assert "Own code in the traceback (most recent last):\n- meal_cej_demo/models/loader.py:212 in _load_demo" in prompt
    assert ai.own_frames("no traceback here") == []
    for rule in ("Do not write example scripts", "Do not suggest checking XML syntax", "Own code in the traceback"):
        assert rule in ai.SYSTEM_PROMPT
