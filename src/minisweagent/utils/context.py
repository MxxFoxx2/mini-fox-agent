import json


def _is_observation(message: dict) -> bool:
    extra = message.get("extra", {})
    return (
        "raw_output" in extra
        and "returncode" in extra
        and (message.get("role") in ("user", "tool") or message.get("type") == "function_call_output")
    )


def compact_observations(messages: list[dict], *, max_chars: int, keep_recent: int) -> list[dict]:
    """Make a deterministic model-input view without changing the saved trajectory."""
    if max_chars == 0:
        return messages
    indices = [i for i in range(2, len(messages)) if _is_observation(messages[i])]
    result = messages.copy()
    for i in indices[: max(0, len(indices) - keep_recent)]:
        message = messages[i]
        extra = message["extra"]
        if extra["returncode"] != 0 or extra.get("exception_info"):
            continue
        key = "output" if message.get("type") == "function_call_output" else "content"
        content = message.get(key)
        # Leave structured content (including images) and unknown formats alone.
        if not isinstance(content, str) or len(content) <= max_chars:
            continue
        head = max_chars // 2
        tail = max_chars - head
        summary = json.dumps(
            {
                "returncode": extra["returncode"],
                "observation_head": content[:head],
                "observation_tail": content[-tail:],
                "elided_chars": len(content) - max_chars,
                "warning": "Earlier command observation shortened. Re-read relevant files if needed.",
            },
            ensure_ascii=False,
        )
        if len(summary) < len(content):
            result[i] = {**message, key: summary}
    return result
