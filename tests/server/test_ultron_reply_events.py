"""Status frames for the HUD orb: thinking effort and tool use in the reply stream."""

from __future__ import annotations

import json

import pytest

pytest.importorskip("fastapi")

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from ultron.server import assistant_tools, ultron_brain  # noqa: E402


def _script(rounds: int):
    """A fake model that calls one tool for `rounds` rounds, then answers."""
    state = {"n": 0}

    def chat_stream(_convo, *_a, **_k):
        state["n"] += 1
        if state["n"] <= rounds:
            call = {
                "id": f"c{state['n']}",
                "function": {"name": "open_app", "arguments": '{"name": "calc"}'},
            }
            return {"content": "", "tool_calls": [call]}
            yield  # pragma: no cover - makes this a generator
        yield "Here you go, "
        yield "sir."
        return {"content": "Here you go, sir."}

    return chat_stream


@pytest.fixture
def brain(monkeypatch):
    monkeypatch.setattr(ultron_brain, "_instant", lambda *a, **k: None)
    monkeypatch.setattr(ultron_brain, "_prefetch", lambda *a, **k: None)
    monkeypatch.setattr(
        ultron_brain, "_run_tool", lambda conv, name, args, said="": "ok"
    )
    monkeypatch.setattr(assistant_tools, "memory_facts", lambda: [])
    ultron_brain._DRAFTS.clear()
    ultron_brain._FINAL.clear()
    return ultron_brain


MSGS = [{"role": "user", "content": "open the calculator"}]


@pytest.mark.parametrize(
    ("rounds", "levels"),
    [(0, ["easy"]), (1, ["easy", "normal"]), (3, ["easy", "normal", "normal", "hard"])],
)
def test_effort_grows_with_tool_rounds(brain, monkeypatch, rounds, levels):
    monkeypatch.setattr(brain, "_chat_stream", _script(rounds))
    items = list(brain.reply_events("t", MSGS))
    efforts = [
        i["level"] for i in items if isinstance(i, dict) and i["type"] == "effort"
    ]
    assert efforts == levels
    tools = [
        (i["name"], i["phase"])
        for i in items
        if isinstance(i, dict) and i["type"] == "tool"
    ]
    assert tools == [("open_app", "start"), ("open_app", "end")] * rounds
    assert (
        "".join(i for i in items if isinstance(i, str)).strip() == "Here you go, sir."
    )


def test_reply_stream_is_text_only(brain, monkeypatch):
    monkeypatch.setattr(brain, "_chat_stream", _script(2))
    parts = list(brain.reply_stream("t", MSGS))
    assert all(isinstance(p, str) for p in parts)
    assert "".join(parts).strip() == "Here you go, sir."


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(ultron_brain.ultron_router)
    return TestClient(app, base_url="http://127.0.0.1")


def test_route_sends_frames_only_when_asked(brain, monkeypatch):
    monkeypatch.setattr(brain, "_chat_stream", _script(1))
    client = _client()
    plain = client.post("/v1/ultron/reply/stream", json={"messages": MSGS})
    assert plain.status_code == 200
    assert brain.EVENT_MARK not in plain.text
    assert plain.text.strip() == "Here you go, sir."

    monkeypatch.setattr(brain, "_chat_stream", _script(1))
    rich = client.post(
        "/v1/ultron/reply/stream", json={"messages": MSGS, "events": True}
    )
    text, frames = _split(rich.text, brain.EVENT_MARK)
    assert {"type": "tool", "name": "open_app", "phase": "start"} in frames
    assert {"type": "effort", "level": "normal", "round": 1} in frames
    assert text.strip() == "Here you go, sir."


def _split(body: str, mark: str) -> tuple[str, list[dict]]:
    """Separate answer text from status frames (mark + one JSON line)."""
    head, *rest = body.split(mark)
    text, frames = [head], []
    for chunk in rest:
        line, _, tail = chunk.partition("\n")
        frames.append(json.loads(line))
        text.append(tail)
    return "".join(text), frames


KO_ONLY = {
    "role": "system",
    "content": "The user speaks Korean. Always reply only in natural, polite Korean. "
    "Never reply in English.",
}
KO_FORMAT = {"role": "system", "content": "Reply in English, then a [KO] line."}


@pytest.mark.parametrize(
    ("setting", "note", "rounds"),
    [
        (KO_ONLY, ultron_brain._KO_ONLY, 0),
        (KO_ONLY, ultron_brain._KO_ONLY, 2),
        (KO_FORMAT, ultron_brain._KO_FORMAT, 0),
        (KO_FORMAT, ultron_brain._KO_FORMAT, 2),
    ],
)
def test_korean_reminder_is_last_before_every_answer(brain, monkeypatch, setting, note, rounds):
    seen = []
    script = _script(rounds)

    def chat_stream(convo, *a, **k):
        seen.append(list(convo))
        return (yield from script(convo, *a, **k))

    monkeypatch.setattr(brain, "_chat_stream", chat_stream)
    list(brain.reply_events("t", [setting, *MSGS]))
    assert len(seen) == rounds + 1
    for convo in seen:
        assert convo[-1]["role"] == "system" and convo[-1]["content"] == note
        assert sum(m.get("content") == note for m in convo) == 1


def test_no_korean_reminder_in_english(brain, monkeypatch):
    seen = []
    script = _script(1)

    def chat_stream(convo, *a, **k):
        seen.append(list(convo))
        return (yield from script(convo, *a, **k))

    monkeypatch.setattr(brain, "_chat_stream", chat_stream)
    list(brain.reply_events("t", MSGS))
    notes = (ultron_brain._KO_ONLY, ultron_brain._KO_FORMAT)
    assert not any(m.get("content") in notes for convo in seen for m in convo)
