"""Optional AI assistant: a local Ollama model explains failed builds (System > AI assistant).

Off until `ai_enabled`. Ollama runs as the compose service `ollama` on the control network only
(previews cannot reach it); the model is downloaded once from System and kept under
DATA_DIR/ollama. The assistant borrows the memory set aside for a build instead of a reserve of
its own: it answers only while no build is running (BuildRunning), the model is unloaded right
after each answer (keep_alive 0), and the worker holds new builds while a model is loaded
(model_loaded). One question at a time: a second gets AIBusy. Answers are suggestions."""
import json
import re
import threading
import time
from dataclasses import dataclass
from pathlib import Path

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import appsettings
from .config import get_settings

DEFAULT_URL = "http://ollama:11434"
DEFAULT_MODEL = "qwen2.5-coder:1.5b"
ANSWER_TIMEOUT = 240
LOG_TAIL_CHARS = 7000
MODEL_RE = re.compile(r"^[a-z0-9][a-z0-9._/-]*(:[a-z0-9._-]+)?$")

SYSTEM_PROMPT = """\
You help developers at ISWE Solutions fix a failed build of custom Odoo modules in the Previewer, which \
installs a Git branch's modules into a fresh Odoo database. Answer in short Markdown with three headings: \
"What went wrong", "Where" and "How to fix it".

Rules:
- Use only facts from the build details. Never invent files, fields, methods or modules.
- The fix belongs in the project's own code. When "Own code in the traceback" is given, start from its \
last line: that is where the project's code was running when it failed.
- A ValidationError or UserError while loading data means the data, or the code that creates it, breaks \
one of the module's own rules. Quote the rule from the message and say how to change the data or that code \
so it meets the rule.
- Do not suggest checking XML syntax unless the error is an XML syntax error.
- Do not write example scripts, test code or general checklists. Show a snippet only for the exact change \
to make, at most 15 lines.
- If the cause is unclear, say so and name the log line to look at."""

_OWN_FRAME = re.compile(r'File "(/mnt/(?:src|extra/\d+)/[^"]+)", line (\d+), in (\S+)')


def own_frames(log: str, limit: int = 6) -> list[str]:
    """Traceback lines in the project's own code (exported under /mnt/src or /mnt/extra/<n>),
    most recent last, as 'module/file.py:line in function'."""
    out = []
    for path, line, func in _OWN_FRAME.findall(log):
        rel = re.sub(r"^/mnt/(?:src|extra/\d+)/", "", path)
        item = f"{rel}:{line} in {func}"
        if not out or out[-1] != item:
            out.append(item)
    return out[-limit:]


class AIError(Exception):
    pass


class AIBusy(AIError):
    pass


class BuildRunning(AIError):
    pass


@dataclass
class Config:
    enabled: bool
    url: str
    model: str


def config(s: Session) -> Config:
    return Config(enabled=appsettings.get(s, "ai_enabled") == "1",
                  url=(appsettings.get(s, "ai_url") or DEFAULT_URL).rstrip("/"),
                  model=appsettings.get(s, "ai_model") or DEFAULT_MODEL)


def builds_running(s: Session) -> int:
    from .models import Build
    return s.scalar(select(func.count()).select_from(Build).where(Build.status == "building")) or 0


def check_build_slot(s: Session) -> None:
    """The model uses the memory set aside for a build, so it answers only between builds."""
    if builds_running(s):
        raise BuildRunning("A build is running and needs the memory the assistant uses. "
                           "Ask again when it has finished (the build page shows its progress).")


def model_loaded(c: Config) -> bool:
    """True while Ollama holds a model in memory (the worker then waits before starting a build)."""
    try:
        return bool(_get(c, "/api/ps", timeout=2).get("models"))
    except (httpx.HTTPError, ValueError):
        return False


# --- Ollama -------------------------------------------------------------------------------

def _get(c: Config, path: str, timeout: float = 5) -> dict:
    r = httpx.get(f"{c.url}{path}", timeout=timeout)
    r.raise_for_status()
    return r.json()


def status(c: Config) -> dict:
    """What System > AI assistant shows: Ollama reachable, the model downloaded and/or loaded."""
    out = {"reachable": False, "version": "", "downloaded": False, "size_gb": None, "loaded_gb": None,
           "error": ""}
    try:
        out["version"] = _get(c, "/api/version").get("version", "")
        out["reachable"] = True
        for m in _get(c, "/api/tags").get("models") or []:
            if m.get("name") == c.model or m.get("model") == c.model:
                out["downloaded"], out["size_gb"] = True, round((m.get("size") or 0) / 1e9, 2)
        for m in _get(c, "/api/ps").get("models") or []:
            if m.get("name") == c.model or m.get("model") == c.model:
                out["loaded_gb"] = round((m.get("size") or 0) / 1e9, 2)
    except (httpx.HTTPError, ValueError) as e:
        out["error"] = f"Cannot reach Ollama at {c.url} ({type(e).__name__})"
    return out


