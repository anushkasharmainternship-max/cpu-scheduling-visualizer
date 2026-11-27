from osim import memory

REFS = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
BELADY = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
BLOCKS = [100, 500, 200, 300, 600]
SIZES = [212, 417, 112, 426]


# ---- valid: textbook answers ----------------------------------------------
def test_page_faults_textbook():
    assert memory.fifo(REFS, 3).faults == 15
    assert memory.lru(REFS, 3).faults == 12
    assert memory.optimal(REFS, 3).faults == 9


def test_hits_plus_faults_equals_references():
    for fn in memory.PAGE_ALGORITHMS.values():
        r = fn(REFS, 3)
        assert r.hits + r.faults == len(REFS)
        assert abs(r.hit_ratio + r.fault_ratio - 1) < 1e-9


def test_fifo_frame_trace_first_steps():
    steps = memory.fifo(REFS, 3).steps
    assert steps[2].frames == [7, 0, 1]
    assert steps[3].frames == [2, 0, 1] and steps[3].replaced == 7


def test_beladys_anomaly_detected_for_fifo_only():
    curve = memory.faults_by_frames(BELADY, 5)
    assert curve["fifo"][2:4] == [9, 10]          # 3 frames: 9 faults, 4 frames: 10
    assert memory.belady_anomaly(curve["fifo"]) == [4]
    assert memory.belady_anomaly(curve["lru"]) == []
    assert memory.belady_anomaly(curve["optimal"]) == []


def test_allocation_textbook():
    assert memory.first_fit(BLOCKS, SIZES).placement == [1, 4, 1, None]
    assert memory.best_fit(BLOCKS, SIZES).placement == [3, 1, 2, 4]
    assert memory.worst_fit(BLOCKS, SIZES).placement == [4, 1, 4, None]


def test_external_fragmentation_reported():
    ff = memory.first_fit(BLOCKS, SIZES)
    assert ff.external_fragmentation == 959 and ff.largest_hole == 300
    assert memory.best_fit(BLOCKS, SIZES).external_fragmentation == 0


# ---- boundary --------------------------------------------------------------
def test_one_frame_every_new_page_faults():
    assert memory.lru([1, 1, 2, 2, 1], 1).faults == 3


def test_frames_more_than_distinct_pages_only_cold_misses():
    for fn in memory.PAGE_ALGORITHMS.values():
        assert fn(REFS, 10).faults == len(set(REFS))


def test_process_exactly_fills_block():
    r = memory.best_fit([100], [100])
    assert r.placement == [0] and r.holes == [0] and r.utilization == 100.0


def test_process_larger_than_every_block():
    r = memory.first_fit([50, 60], [70])
    assert r.placement == [None] and r.external_fragmentation == 110
