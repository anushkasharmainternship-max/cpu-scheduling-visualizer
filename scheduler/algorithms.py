"""CPU scheduling algorithms.

Every algorithm takes a list of Process objects and returns a Result:
  - timeline: list of (pid, start, end) slices; pid "IDLE" means CPU idle
  - metrics:  per-process completion / turnaround / waiting / response time

Tie-breaking rule (used everywhere so results are reproducible):
  earlier arrival time first, then smaller process index in the input.
"""
from collections import deque
from dataclasses import dataclass, field

IDLE = "IDLE"


@dataclass
class Process:
    pid: str
    arrival: int
    burst: int
    priority: int = 0  # smaller number = higher priority


@dataclass
class ProcessMetrics:
    pid: str
    arrival: int
    burst: int
    priority: int
    completion: int
    turnaround: int
    waiting: int
    response: int


@dataclass
class Result:
    algorithm: str
    timeline: list = field(default_factory=list)
    metrics: list = field(default_factory=list)

    # ---- summary values -------------------------------------------------
    def _avg(self, attr):
        return sum(getattr(m, attr) for m in self.metrics) / len(self.metrics)

    @property
    def avg_waiting(self):
        return self._avg("waiting")

    @property
    def avg_turnaround(self):
        return self._avg("turnaround")

    @property
    def avg_response(self):
        return self._avg("response")

    @property
    def total_time(self):
        return self.timeline[-1][2] if self.timeline else 0

    @property
    def first_arrival(self):
        return min(m.arrival for m in self.metrics)

    @property
    def cpu_utilization(self):
        span = self.total_time - self.first_arrival
        busy = sum(e - s for p, s, e in self.timeline if p != IDLE)
        return 100.0 * busy / span if span else 100.0

    @property
    def throughput(self):
        span = self.total_time - self.first_arrival
        return len(self.metrics) / span if span else 0.0

    @property
    def context_switches(self):
        runs = [p for p, _, _ in self.timeline if p != IDLE]
        return sum(1 for a, b in zip(runs, runs[1:]) if a != b)


# ---- helpers --------------------------------------------------------------
def _add_slice(timeline, pid, start, end):
    """Append a slice, merging with the previous one if same pid and contiguous."""
    if end <= start:
        return
    if timeline and timeline[-1][0] == pid and timeline[-1][2] == start:
        timeline[-1] = (pid, timeline[-1][1], end)
    else:
        timeline.append((pid, start, end))


def _build_result(name, processes, timeline):
    completion, first_run = {}, {}
    for pid, s, e in timeline:
        if pid == IDLE:
            continue
        first_run.setdefault(pid, s)
        completion[pid] = e
    metrics = []
    for p in processes:
        ct = completion[p.pid]
        tat = ct - p.arrival
        metrics.append(ProcessMetrics(
            pid=p.pid, arrival=p.arrival, burst=p.burst, priority=p.priority,
            completion=ct, turnaround=tat, waiting=tat - p.burst,
            response=first_run[p.pid] - p.arrival,
        ))
    return Result(name, timeline, metrics)


def _order(processes):
    return sorted(enumerate(processes), key=lambda ip: (ip[1].arrival, ip[0]))


# ---- non-preemptive -------------------------------------------------------
def _non_preemptive(name, processes, key):
    """Generic non-preemptive scheduler: among arrived jobs pick min(key)."""
    pending = _order(processes)
    time, timeline = 0, []
    while pending:
        ready = [ip for ip in pending if ip[1].arrival <= time]
        if not ready:
            nxt = pending[0][1].arrival
            _add_slice(timeline, IDLE, time, nxt)
            time = nxt
            continue
        chosen = min(ready, key=lambda ip: (key(ip[1]), ip[1].arrival, ip[0]))
        pending.remove(chosen)
        p = chosen[1]
        _add_slice(timeline, p.pid, time, time + p.burst)
        time += p.burst
    return _build_result(name, processes, timeline)


def fcfs(processes):
    return _non_preemptive("FCFS", processes, key=lambda p: 0)


def sjf(processes):
    return _non_preemptive("SJF", processes, key=lambda p: p.burst)


def priority_np(processes):
    return _non_preemptive("Priority", processes, key=lambda p: p.priority)


# ---- preemptive (unit-time simulation) ------------------------------------
def _preemptive(name, processes, key):
    """Each time unit, run the arrived job with min(key(process, remaining))."""
    order = {p.pid: i for i, p in enumerate(processes)}
    remaining = {p.pid: p.burst for p in processes}
    time, timeline, done = 0, [], 0
    while done < len(processes):
        ready = [p for p in processes if p.arrival <= time and remaining[p.pid] > 0]
        if not ready:
            nxt = min(p.arrival for p in processes if remaining[p.pid] > 0)
            _add_slice(timeline, IDLE, time, nxt)
            time = nxt
            continue
        p = min(ready, key=lambda q: (key(q, remaining[q.pid]), q.arrival, order[q.pid]))
        _add_slice(timeline, p.pid, time, time + 1)
        remaining[p.pid] -= 1
        time += 1
        if remaining[p.pid] == 0:
            done += 1
    return _build_result(name, processes, timeline)


def srtf(processes):
    return _preemptive("SRTF", processes, key=lambda p, rem: rem)


def priority_p(processes):
    return _preemptive("Priority-P", processes, key=lambda p, rem: p.priority)


# ---- round robin ----------------------------------------------------------
def round_robin(processes, quantum=2):
    """Round Robin. Convention: a process arriving at the same instant a
    quantum expires is queued BEFORE the preempted process."""
    if quantum <= 0:
        raise ValueError("Time quantum must be a positive integer.")
    pending = deque(ip[1] for ip in _order(processes))
    remaining = {p.pid: p.burst for p in processes}
    queue, time, timeline = deque(), 0, []

    def admit(upto):
        while pending and pending[0].arrival <= upto:
            queue.append(pending.popleft())

    admit(time)
    while queue or pending:
        if not queue:
            nxt = pending[0].arrival
            _add_slice(timeline, IDLE, time, nxt)
            time = nxt
            admit(time)
            continue
        p = queue.popleft()
        run = min(quantum, remaining[p.pid])
        _add_slice(timeline, p.pid, time, time + run)
        time += run
        remaining[p.pid] -= run
        admit(time)
        if remaining[p.pid] > 0:
            queue.append(p)
    return _build_result(f"RR (q={quantum})", processes, timeline)


ALGORITHMS = {
    "fcfs": fcfs,
    "sjf": sjf,
    "srtf": srtf,
    "priority": priority_np,
    "priority-p": priority_p,
    "rr": round_robin,
}


def run_all(processes, quantum=2):
    out = []
    for name, fn in ALGORITHMS.items():
        out.append(fn(processes, quantum) if name == "rr" else fn(processes))
    return out
