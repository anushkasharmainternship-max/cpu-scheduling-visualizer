import pytest

from osim import disk

REQ = [98, 183, 37, 122, 14, 124, 65, 67]


@pytest.mark.parametrize("fn, expected", [
    (disk.fcfs, 640), (disk.sstf, 236), (disk.scan, 331),
    (disk.cscan, 382), (disk.look, 299), (disk.clook, 322),
])
def test_textbook_head_movement_up(fn, expected):
    assert fn(REQ, 53, 200, "up").total_movement == expected


def test_scan_down_textbook():
    r = disk.scan(REQ, 53, 200, "down")
    assert r.total_movement == 236 and r.path[:4] == [53, 37, 14, 0]


def test_every_request_served_exactly_once():
    for r in disk.run_all(REQ, 53, 200):
        served = [c for c in r.order if c in REQ]
        assert sorted(served) == sorted(REQ)


def test_sstf_order():
    assert disk.sstf(REQ, 53, 200).order == [65, 67, 37, 14, 98, 122, 124, 183]


# ---- boundary ------------------------------------------------------------------
def test_single_request_at_head():
    for r in disk.run_all([53], 53, 200):
        assert r.total_movement == 0


def test_all_requests_on_one_side_scan_skips_far_end():
    r = disk.scan([60, 70], 50, 200, "up")
    assert r.path == [50, 60, 70] and r.total_movement == 20


def test_requests_at_disk_edges():
    r = disk.look([0, 199], 100, 200, "up")
    assert r.total_movement == 99 + 199


def test_average_seek():
    assert disk.fcfs(REQ, 53, 200).average_seek(len(REQ)) == 80.0
