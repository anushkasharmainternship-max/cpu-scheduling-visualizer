"""Analysis & reporting: text traces, comparison tables, charts and the
auto-generated summary report for every module."""
import os
import re

from . import deadlock, disk, memory, scheduling
from .scheduling import IDLE


# ============================================================== CPU traces
def cpu_gantt_text(r):
    bar, ticks = "|", "0"
    if r.timeline and r.timeline[0][1] != 0:
        ticks = str(r.timeline[0][1])
    for pid, s, e in r.timeline:
        label = "--" if pid == IDLE else pid
        width = max(len(label) + 2, (e - s) * 2)
        bar += label.center(width) + "|"
        ticks += str(e).rjust(width + 1)
    return bar + "\n" + ticks


def cpu_table(r):
    head = f"{'PID':<6}{'AT':>5}{'BT':>5}{'PR':>5}{'CT':>6}{'TAT':>6}{'WT':>6}{'RT':>6}"
    lines = [head, "-" * len(head)]
    for m in r.metrics:
        lines.append(f"{m.pid:<6}{m.arrival:>5}{m.burst:>5}{m.priority:>5}"
                     f"{m.completion:>6}{m.turnaround:>6}{m.waiting:>6}{m.response:>6}")
    lines += ["-" * len(head),
              f"Avg WT = {r.avg_waiting:.2f}   Avg TAT = {r.avg_turnaround:.2f}   Avg RT = {r.avg_response:.2f}",
              f"CPU utilization = {r.cpu_utilization:.1f}%   Throughput = {r.throughput:.3f} proc/unit   "
              f"Context switches = {r.context_switches}"]
    return "\n".join(lines)


def cpu_comparison(results):
    head = f"{'Algorithm':<14}{'Avg WT':>9}{'Avg TAT':>9}{'Avg RT':>9}{'CPU %':>8}{'Switches':>10}"
    lines = [head, "-" * len(head)]
    for r in results:
        lines.append(f"{r.algorithm:<14}{r.avg_waiting:>9.2f}{r.avg_turnaround:>9.2f}"
                     f"{r.avg_response:>9.2f}{r.cpu_utilization:>8.1f}{r.context_switches:>10}")
    return "\n".join(lines)


def cpu_observations(results):
    wt = min(results, key=lambda r: r.avg_waiting)
    rt = min(results, key=lambda r: r.avg_response)
    sw = max(results, key=lambda r: r.context_switches)
    worst = max(results, key=lambda r: max(m.waiting for m in r.metrics))
    victim = max(worst.metrics, key=lambda m: m.waiting)
    return [f"Lowest average waiting time: {wt.algorithm} ({wt.avg_waiting:.2f}).",
            f"Lowest average response time: {rt.algorithm} ({rt.avg_response:.2f}).",
            f"Most context switches: {sw.algorithm} ({sw.context_switches}).",
            f"Longest single wait: {victim.pid} waits {victim.waiting} units under {worst.algorithm} (starvation risk)."]


def cpu_trace(results):
    out = []
    for r in results:
        out += ["=" * 70, f" CPU SCHEDULING - {r.algorithm}", "=" * 70, cpu_gantt_text(r), "", cpu_table(r), ""]
    out += ["=" * 70, " CPU SCHEDULING - COMPARISON", "=" * 70, cpu_comparison(results), ""]
    out += ["Observations:"] + [f"- {o}" for o in cpu_observations(results)]
    return "\n".join(out)


# =========================================================== memory traces
def page_trace(res):
    lines = [f"{res.algorithm} with {res.n_frames} frames",
             f"{'Ref':>4} | " + " ".join(f"F{i + 1:<2}" for i in range(res.n_frames)) + " | Result   | Replaced"]
    for s in res.steps:
        cells = " ".join(f"{('-' if f is None else f):<3}" for f in s.frames)
        lines.append(f"{s.page:>4} | {cells} | {'HIT' if s.hit else 'FAULT':<8} | "
                     f"{'' if s.replaced is None else s.replaced}")
    lines.append(f"Faults = {res.faults}  Hits = {res.hits}  Fault ratio = {res.fault_ratio:.2%}  "
                 f"Hit ratio = {res.hit_ratio:.2%}")
    return "\n".join(lines)


