"""Resolve the exact camera frame captured when a question was submitted.

Historical semantic retrieval is deliberately disabled for live questions:
answers must describe the user's current view, not a frame from earlier.
"""

from datetime import datetime, timezone
from time import perf_counter


def search_frames(**kwargs):
    # Import the AI retrieval pipeline only when real retrieval is requested.
    # This keeps unit tests independent from NumPy and OpenCLIP installations.
    from multimedia.frame_retrieval import search_frames as retrieve_frames

    return retrieve_frames(**kwargs)


def retrieve_question_evidence(question):
    started = perf_counter()
    configuration = getattr(question, "retrieval_configuration", None) or {}
    requested_frame_id = configuration.get("requested_frame_id")

    # Missing question-time evidence is an explicit no-evidence result.
    # Never search the session timeline as a fallback.
    if requested_frame_id is None:
        results = []
        selection_mode = "question_snapshot_missing"
    else:
        results = search_frames(
            session_id=question.session_id,
            query=None,
            top_k=1,
            frame_id=requested_frame_id,
        )
        selection_mode = "question_time"

    return {
        "retrieval_version": "question-time-frame-v2",
        "selection_mode": selection_mode,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "retrieval_latency_ms": round((perf_counter() - started) * 1000),
        "query": question.question_text,
        "top_k": 1,
        "count": len(results),
        "frames": results,
    }
