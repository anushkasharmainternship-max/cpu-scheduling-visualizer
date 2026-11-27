# CPU Scheduling Visualizer & Performance Analyzer

Operating Systems Capstone Project. B.Tech CSE (Cyber Security).

## Problem statement
A CPU scheduler decides which ready process gets the CPU next. Different algorithms trade off
waiting time, response time and fairness. This tool takes a set of processes, simulates six
scheduling algorithms on them, draws the Gantt charts, calculates the performance metrics and
compares the algorithms. It then gives a recommendation that is based only on the calculated values.

## OS concepts involved
Process scheduling, the ready queue, preemptive vs non-preemptive scheduling, time quantum,
context switching, CPU idle time, starvation.

## Algorithms implemented
| Key | Algorithm | Type |
|---|---|---|
| `fcfs` | First Come First Serve | Non-preemptive |
| `sjf` | Shortest Job First | Non-preemptive |
| `srtf` | Shortest Remaining Time First (preemptive SJF) | Preemptive |
| `priority` | Priority (lower number = higher priority) | Non-preemptive |
| `priority-p` | Priority | Preemptive |
| `rr` | Round Robin (user-defined quantum) | Preemptive |

## Metrics
- **CT** Completion Time
- **TAT** Turnaround Time = CT − AT
- **WT** Waiting Time = TAT − BT
- **RT** Response Time = first CPU start − AT
- Averages of WT, TAT and RT
- CPU utilization = busy time / (last completion − first arrival)
- Throughput = processes / (last completion − first arrival)
- Number of context switches

## Project structure
```
cpu-scheduling-visualizer/
├── main.py                 # CLI entry point
├── scheduler/
│   ├── algorithms.py       # the six algorithms + metric calculation
│   ├── io_utils.py         # input reading & validation
│   └── report.py           # text Gantt/table, PNG Gantt + comparison graph, recommendation
├── samples/                # sample CSV inputs (normal, idle gap, invalid)
├── tests/test_scheduler.py # 22 pytest cases
└── output/                 # generated charts
```

## Setup and run
```bash
pip install -r requirements.txt

python main.py                                  # enter processes interactively
python main.py -f samples/sample1.csv           # from a CSV file
python main.py -f samples/sample1.csv -q 4      # Round Robin quantum = 4
python main.py -f samples/sample1.csv -a fcfs sjf rr   # selected algorithms only
python -m pytest -v                             # run the tests
```
CSV format: `pid,arrival,burst,priority` (header row optional, priority optional).

## Algorithm (pseudocode)
**Non-preemptive (FCFS / SJF / Priority)**
```
time = 0
while processes remain:
    ready = processes with arrival <= time
    if ready is empty: record IDLE until next arrival; jump time
    pick from ready by key (arrival for FCFS, burst for SJF, priority for Priority)
    run it to completion; time += burst
```
**Preemptive (SRTF / Priority-P)**: the same loop, but it runs one time unit at a time and re-picks every unit.
**Round Robin**
```
queue = arrived processes
while queue or pending:
    p = queue.pop_front()
    run p for min(quantum, remaining)
    add newly arrived processes to queue
    if p not finished: queue.push_back(p)
```
Tie-break everywhere: earlier arrival first, then input order. In RR, a process that arrives at the
same moment a quantum ends goes into the queue **before** the preempted process.

## Sample output (samples/sample1.csv)
| Algorithm | Avg WT | Avg TAT | Avg RT | Switches |
|---|---|---|---|---|
| FCFS | 8.75 | 15.25 | 8.75 | 3 |
| SJF | 7.75 | 14.25 | 7.75 | 3 |
| SRTF | **6.50** | **13.00** | 4.25 | 4 |
| Priority | 7.75 | 14.25 | 7.75 | 3 |
| Priority-P | 6.50 | 13.00 | 4.25 | 4 |
| RR (q=2) | 12.75 | 19.25 | **2.00** | 12 |

SRTF gives the lowest waiting time. Round Robin gives the best response time but needs many more
context switches.

![Gantt charts](output/gantt_charts.png)
![Comparison](output/comparison.png)

## Testing
22 automated tests (`tests/test_scheduler.py`):
- **Normal cases**: standard textbook problem verified against hand-calculated values for every algorithm;
  the identities TAT = CT − AT and WT = TAT − BT are checked for all algorithms.
- **Boundary cases**: single process; CPU idle gap; first arrival after time 0; all processes
  arriving together; quantum = 1; quantum larger than every burst (RR becomes FCFS).
- **Invalid input**: negative arrival, zero burst, non-numeric values, duplicate PID,
  empty PID, reserved PID "IDLE", missing columns, empty input, quantum ≤ 0.

## Limitations
- Single CPU only; no I/O bursts.
- Integer time units only.
- Preemptive algorithms are simulated one time unit at a time, so they get slower for very large bursts.
- Context-switch overhead is counted but not added to the time.

## Future enhancements
- Multilevel Queue / Multilevel Feedback Queue scheduling
- Aging, to show how starvation in Priority scheduling can be fixed
- GUI (Tkinter / Streamlit) with an animated Gantt chart
- Context-switch overhead as an input parameter
- Multiprocessor scheduling

## Team
| Member | Role |
|---|---|
| _Name 1_ | Algorithms (`algorithms.py`) |
| _Name 2_ | Input validation & testing (`io_utils.py`, `tests/`) |
| _Name 3_ | Visualization & report (`report.py`, README) |