def alloc_trace(res):
    lines = [f"{res.algorithm}", f"{'Process':<9}{'Size':>6}  Block"]
    for i, (sz, b) in enumerate(zip(res.sizes, res.placement)):
        where = f"Block {b + 1} ({res.blocks[b]})" if b is not None else "NOT ALLOCATED (must wait)"
        lines.append(f"{'P' + str(i + 1):<9}{sz:>6}  {where}")
    lines.append(f"Remaining holes: {res.holes}")
    lines.append(f"Memory used = {res.used} of {sum(res.blocks)} ({res.utilization:.1f}%)   "
                 f"Largest hole = {res.largest_hole}   External fragmentation = {res.external_fragmentation}")
    return "\n".join(lines)


def memory_trace(refs, n_frames, blocks, sizes):
    pages = [fn(refs, n_frames) for fn in memory.PAGE_ALGORITHMS.values()]
    allocs = [fn(blocks, sizes) for fn in memory.ALLOC_ALGORITHMS.values()]
    curve = memory.faults_by_frames(refs, max(n_frames + 2, len(set(refs))))
    out = ["=" * 70, " MEMORY - PAGE REPLACEMENT", "=" * 70, f"Reference string: {' '.join(map(str, refs))}", ""]
    for p in pages:
        out += [page_trace(p), ""]
    out += ["Page faults by number of frames:",
            f"{'Frames':<10}" + "".join(f"{k:>5}" for k in range(1, len(curve['fifo']) + 1))]
    for name, vals in curve.items():
        out.append(f"{name.upper():<10}" + "".join(f"{v:>5}" for v in vals))
    bel = memory.belady_anomaly(curve["fifo"])
    out.append(f"Belady's anomaly (FIFO): {'yes, at ' + ', '.join(map(str, bel)) + ' frames' if bel else 'not observed'}")
    out += ["", "=" * 70, " MEMORY - CONTIGUOUS ALLOCATION", "=" * 70,
            f"Blocks: {blocks}   Process sizes: {sizes}", ""]
    for a in allocs:
        out += [alloc_trace(a), ""]
    best_p = min(pages, key=lambda p: p.faults)
    fifo_lru = [p for p in pages if p.algorithm != "Optimal"]
    best_real = min(fifo_lru, key=lambda p: p.faults)
    best_a = max(allocs, key=lambda a: (len(a.allocated), a.utilization))
    obs = [f"Fewest page faults: {best_p.algorithm} ({best_p.faults}); among practical algorithms "
           f"{best_real.algorithm} ({best_real.faults}).",
           f"Best allocation: {best_a.algorithm} placed {len(best_a.allocated)}/{len(sizes)} processes "
           f"({best_a.utilization:.1f}% memory used)."]
    for a in allocs:
        if a.external_fragmentation:
            obs.append(f"{a.algorithm}: external fragmentation - {a.free_total} units free in total but "
                       f"largest hole is only {a.largest_hole}.")
    if bel:
        obs.append(f"FIFO shows Belady's anomaly: more frames gave more faults at {', '.join(map(str, bel))} frames.")
    out += ["Observations:"] + [f"- {o}" for o in obs]
    return "\n".join(out), pages, allocs, curve, obs


# ========================================================= deadlock traces
def _vec(v):
    return "(" + ", ".join(map(str, v)) + ")"