def _progress_file() -> Path:
    return get_settings().data_dir / "ai" / "pull.json"


def pull_progress() -> dict:
    try:
        return json.loads(_progress_file().read_text())
    except (OSError, ValueError):
        return {}


def _write_progress(**kw) -> None:
    p = _progress_file()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({**kw, "at": time.time()}))


_pull_lock = threading.Lock()


def start_pull(c: Config) -> bool:
    """Download the model in a background thread (about 1 GB); False if one is already running."""
    if not _pull_lock.acquire(blocking=False):
        return False
    _write_progress(model=c.model, state="downloading", completed=0, total=0, error="")
    threading.Thread(target=_pull, args=(c,), daemon=True, name="ai-pull").start()
    return True


def _pull(c: Config) -> None:
    try:
        with httpx.stream("POST", f"{c.url}/api/pull", json={"model": c.model, "stream": True},
                          timeout=httpx.Timeout(30, read=600)) as r:
            r.raise_for_status()
            done = total = 0
            last = 0.0
            for line in r.iter_lines():
                if not line:
                    continue
                msg = json.loads(line)
                if msg.get("error"):
                    raise AIError(msg["error"])
                total = msg.get("total") or total
                done = msg.get("completed") or done
                if time.monotonic() - last > 1:
                    _write_progress(model=c.model, state="downloading", completed=done, total=total, error="")
                    last = time.monotonic()
        _write_progress(model=c.model, state="done", completed=total, total=total, error="")
    except (httpx.HTTPError, ValueError, AIError) as e:
        _write_progress(model=c.model, state="failed", completed=0, total=0,
                        error=str(e)[:300] or type(e).__name__)
    finally:
        _pull_lock.release()


_ask_lock = threading.Lock()


def ask(c: Config, prompt: str, *, system: str = SYSTEM_PROMPT, max_tokens: int = 700) -> str:
    """The model's answer to one question. AIBusy while another question is being answered."""
    if not _ask_lock.acquire(blocking=False):
        raise AIBusy("The assistant is answering another question; try again in a minute.")
    try:
        r = httpx.post(f"{c.url}/api/generate", timeout=httpx.Timeout(10, read=ANSWER_TIMEOUT), json={
            "model": c.model, "system": system, "prompt": prompt, "stream": False, "keep_alive": 0,
            "options": {"temperature": 0.2, "num_ctx": 8192, "num_predict": max_tokens}})
        if r.status_code == 404:
            raise AIError(f"The model {c.model} is not downloaded yet (System > AI assistant > Download model).")
        r.raise_for_status()
        answer = (r.json().get("response") or "").strip()
        if not answer:
            raise AIError("The model gave an empty answer; try again.")
        return answer
    except httpx.TimeoutException:
        raise AIError(f"No answer within {ANSWER_TIMEOUT} s; the server may be busy. Try again later.") from None
    except httpx.HTTPError as e:
        raise AIError(f"Cannot reach Ollama at {c.url} ({type(e).__name__}).") from None
    finally:
        _ask_lock.release()


# --- Explain this failure -----------------------------------------------------------------

def build_prompt(*, project: str, branch: str, version: str, edition: str, commit: str,
                 findings: list[dict], error_summary: str, plan: str, log_tail: str) -> str:
    parts = [f"Project {project}, branch {branch}, Odoo {version} {edition}, commit {commit[:7]}."]
    if plan:
        parts.append(f"Install plan: {plan}")
    if findings:
        lines = []
        for f in findings[:5]:
            where = ":".join(str(x) for x in (f.get("file"), f.get("line")) if x)
            module = f" (module {f['module']})" if f.get("module") else ""
            hint = f" Hint: {f['hint']}" if f.get("hint") else ""
            message = (f.get("message") or "").strip()[:600]
            lines.append(f"- {f.get('title', '')}{f' in {where}' if where else ''}{module}: {message}{hint}")
        parts.append("The Previewer's own diagnosis:\n" + "\n".join(lines))
    if error_summary:
        parts.append("Error summary:\n" + error_summary.strip()[:1500])
    frames = own_frames(log_tail)
    if frames:
        parts.append("Own code in the traceback (most recent last):\n" + "\n".join(f"- {f}" for f in frames))
    parts.append("End of the build log:\n```\n" + log_tail[-LOG_TAIL_CHARS:] + "\n```")
    parts.append("Explain the failure and how to fix it.")
    return "\n\n".join(parts)


def _cache(build_id: int) -> Path:
    return get_settings().data_dir / "ai" / f"build-{build_id}.json"


def cached_explanation(build_id: int) -> dict | None:
    try:
        return json.loads(_cache(build_id).read_text())
    except (OSError, ValueError):
        return None


def save_explanation(build_id: int, model: str, answer: str) -> dict:
    data = {"model": model, "answer": answer, "at": time.time()}
    p = _cache(build_id)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data))
    return data
