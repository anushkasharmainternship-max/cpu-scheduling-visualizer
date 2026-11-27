"""Memory management: page replacement and contiguous allocation."""
from dataclasses import dataclass, field


# ---- page replacement -------------------------------------------------------
@dataclass
class PageStep:
    page: int
    frames: list          # frame contents after this reference (None = empty)
    hit: bool
    replaced: object = None


@dataclass
class PageResult:
    algorithm: str
    n_frames: int
    steps: list = field(default_factory=list)

    @property
    def faults(self):
        return sum(1 for s in self.steps if not s.hit)

    @property
    def hits(self):
        return len(self.steps) - self.faults

    @property
    def fault_ratio(self):
        return self.faults / len(self.steps) if self.steps else 0.0

    @property
    def hit_ratio(self):
        return 1 - self.fault_ratio if self.steps else 0.0


def _run(name, refs, n, choose_victim):
    """Generic pager. choose_victim(frames, i, history) -> index of frame to replace."""
    frames, steps, loaded_at, last_used = [None] * n, [], {}, {}
    for i, page in enumerate(refs):
        if page in frames:
            last_used[page] = i
            steps.append(PageStep(page, list(frames), True))
            continue
        replaced = None
        if None in frames:
            slot = frames.index(None)
        else:
            slot = choose_victim(frames, i, loaded_at, last_used)
            replaced = frames[slot]
        frames[slot] = page
        loaded_at[page] = i
        last_used[page] = i
        steps.append(PageStep(page, list(frames), False, replaced))
    return PageResult(name, n, steps)


def fifo(refs, n):
    return _run("FIFO", refs, n, lambda fr, i, loaded, used: min(range(len(fr)), key=lambda k: loaded[fr[k]]))


def lru(refs, n):
    return _run("LRU", refs, n, lambda fr, i, loaded, used: min(range(len(fr)), key=lambda k: used[fr[k]]))


def optimal(refs, n):
    def victim(fr, i, loaded, used):
        def next_use(p):
            for j in range(i + 1, len(refs)):
                if refs[j] == p:
                    return j
            return float("inf")
        # farthest next use; ties -> the frame loaded earliest (FIFO among them)
        return max(range(len(fr)), key=lambda k: (next_use(fr[k]), -loaded[fr[k]]))
    return _run("Optimal", refs, n, victim)


PAGE_ALGORITHMS = {"fifo": fifo, "lru": lru, "optimal": optimal}


def faults_by_frames(refs, max_frames=None):
    """Page faults for 1..max_frames frames, per algorithm (for the thrashing / Belady chart)."""
    max_frames = max_frames or max(1, len(set(refs)))
    return {name: [fn(refs, k).faults for k in range(1, max_frames + 1)]
            for name, fn in PAGE_ALGORITHMS.items()}


def belady_anomaly(fault_list):
    """Frame counts that gave MORE faults than one frame fewer (FIFO can do this).
    fault_list[0] is for 1 frame, so index k is k + 1 frames."""
    return [k + 2 for k in range(len(fault_list) - 1) if fault_list[k + 1] > fault_list[k]]


# ---- contiguous allocation (variable partitions) ------------------------------
@dataclass
class AllocResult:
    algorithm: str
    blocks: list                 # original block sizes
    holes: list                  # remaining free size in each block
    placement: list              # per process: block index or None
    sizes: list

    @property
    def allocated(self):
        return [i for i, b in enumerate(self.placement) if b is not None]

    @property
    def unallocated(self):
        return [i for i, b in enumerate(self.placement) if b is None]

    @property
    def used(self):
        return sum(self.sizes[i] for i in self.allocated)

    @property
    def utilization(self):
        return 100.0 * self.used / sum(self.blocks)

    @property
    def free_total(self):
        return sum(self.holes)

    @property
    def largest_hole(self):
        return max(self.holes) if self.holes else 0

    @property
    def external_fragmentation(self):
        """Free memory that exists but could not be used: total free space, counted
        only when some process was refused even though enough total space was free."""
        refused = [self.sizes[i] for i in self.unallocated]
        if refused and any(s <= self.free_total for s in refused):
            return self.free_total
        return 0


def _allocate(name, blocks, sizes, pick):
    holes, placement = list(blocks), []
    for s in sizes:
        fits = [i for i, h in enumerate(holes) if h >= s]
        if not fits:
            placement.append(None)
            continue
        b = pick(fits, holes)
        holes[b] -= s
        placement.append(b)
    return AllocResult(name, list(blocks), holes, placement, list(sizes))


def first_fit(blocks, sizes):
    return _allocate("First Fit", blocks, sizes, lambda fits, h: fits[0])


def best_fit(blocks, sizes):
    return _allocate("Best Fit", blocks, sizes, lambda fits, h: min(fits, key=lambda i: (h[i], i)))


def worst_fit(blocks, sizes):
    return _allocate("Worst Fit", blocks, sizes, lambda fits, h: max(fits, key=lambda i: (h[i], -i)))


ALLOC_ALGORITHMS = {"first": first_fit, "best": best_fit, "worst": worst_fit}