def deadlock_trace(state):
    av, mx, al = state["available"], state["max"], state["allocation"]
    need = deadlock.need_matrix(mx, al)
    out = ["=" * 70, " DEADLOCK - BANKER'S ALGORITHM", "=" * 70,
           f"Available: {_vec(av)}", f"{'Proc':<6}{'Allocation':<16}{'Max':<16}{'Need':<16}"]
    for i in range(len(mx)):
        out.append(f"{'P' + str(i):<6}{_vec(al[i]):<16}{_vec(mx[i]):<16}{_vec(need[i]):<16}")
    s = deadlock.safety(av, mx, al)
    out += ["", "Safety algorithm trace:"]
    for pid, before, dem, after in s.trace:
        out.append(f"  Need P{pid} {_vec(dem)} <= Work {_vec(before)} -> P{pid} finishes, Work = {_vec(after)}")
    obs = []
    if s.safe:
        seq = " -> ".join(f"P{i}" for i in s.sequence)
        out.append(f"Result: SAFE state. Safe sequence: {seq}")
        obs.append(f"The state is safe; safe sequence {seq}.")
    else:
        stuck = ", ".join(f"P{i}" for i in s.blocked)
        out.append(f"Result: UNSAFE state. These processes can never be guaranteed to finish: {stuck}")
        obs.append(f"The state is unsafe; {stuck} cannot be guaranteed to finish.")
    if "request" in state:
        rq = state["request"]
        d = deadlock.detect(av, al, rq)
        out += ["", "Deadlock detection (current requests):",
                f"{'Proc':<6}{'Allocation':<16}{'Request':<16}"]
        for i in range(len(al)):
            out.append(f"{'P' + str(i):<6}{_vec(al[i]):<16}{_vec(rq[i]):<16}")
        if d.safe:
            out.append("Result: NO deadlock. Completion order: " + " -> ".join(f"P{i}" for i in d.sequence))
            obs.append("Detection found no deadlock with the current requests.")
        else:
            stuck = ", ".join(f"P{i}" for i in d.blocked)
            aborted, after = deadlock.recover(av, al, rq)
            out.append(f"Result: DEADLOCK among {stuck}")
            out.append("Recovery (terminate the deadlocked process holding the most resources): abort "
                       + ", ".join(f"P{i}" for i in aborted)
                       + " -> remaining processes finish: "
                       + " -> ".join(f"P{i}" for i in after.sequence if i not in aborted))
            obs.append(f"Detection found a deadlock among {stuck}; aborting "
                       f"{', '.join(f'P{i}' for i in aborted)} resolves it.")
    out += ["", "Observations:"] + [f"- {o}" for o in obs]
    return "\n".join(out), s, obs


# ============================================================= disk traces
def disk_trace(reqs, head, size, direction):
    results = disk.run_all(reqs, head, size, direction)
    out = ["=" * 70, " STORAGE - DISK SCHEDULING", "=" * 70,
           f"Requests: {reqs}   Head: {head}   Disk size: {size} cylinders   Direction: {direction}", ""]
    for r in results:
        out.append(f"{r.algorithm:<7} path: {' -> '.join(map(str, r.path))}")
        out.append(f"{'':<7} total head movement = {r.total_movement}, "
                   f"average seek = {r.average_seek(len(reqs)):.2f} cylinders/request")
    out += ["", f"{'Algorithm':<10}{'Total movement':>16}{'Avg seek':>10}", "-" * 36]
    for r in sorted(results, key=lambda r: r.total_movement):
        out.append(f"{r.algorithm:<10}{r.total_movement:>16}{r.average_seek(len(reqs)):>10.2f}")
    best = min(results, key=lambda r: r.total_movement)
    worst = max(results, key=lambda r: r.total_movement)
    obs = [f"Least head movement: {best.algorithm} ({best.total_movement} cylinders), "
           f"{100 * (1 - best.total_movement / worst.total_movement):.0f}% less than {worst.algorithm} "
           f"({worst.total_movement})."]
    out += ["", "Observations:"] + [f"- {o}" for o in obs]
    return "\n".join(out), results, obs


