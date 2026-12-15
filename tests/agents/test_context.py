import copy
import json

import pytest

from minisweagent.agents.default import DefaultAgent
from minisweagent.environments.local import LocalEnvironment
from minisweagent.models.test_models import DeterministicModel, make_output
from minisweagent.utils.context import compact_observations


def observation(text: str, **kwargs) -> dict:
    return {"role": "user", "content": text, "extra": {"raw_output": text, "returncode": 0, **kwargs}}


def history() -> list[dict]:
    return [
        {"role": "system", "content": "system"},
        {"role": "user", "content": "task"},
        {"role": "assistant", "content": "reasoning"},
        observation("head" + "x" * 10000 + "tail"),
        observation("failure" * 1000, returncode=1),
        observation("timeout" * 1000, exception_info="TimeoutExpired"),
        {"role": "user", "content": "User clarification " * 1000},
        observation("recent" * 1000),
    ]


def test_compaction_disabled():
    messages = history()
    assert compact_observations(messages, max_chars=0, keep_recent=0) is messages


def test_compaction_only_shortens_old_successful_observations():
    messages = history()
    original = copy.deepcopy(messages)
    compacted = compact_observations(messages, max_chars=100, keep_recent=1)
    assert messages == original
    assert compacted[:3] == original[:3]
    assert compacted[4:] == original[4:]
    assert compacted[3]["extra"] == original[3]["extra"]
    summary = json.loads(compacted[3]["content"])
    assert summary["observation_head"].startswith("head")
    assert summary["observation_tail"].endswith("tail")
    assert summary["elided_chars"] == len(original[3]["content"]) - 100
    assert summary["returncode"] == 0
    assert len(compacted[3]["content"]) < len(original[3]["content"])
    assert compacted == compact_observations(messages, max_chars=100, keep_recent=1)


@pytest.mark.parametrize(
    ("message", "key"),
    [
        ({"role": "tool", "tool_call_id": "call_1", "content": "x" * 1000}, "content"),
        ({"type": "function_call_output", "call_id": "call_2", "output": "x" * 1000}, "output"),
    ],
)
def test_tool_protocol_is_preserved(message, key):
    message = {**message, "extra": {"raw_output": "x" * 1000, "returncode": 0}}
    messages = history()[:2] + [message]
    compacted = compact_observations(messages, max_chars=100, keep_recent=0)
    assert compacted[2][key] != message[key]
    assert {k: v for k, v in compacted[2].items() if k != key} == {
        k: v for k, v in message.items() if k != key
    }


def test_structured_content_and_short_messages_are_unchanged():
    messages = history()[:2] + [
        observation("short"),
        {**observation("x" * 1000), "content": [{"type": "image_url", "image_url": {"url": "data:image/png;base64,abc"}}]},
    ]
    assert compact_observations(messages, max_chars=100, keep_recent=0) == messages


class RecordingModel(DeterministicModel):
    def query(self, messages, **kwargs):
        self.received = copy.deepcopy(messages)
        return super().query(messages, **kwargs)


@pytest.mark.parametrize("max_chars", [0, 100])
def test_agent_queries_with_compaction_but_saves_original_history(max_chars, tmp_path):
    model = RecordingModel(outputs=[make_output("next step", [])])
    agent = DefaultAgent(
        model,
        LocalEnvironment(),
        system_template="system",
        instance_template="task",
        compact_observation_chars=max_chars,
        compact_keep_recent=1,
    )
    original = history()
    agent.add_messages(*copy.deepcopy(original))
    agent.query()
    expected = compact_observations(original, max_chars=max_chars, keep_recent=1)
    assert model.received == expected
    assert agent.messages[:-1] == original
    path = tmp_path / "trajectory.json"
    agent.save(path)
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["messages"][:-1] == original
    assert saved["info"]["config"]["agent"]["compact_observation_chars"] == max_chars
