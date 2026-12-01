import json
from typing import Any

from starlette.testclient import TestClient

from constants import CHAT_COMPLETIONS_PATH

REQUEST = {"model": "openai/gpt-4o-mini", "messages": [{"role": "user"}]}


def events(body: str) -> list[str]:
    return [
        line.removeprefix("data: ")
        for line in body.splitlines()
        if line.startswith("data: ")
    ]


def test_answers_whole_completion(client: TestClient) -> None:
    response = client.post(url=CHAT_COMPLETIONS_PATH, json=REQUEST)

    assert response.status_code == 200
    answer = response.json()
    assert answer["object"] == "chat.completion"
    assert answer["model"] == "openai/gpt-4o-mini"
    assert answer["provider"] == "Mock"
    assert answer["choices"][0]["message"]["content"] == (
        "The gateway is under load"
    )
    usage = answer["usage"]
    assert usage["completion_tokens"] == 5
    assert usage["total_tokens"] == usage["prompt_tokens"] + 5
    assert usage["cost"] > 0


def test_streams_tokens_then_usage(client: TestClient) -> None:
    response = client.post(
        url=CHAT_COMPLETIONS_PATH, json=REQUEST | {"stream": True}
    )

    assert response.status_code == 200
    assert response.headers["Content-Type"].startswith("text/event-stream")
    *chunks, done = events(body=response.text)
    assert done == "[DONE]"
    parsed: list[dict[str, Any]] = [json.loads(chunk) for chunk in chunks]
    *tokens, finish, usage = parsed
    text = "".join(c["choices"][0]["delta"]["content"] for c in tokens)
    assert text == "The gateway is under load"
    assert finish["choices"][0]["finish_reason"] == "stop"
    assert usage["choices"] == []
    assert usage["usage"]["completion_tokens"] == 5
    assert len({chunk["id"] for chunk in parsed}) == 1


def test_max_tokens_cuts_answer(client: TestClient) -> None:
    response = client.post(
        url=CHAT_COMPLETIONS_PATH, json=REQUEST | {"max_tokens": 2}
    )

    assert response.json()["usage"]["completion_tokens"] == 2


def test_rejects_broken_body(client: TestClient) -> None:
    response = client.post(url=CHAT_COMPLETIONS_PATH, content=b"not json")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == 400