# ================================================================== charts
def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def chart_cpu_gantt(results, path):
    plt = _plt()
    pids = sorted({p for r in results for p, _, _ in r.timeline if p != IDLE})
    cmap = plt.get_cmap("tab20")
    colors = {pid: cmap(i % 20) for i, pid in enumerate(pids)}
    fig, axes = plt.subplots(len(results), 1, figsize=(12, 1.3 * len(results) + 1), squeeze=False)
    end = max(r.total_time for r in results)
    for ax, r in zip(axes[:, 0], results):
        for pid, s, e in r.timeline:
            ax.barh(0, e - s, left=s, height=0.6, edgecolor="black",
                    color="#dddddd" if pid == IDLE else colors[pid], hatch="//" if pid == IDLE else None)
            if e - s >= 1:
                ax.text((s + e) / 2, 0, "idle" if pid == IDLE else pid, ha="center", va="center", fontsize=7)
        ax.set_yticks([0])
        ax.set_yticklabels([r.algorithm])
        ax.set_xlim(0, end)
        ax.set_xticks(range(0, end + 1, max(1, end // 25)))
        ax.grid(axis="x", linestyle=":", alpha=0.5)
    axes[-1, 0].set_xlabel("Time (units)")
    fig.suptitle("CPU scheduling - Gantt charts")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def _grouped_bars(path, title, ylabel, names, series):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(10, 4.8))
    w = 0.8 / len(series)
    for i, (label, vals) in enumerate(series):
        bars = ax.bar([x + (i - (len(series) - 1) / 2) * w for x in range(len(names))], vals, w, label=label)
        ax.bar_label(bars, fmt="%.2f" if any(isinstance(v, float) and v % 1 for v in vals) else "%d", fontsize=7)
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(names)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    if len(series) > 1:
        ax.legend()
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def chart_cpu_comparison(results, path):
    _grouped_bars(path, "CPU scheduling - average times (lower is better)", "Time units",
                  [r.algorithm for r in results],
                  [("Avg waiting", [r.avg_waiting for r in results]),
                   ("Avg turnaround", [r.avg_turnaround for r in results]),
                   ("Avg response", [r.avg_response for r in results])])


def chart_page_faults(curve, n_frames, path):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(9, 4.5))
    xs = list(range(1, len(curve["fifo"]) + 1))
    for name, marker in (("fifo", "o"), ("lru", "s"), ("optimal", "^")):
        ax.plot(xs, curve[name], marker=marker, label=name.upper() if name != "optimal" else "Optimal")
    ax.axvline(n_frames, color="grey", linestyle="--", linewidth=1)
    ax.text(n_frames + 0.05, max(curve["fifo"]), f" dataset uses {n_frames} frames", fontsize=8, va="top")
    ax.set_xlabel("Number of frames")
    ax.set_ylabel("Page faults")
    ax.set_title("Page replacement - faults vs frames (thrashing at few frames)")
    ax.set_xticks(xs)
    ax.legend()
    ax.grid(linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def chart_allocation(allocs, path):
    _grouped_bars(path, "Memory allocation - memory used (%)", "Percent of total memory",
                  [f"{a.algorithm}\n({len(a.allocated)}/{len(a.sizes)} placed)" for a in allocs],
                  [("Memory used %", [round(a.utilization, 1) for a in allocs])])


def chart_disk(results, size, path):
    plt = _plt()
    n = len(results)
    cols = 3
    rows = (n + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(12, 3.3 * rows), squeeze=False)
    for ax, r in zip(axes.flat, results):
        ax.plot(r.path, range(len(r.path)), marker="o", markersize=3)
        ax.invert_yaxis()
        ax.set_xlim(0, size - 1)
        ax.set_title(f"{r.algorithm}: {r.total_movement} cylinders", fontsize=10)
        ax.set_xlabel("Cylinder", fontsize=8)
        ax.set_yticks([])
        ax.grid(axis="x", linestyle=":", alpha=0.5)
    for ax in list(axes.flat)[n:]:
        ax.axis("off")
    fig.suptitle("Disk scheduling - head movement (time runs downward)")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def chart_disk_comparison(results, path):
    _grouped_bars(path, "Disk scheduling - total head movement (lower is better)", "Cylinders",
                  [r.algorithm for r in results], [("Total movement", [r.total_movement for r in results])])


# ===================================================== full integrated run
def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:40] or "dataset"


def run_full(workload, out_dir, charts=True):
    """Run every module on one dataset; write traces, charts and a summary report."""
    tag = slug(workload["name"].split("(")[0])
    tdir = os.path.join(out_dir, "traces")
    cdir = os.path.join(out_dir, "charts")
    os.makedirs(tdir, exist_ok=True)
    os.makedirs(cdir, exist_ok=True)

    cpu_results = scheduling.run_all(workload["processes"], workload["quantum"])
    cpu_text = cpu_trace(cpu_results)
    mem_text, pages, allocs, curve, mem_obs = memory_trace(workload["reference_string"], workload["frames"],
                                                           workload["blocks"], workload["requests"])
    dl_text, _, dl_obs = deadlock_trace(workload["bankers"])
    dk_text, dk_results, dk_obs = disk_trace(workload["disk_requests"], workload["head"],
                                            workload["disk_size"], workload["direction"])

    files = {}
    for name, text in (("cpu", cpu_text), ("memory", mem_text), ("deadlock", dl_text), ("disk", dk_text)):
        p = os.path.join(tdir, f"{tag}_{name}.txt")
        with open(p, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        files[f"trace_{name}"] = p

    if charts:
        for key, fn, args in (("cpu_gantt", chart_cpu_gantt, (cpu_results,)),
                              ("cpu_comparison", chart_cpu_comparison, (cpu_results,)),
                              ("page_faults", chart_page_faults, (curve, workload["frames"])),
                              ("allocation", chart_allocation, (allocs,)),
                              ("disk_movement", chart_disk, (dk_results, workload["disk_size"])),
                              ("disk_comparison", chart_disk_comparison, (dk_results,))):
            p = os.path.join(cdir, f"{tag}_{key}.png")
            fn(*args, p)
            files[f"chart_{key}"] = p

    summary = {
        "dataset": workload["name"],
        "cpu": cpu_observations(cpu_results),
        "memory": mem_obs,
        "deadlock": dl_obs,
        "disk": dk_obs,
    }
    md = [f"# Summary: {workload['name']}", ""]
    md += ["## CPU scheduling", "```", cpu_comparison(cpu_results), "```"] + [f"- {o}" for o in summary["cpu"]]
    md += ["", "## Memory management", "```",
           f"{'Algorithm':<10}{'Faults':>8}{'Hit ratio':>11}"]
    md += [f"{p.algorithm:<10}{p.faults:>8}{p.hit_ratio:>11.2%}" for p in pages]
    md += ["", f"{'Allocation':<11}{'Placed':>8}{'Used %':>9}{'Ext. frag':>11}"]
    md += [f"{a.algorithm:<11}{len(a.allocated):>5}/{len(a.sizes):<2}{a.utilization:>9.1f}{a.external_fragmentation:>11}"
           for a in allocs]
    md += ["```"] + [f"- {o}" for o in mem_obs]
    md += ["", "## Deadlock"] + [f"- {o}" for o in dl_obs]
    md += ["", "## Storage (disk scheduling)", "```", f"{'Algorithm':<10}{'Movement':>10}"]
    md += [f"{r.algorithm:<10}{r.total_movement:>10}" for r in dk_results] + ["```"] + [f"- {o}" for o in dk_obs]
    p = os.path.join(out_dir, f"{tag}_summary.md")
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    files["summary"] = p
    return summary, files
