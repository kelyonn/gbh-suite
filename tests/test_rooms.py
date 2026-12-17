"""Tests for the room pages: every room opens, an unknown one is a 404, and
each room only shows the notifications its own agent sent."""

import json

import pytest
from fastapi.testclient import TestClient

import rooms
import server


@pytest.fixture
def client(gbh_home, no_real_network_side_effects, monkeypatch):
    monkeypatch.setattr(server, "ZERO_LOG", gbh_home.data_dir / "zero_last_run.txt")
    monkeypatch.setattr(rooms, "DATA_DIR", gbh_home.data_dir)
    return TestClient(server.app, base_url="http://127.0.0.1:2525")


@pytest.mark.parametrize("slug", rooms.ORDER)
def test_every_room_opens(client, slug):
    resp = client.get(f"/rooms/{slug}")
    assert resp.status_code == 200
    assert resp.headers["Cache-Control"] == "no-store"
    assert rooms.room_context(slug)["name"] in resp.text


def test_unknown_room_is_404(client):
    assert client.get("/rooms/nobody").status_code == 404


def test_lobby_links_to_every_room(client):
    html = client.get("/").text
    for slug in rooms.ORDER:
        assert f'href="/rooms/{slug}"' in html


def test_room_order_wraps_round(client):
    first, last = rooms.ORDER[0], rooms.ORDER[-1]
    assert rooms.room_context(first)["prev"]["slug"] == last
    assert rooms.room_context(last)["next"]["slug"] == first


def test_notes_are_filtered_by_agent_and_skip_probes(gbh_home, monkeypatch):
    monkeypatch.setattr(rooms, "DATA_DIR", gbh_home.data_dir)
    log = gbh_home.data_dir / "notify_audit.jsonl"
    lines = [
        {"staff": "Serge", "message": "report.pdf to Documents", "ts": "2026-12-17T06:00:00+00:00"},
        {"staff": "Dimitri", "message": "Port 3000 is now active.", "ts": "2026-12-17T06:01:00+00:00"},
        {"staff": "Serge", "message": "Probe", "probe": True, "ts": "2026-12-17T06:02:00+00:00"},
        {"staff": "Serge", "message": "photo.png to Images", "ts": "2026-12-17T06:03:00+00:00"},
    ]
    log.write_text("\n".join(json.dumps(x) for x in lines) + "\nnot json\n")
    notes = rooms.recent_notes("Serge")
    assert [n["message"] for n in notes] == ["photo.png to Images", "report.pdf to Documents"]


def test_note_text_is_escaped(client, gbh_home):
    (gbh_home.data_dir / "notify_audit.jsonl").write_text(json.dumps(
        {"staff": "Serge", "message": "<img src=x onerror=alert(1)>", "ts": "2026-12-17T06:00:00+00:00"}) + "\n")
    html = client.get("/rooms/serge").text
    assert "<img src=x onerror=alert(1)>" not in html
    assert "&lt;img src=x onerror=alert(1)&gt;" in html
