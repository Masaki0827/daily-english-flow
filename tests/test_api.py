"""Tests for the FastAPI boundary."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.agents.diary_agent import GeminiServiceError
from app.api.app import app

def test_health_returns_ok():
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_session_then_select_polish_returns_vocab_list():
    grammar_checked_result = "I went to the movie yesterday."
    grammar_explanation = "「go」は過去形の「went」に直しました。"
    polished_versions = [
        "I went to see a movie yesterday.",
        "Yesterday, I visited the cinema.",
        "I enjoyed a film at the cinema yesterday.",
    ]
    selected_polish = polished_versions[1]
    expected_vocab = [
        {"word": "visited", "meaning_ja": "訪れた"},
        {"word": "cinema", "meaning_ja": "映画館"},
    ]

    with (
        patch(
            "app.nodes.grammar_node.check_grammar",
            return_value=(grammar_checked_result, grammar_explanation),
        ),
        patch(
            "app.nodes.polish_node.polish_text",
            return_value=polished_versions,
        ),
        patch(
            "app.nodes.vocab_node.make_vocab_list",
            return_value=expected_vocab,
        ),
        TestClient(app) as client,
    ):
        create_response = client.post(
            "/api/v1/diary-sessions/",
            json={"original_text": "I go to the movie yesterday."},
        )
        assert create_response.status_code == 200

        create_body = create_response.json()
        assert create_body["grammar_checked_result"] == grammar_checked_result
        assert create_body["grammar_explanation"] == grammar_explanation
        assert create_body["polished_result"] == polished_versions

        session_id = create_body["session_id"]

        select_response = client.post(
            f"/api/v1/diary-sessions/{session_id}/polish-selection",
            json={"selected_polish": selected_polish},
        )
        assert select_response.status_code == 200

        select_body = select_response.json()
        assert select_body["selected_polish"] == selected_polish
        assert select_body["vocab_list_result"] == expected_vocab


def test_select_polish_with_unknown_session_id_returns_404():
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/diary-sessions/nonexistent-session-id/polish-selection",
            json={"selected_polish": "I went to see a movie yesterday."},
        )

    assert response.status_code == 404


def test_select_polish_called_twice_returns_409_on_second_call():
    grammar_checked_result = "I went to the movie yesterday."
    grammar_explanation = "「go」は過去形の「went」に直しました。"
    polished_versions = [
        "I went to see a movie yesterday.",
        "Yesterday, I visited the cinema.",
        "I enjoyed a film at the cinema yesterday.",
    ]
    selected_polish = polished_versions[1]
    expected_vocab = [
        {"word": "visited", "meaning_ja": "訪れた"},
    ]

    with (
        patch(
            "app.nodes.grammar_node.check_grammar",
            return_value=(grammar_checked_result, grammar_explanation),
        ),
        patch(
            "app.nodes.polish_node.polish_text",
            return_value=polished_versions,
        ),
        patch(
            "app.nodes.vocab_node.make_vocab_list",
            return_value=expected_vocab,
        ),
        TestClient(app) as client,
    ):
        create_response = client.post(
            "/api/v1/diary-sessions/",
            json={"original_text": "I go to the movie yesterday."},
        )
        session_id = create_response.json()["session_id"]

        first_response = client.post(
            f"/api/v1/diary-sessions/{session_id}/polish-selection",
            json={"selected_polish": selected_polish},
        )
        assert first_response.status_code == 200

        second_response = client.post(
            f"/api/v1/diary-sessions/{session_id}/polish-selection",
            json={"selected_polish": selected_polish},
        )

    assert second_response.status_code == 409


def test_select_polish_with_value_not_in_polished_result_returns_400():
    grammar_checked_result = "I went to the movie yesterday."
    grammar_explanation = "「go」は過去形の「went」に直しました。"
    polished_versions = [
        "I went to see a movie yesterday.",
        "Yesterday, I visited the cinema.",
        "I enjoyed a film at the cinema yesterday.",
    ]

    with (
        patch(
            "app.nodes.grammar_node.check_grammar",
            return_value=(grammar_checked_result, grammar_explanation),
        ),
        patch(
            "app.nodes.polish_node.polish_text",
            return_value=polished_versions,
        ),
        TestClient(app) as client,
    ):
        create_response = client.post(
            "/api/v1/diary-sessions/",
            json={"original_text": "I go to the movie yesterday."},
        )
        session_id = create_response.json()["session_id"]

        response = client.post(
            f"/api/v1/diary-sessions/{session_id}/polish-selection",
            json={"selected_polish": "This is not one of the offered options."},
        )

    assert response.status_code == 400


def test_create_session_returns_502_when_gemini_call_fails():
    with (
        patch(
            "app.nodes.grammar_node.check_grammar",
            side_effect=GeminiServiceError(
                "Failed to check grammar due to an upstream API error."
            ),
        ),
        TestClient(app) as client,
    ):
        response = client.post(
            "/api/v1/diary-sessions/",
            json={"original_text": "I go to the movie yesterday."},
        )

    assert response.status_code == 502
