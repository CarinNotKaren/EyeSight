from datetime import datetime, timezone
from types import SimpleNamespace

from assistant import evidence_service


def test_retrieve_question_evidence_uses_only_the_question_snapshot(monkeypatch):
    captured = {}

    def fake_search_frames(**kwargs):
        captured.update(kwargs)
        return [{
            "frame_id": 41,
            "image_storage_key": "frames/session-7/frame-41.jpg",
            "captured_at": "2026-11-08T10:15:00",
            "similarity": None,
        }]

    monkeypatch.setattr(evidence_service, "search_frames", fake_search_frames)

    question = SimpleNamespace(
        session_id=7,
        question_text="What is in front of me?",
        retrieval_configuration={"requested_frame_id": 41},
    )
    result = evidence_service.retrieve_question_evidence(question)

    assert captured["session_id"] == 7
    assert captured["query"] is None
    assert captured["top_k"] == 1
    assert captured["frame_id"] == 41
    assert result["selection_mode"] == "question_time"
    assert result["count"] == 1
    assert result["frames"][0]["frame_id"] == 41
    assert result["retrieval_version"] == "question-time-frame-v2"


def test_retrieve_question_evidence_preserves_empty_results(monkeypatch):
    # An empty result is valid: the answering stage can produce a no-evidence response.
    monkeypatch.setattr(evidence_service, "search_frames", lambda **kwargs: [])

    question = SimpleNamespace(
        session_id=7,
        question_text="What is in front of me?",
        search_from_at=None,
        search_to_at=None,
    )

    result = evidence_service.retrieve_question_evidence(question)

    assert result["count"] == 0
    assert result["frames"] == []

def test_retrieve_question_evidence_uses_exact_current_frame(monkeypatch):
    captured = {}

    # Capture the retrieval arguments without loading Member 2's ML dependencies.
    def fake_search_frames(**kwargs):
        captured.update(kwargs)
        return [
            {
                "frame_id": 52,
                "image_storage_key": "frames/session-7/frame-52.jpg",
                "captured_at": "2026-11-09T10:15:00",
                "similarity": None,
            }
        ]

    monkeypatch.setattr(evidence_service, "search_frames", fake_search_frames)

    question = SimpleNamespace(
        session_id=7,
        question_text="What is in front of me?",
        search_from_at=None,
        search_to_at=None,
        retrieval_configuration={"requested_frame_id": 52},
    )

    result = evidence_service.retrieve_question_evidence(question)

    # The exact frame is requested without semantic embedding.
    assert captured["session_id"] == 7
    assert captured["frame_id"] == 52
    assert captured["query"] is None
    assert captured["top_k"] == 1

    assert result["selection_mode"] == "question_time"
    assert result["count"] == 1
    assert result["frames"][0]["frame_id"] == 52


def test_retrieve_question_evidence_never_falls_back_to_history(monkeypatch):
    def unexpected_search(**kwargs):
        raise AssertionError("Historical frames must not be searched for a live question.")

    monkeypatch.setattr(evidence_service, "search_frames", unexpected_search)

    question = SimpleNamespace(
        session_id=7,
        question_text="What is in front of me?",
        retrieval_configuration=None,
    )
    result = evidence_service.retrieve_question_evidence(question)

    assert result["selection_mode"] == "question_snapshot_missing"
    assert result["count"] == 0
    assert result["frames"] == []
    assert result["retrieval_version"] == "question-time-frame-v2"