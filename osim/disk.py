"""Storage management: disk (head) scheduling algorithms.

Conventions (stated so results are reproducible):
- SCAN / C-SCAN travel to the last (or first) cylinder of the disk.
- LOOK / C-LOOK turn at the last request instead.
- C-SCAN and C-LOOK count the return sweep in the total head movement.
- SSTF ties (two requests equally close) go to the lower cylinder.
"""
from dataclasses import dataclass


@dataclass
class DiskResult:
    algorithm: str
    head: int
    path: list          # cylinders visited in order, starting with the head

    @property
    def order(self):
        return self.path[1:]

    @property
    def total_movement(self):
        return sum(abs(b - a) for a, b in zip(self.path, self.path[1:]))

    def average_seek(self, n_requests):
        return self.total_movement / n_requests if n_requests else 0.0


def fcfs(reqs, head, size, direction="up"):
    return DiskResult("FCFS", head, [head] + list(reqs))


def sstf(reqs, head, size, direction="up"):
    pending, pos, path = list(reqs), head, [head]
    while pending:
        nxt = min(pending, key=lambda r: (abs(r - pos), r))
        pending.remove(nxt)
        path.append(nxt)
        pos = nxt
    return DiskResult("SSTF", head, path)


def _split(reqs, head):
    lower = sorted((r for r in reqs if r < head), reverse=True)
    upper = sorted(r for r in reqs if r >= head)
    return lower, upper


def scan(reqs, head, size, direction="up"):
    lower, upper = _split(reqs, head)
    if direction == "up":
        path = [head] + upper + ([size - 1] if lower and (not upper or upper[-1] != size - 1) else []) + lower
    else:
        path = [head] + lower + ([0] if upper and (not lower or lower[-1] != 0) else []) + upper
    return DiskResult("SCAN", head, path)


def cscan(reqs, head, size, direction="up"):
    lower, upper = _split(reqs, head)
    if direction == "up":
        tail = sorted(lower)
        path = [head] + upper + ([size - 1, 0] if tail else []) + tail
    else:
        tail = sorted(upper, reverse=True)
        path = [head] + lower + ([0, size - 1] if tail else []) + tail
    path = [p for i, p in enumerate(path) if i == 0 or p != path[i - 1]]
    return DiskResult("C-SCAN", head, path)


def look(reqs, head, size, direction="up"):
    lower, upper = _split(reqs, head)
    path = [head] + (upper + lower if direction == "up" else lower + upper)
    return DiskResult("LOOK", head, path)


def clook(reqs, head, size, direction="up"):
    lower, upper = _split(reqs, head)
    if direction == "up":
        path = [head] + upper + sorted(lower)
    else:
        path = [head] + lower + sorted(upper, reverse=True)
    return DiskResult("C-LOOK", head, path)


DISK_ALGORITHMS = {"fcfs": fcfs, "sstf": sstf, "scan": scan, "cscan": cscan, "look": look, "clook": clook}


def run_all(reqs, head, size, direction="up"):
    return [fn(reqs, head, size, direction) for fn in DISK_ALGORITHMS.values()]
