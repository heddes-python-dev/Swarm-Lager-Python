"""Simulate AI learning phase progression."""

from learning import ErrorEvent, LearningPhase, LearningState


def _evt(t, kind="STALL", source="robot", severity=2, task=None):
    return ErrorEvent(time_s=t, kind=kind, source=source, severity=severity, task_kind=task)


def test_starts_in_observe():
    ls = LearningState()
    assert ls.phase == LearningPhase.OBSERVE
    assert ls.phase_progress == 0


def test_observe_to_detect():
    ls = LearningState()
    for i in range(3):
        ls.record(_evt(i, task="PICK"))
    assert ls.phase in {LearningPhase.OBSERVE, LearningPhase.DETECT}
    ls.record(_evt(4, kind="STALL", source="robot"))
    ls.record(_evt(5, kind="STALL", source="robot"))
    assert ls.phase_index() >= 1
    assert ls.phase in {
        LearningPhase.DETECT, LearningPhase.SUGGEST, LearningPhase.ADAPT, LearningPhase.STABILIZE,
    }


def test_suggest_and_adapt_with_volume():
    ls = LearningState()
    for i in range(10):
        ls.record(_evt(i, kind="BOT_FAILURE", source="robot", severity=3, task="PICK"))
    for i in range(3):
        ls.record(_evt(20 + i, kind="TASK_DROPPED", source="system", severity=4))
    assert ls.phase in {LearningPhase.SUGGEST, LearningPhase.ADAPT}
    assert ls.suggested_autonomy_delta() <= 0


def test_stabilize_with_success_streak():
    ls = LearningState()
    for i in range(8):
        ls.record(_evt(i, source="robot", severity=2, task="PICK"))
    for _ in range(6):
        ls.note_success(100)
    assert ls.phase in {LearningPhase.STABILIZE, LearningPhase.SUGGEST, LearningPhase.ADAPT}
    assert ls.success_streak >= 5


def test_adapt_recommends_lower_autonomy():
    ls = LearningState()
    ls.record(_evt(0, task="QC", severity=2))
    for i in range(15):
        ls.record(_evt(i + 1, task="QC", severity=3 if i < 12 else 4, source="human"))
    assert ls.phase == LearningPhase.ADAPT
    assert ls.suggested_autonomy_delta() < 0


def test_transitions_logged():
    ls = LearningState()
    for i in range(12):
        ls.record(_evt(i, severity=3 if i < 10 else 4, source="robot", task="PICK"))
    assert len(ls.transitions) >= 1
    assert ls.transitions[0].to_phase in {p.value for p in LearningPhase}
