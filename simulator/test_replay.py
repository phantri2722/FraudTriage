"""Check that replay sends only event fields and stops on API errors."""

import io
import json
from unittest.mock import patch
from urllib.error import HTTPError

import pytest

from simulator.replay import load_transactions, replay

CSV = (
    "trans_num,trans_date_trans_time,amt,category,is_fraud\n"
    "late,2020-06-21 23:30:00,1000,shopping_net,1\n"
    "early,2020-06-21 12:00:00,2.86,personal_care,0\n"
)
URL = "http://127.0.0.1:8000/transactions/score"


def test_api_replay_sends_events_in_order(capsys):
    transactions = load_transactions(io.StringIO(CSV), limit=0)
    sent = []

    def respond(request, timeout):
        event = json.loads(request.data)
        sent.append(event)
        assert timeout == 5
        assert request.get_method() == "POST"
        assert set(event) == {"trans_num", "trans_date_trans_time", "amt", "category"}
        return io.BytesIO(json.dumps({"trans_num": event["trans_num"], "status": "scored"}).encode())

    with patch("simulator.replay.urlopen", side_effect=respond), patch(
        "simulator.replay.time.sleep"
    ) as sleep:
        replay(transactions, interval=0.1, url=URL, timeout=5)
    assert [event["trans_num"] for event in sent] == ["early", "late"]
    results = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [result["trans_num"] for result in results] == ["early", "late"]
    sleep.assert_called_once_with(0.1)


def test_api_error_stops_replay(capsys):
    transactions = load_transactions(io.StringIO(CSV), limit=0)
    error = HTTPError(URL, 503, "Unavailable", {}, io.BytesIO(b'{"status":"unscored"}'))
    with patch("simulator.replay.urlopen", side_effect=error) as send:
        with pytest.raises(ValueError, match="early: HTTP 503"):
            replay(transactions, interval=0, url=URL)
    assert send.call_count == 1
    assert capsys.readouterr().out == ""


def test_terminal_only_replay_still_works(capsys):
    transactions = load_transactions(io.StringIO(CSV), limit=1)
    with patch("simulator.replay.urlopen") as send:
        replay(transactions, interval=0)
    send.assert_not_called()
    event = json.loads(capsys.readouterr().out)
    assert event["trans_num"] == "early"
    assert "is_fraud" not in event
