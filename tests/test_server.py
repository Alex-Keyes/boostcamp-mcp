"""Tool-level tests for get_training_history."""
import json

import pytest
from boostcampapi import BoostcampAuthException

from boostcamp_mcp import server

RAW_HISTORY = {
    "data": {
        "2026-06-10": [{
            "name": "Example Program",
            "title": "Week 1 - Day 1",
            "finished_at": "2026-06-10 21:08:23",
            "records": [{
                "name": "Squat (Barbell)",
                "sets": [{"value": "100", "amount": "5", "valueEmpty": False,
                          "amountEmpty": False, "skipped": False, "weight_unit": "kg"}],
            }],
        }],
    },
}


class FakeAPI:
    def __init__(self, fail_auth=False):
        self.fail_auth = fail_auth

    async def get_training_history(self, timezone_offset):
        if self.fail_auth:
            raise BoostcampAuthException("expired")
        return RAW_HISTORY


def _call(tool):
    """FastMCP may wrap decorated tools; fall back to the underlying function."""
    return getattr(tool, "fn", tool)


@pytest.fixture
def clients(monkeypatch):
    """Queue of clients that get_api_client hands out, in order."""
    queue = []

    async def get_api_client(*, force_refresh=False):
        return queue.pop(0)

    monkeypatch.setattr(server, "get_api_client", get_api_client)
    return queue


async def test_training_history_returns_workouts(clients):
    clients.append(FakeAPI())

    result = json.loads(await _call(server.get_training_history)())

    assert result["pagination"]["total"] == 1
    assert result["workouts"][0]["exercises"] == ["Squat (Barbell)"]


async def test_training_history_retries_with_refreshed_token(clients, monkeypatch):
    monkeypatch.setenv("BOOSTCAMP_REFRESH_TOKEN", "test-refresh-token")
    clients.extend([FakeAPI(fail_auth=True), FakeAPI()])

    result = json.loads(await _call(server.get_training_history)())

    assert result["pagination"]["total"] == 1
