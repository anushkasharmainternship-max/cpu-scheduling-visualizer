from osim import deadlock

AV = [3, 3, 2]
MAX = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]
ALLOC = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]


# ---- valid -------------------------------------------------------------------
def test_need_matrix():
    assert deadlock.need_matrix(MAX, ALLOC)[0] == [7, 4, 3]


def test_safe_sequence_textbook():
    s = deadlock.safety(AV, MAX, ALLOC)
    assert s.safe and s.sequence == [1, 3, 4, 0, 2]


def test_request_granted():
    r = deadlock.request(AV, MAX, ALLOC, 1, [1, 0, 2])
    assert r.granted and r.new_available == [2, 3, 0]


def test_request_denied_unsafe():
    r = deadlock.request(AV, MAX, ALLOC, 4, [3, 3, 0])
    assert not r.granted and "unsafe" in r.reason


def test_request_more_than_need_is_error():
    r = deadlock.request(AV, MAX, ALLOC, 1, [2, 0, 0])
    assert not r.granted and "remaining need" in r.reason


def test_request_more_than_available_waits():
    r = deadlock.request(AV, MAX, ALLOC, 0, [4, 0, 0])
    assert not r.granted and "must wait" in r.reason


def test_detection_no_deadlock_textbook():
    alloc = [[0, 1, 0], [2, 0, 0], [3, 0, 3], [2, 1, 1], [0, 0, 2]]
    req = [[0, 0, 0], [2, 0, 2], [0, 0, 0], [1, 0, 0], [0, 0, 2]]
    assert deadlock.detect([0, 0, 0], alloc, req).safe


def test_detection_deadlock_and_recovery():
    alloc = [[0, 1, 0], [2, 0, 0], [3, 0, 3], [2, 1, 1], [0, 0, 2]]
    req = [[0, 0, 0], [2, 0, 2], [0, 0, 1], [1, 0, 0], [0, 0, 2]]
    d = deadlock.detect([0, 0, 0], alloc, req)
    assert not d.safe and d.blocked == [1, 2, 3, 4]
    aborted, after = deadlock.recover([0, 0, 0], alloc, req)
    assert aborted == [2] and after.safe


# ---- boundary / invalid ------------------------------------------------------
def test_zero_available_but_zero_need_is_safe():
    assert deadlock.safety([0], [[1], [2]], [[1], [2]]).safe


def test_unsafe_state():
    s = deadlock.safety([0, 0], [[2, 2], [2, 2]], [[1, 1], [1, 1]])
    assert not s.safe and s.blocked == [0, 1]


def test_request_bad_process_and_negative():
    assert not deadlock.request(AV, MAX, ALLOC, 9, [0, 0, 0]).granted
    assert not deadlock.request(AV, MAX, ALLOC, 0, [-1, 0, 0]).granted
