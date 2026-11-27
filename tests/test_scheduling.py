import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from osim.scheduling import (IDLE, Process, fcfs, priority_np, priority_p,
                                  round_robin, run_all, sjf, srtf)
from osim.validation import ValidationError as InputError, processes as validate

TEXTBOOK = [Process("P1", 0, 8, 3), Process("P2", 1, 4, 1),
            Process("P3", 2, 9, 4), Process("P4", 3, 5, 2)]


def wt(result):
    return {m.pid: m.waiting for m in result.metrics}


# ---- normal test cases ----------------------------------------------------
def test_fcfs_textbook():
    r = fcfs(TEXTBOOK)
    assert wt(r) == {"P1": 0, "P2": 7, "P3": 10, "P4": 18}
    assert r.avg_waiting == 8.75


def test_sjf_textbook():
    r = sjf(TEXTBOOK)
    assert [p for p, _, _ in r.timeline] == ["P1", "P2", "P4", "P3"]
    assert r.avg_waiting == 7.75


def test_srtf_textbook():
    r = srtf(TEXTBOOK)
    assert r.timeline == [("P1", 0, 1), ("P2", 1, 5), ("P4", 5, 10),
                          ("P1", 10, 17), ("P3", 17, 26)]
    assert r.avg_waiting == 6.5


def test_priority_non_preemptive():
    r = priority_np(TEXTBOOK)
    assert [p for p, _, _ in r.timeline] == ["P1", "P2", "P4", "P3"]


def test_priority_preemptive():
    r = priority_p(TEXTBOOK)
    assert r.timeline[0] == ("P1", 0, 1) and r.timeline[1] == ("P2", 1, 5)


def test_round_robin_q2_order():
    r = round_robin(TEXTBOOK, 2)
    assert [p for p, _, _ in r.timeline][:5] == ["P1", "P2", "P3", "P1", "P4"]
    assert r.metrics[0].completion == 22


def test_metric_identities_hold_for_every_algorithm():
    for r in run_all(TEXTBOOK, 3):
        for m in r.metrics:
            assert m.turnaround == m.completion - m.arrival
            assert m.waiting == m.turnaround - m.burst
            assert 0 <= m.response <= m.waiting
        busy = sum(e - s for p, s, e in r.timeline if p != IDLE)
        assert busy == sum(p.burst for p in TEXTBOOK)


# ---- boundary test cases --------------------------------------------------
def test_single_process():
    for r in run_all([Process("A", 0, 5)], 2):
        assert r.metrics[0].waiting == 0 and r.metrics[0].completion == 5


def test_idle_gap_is_shown():
    ps = [Process("A", 0, 2), Process("B", 6, 3)]
    r = fcfs(ps)
    assert r.timeline == [("A", 0, 2), (IDLE, 2, 6), ("B", 6, 9)]
    assert round(r.cpu_utilization, 1) == round(100 * 5 / 9, 1)


def test_first_arrival_not_at_zero():
    r = fcfs([Process("A", 4, 2)])
    assert r.timeline == [(IDLE, 0, 4), ("A", 4, 6)]
    assert r.cpu_utilization == 100.0


def test_all_arrive_together_ties_use_input_order():
    ps = [Process("A", 0, 3), Process("B", 0, 3), Process("C", 0, 3)]
    assert [p for p, _, _ in sjf(ps).timeline] == ["A", "B", "C"]


def test_quantum_larger_than_all_bursts_equals_fcfs():
    assert round_robin(TEXTBOOK, 100).timeline == fcfs(TEXTBOOK).timeline


def test_quantum_one():
    r = round_robin([Process("A", 0, 2), Process("B", 0, 2)], 1)
    assert [p for p, _, _ in r.timeline] == ["A", "B", "A", "B"]


# ---- invalid input --------------------------------------------------------
@pytest.mark.parametrize("rows, msg", [
    ([], "At least one"),
    ([("P1", "-1", "3")], "arrival"),
    ([("P1", "0", "0")], "burst"),
    ([("P1", "0", "abc")], "whole number"),
    ([("P1", "0", "2"), ("P1", "1", "2")], "duplicate"),
    ([("", "0", "2")], "empty"),
    ([("IDLE", "0", "2")], "reserved"),
    ([("P1", "0")], "at least"),
])
def test_invalid_inputs(rows, msg):
    with pytest.raises(InputError, match=msg):
        validate(rows)


def test_invalid_quantum():
    with pytest.raises(ValueError):
        round_robin(TEXTBOOK, 0)
