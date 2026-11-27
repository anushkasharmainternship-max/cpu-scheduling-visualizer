# Summary: Textbook dataset (Silberschatz examples)

## CPU scheduling
```
Algorithm        Avg WT  Avg TAT   Avg RT   CPU %  Switches
-----------------------------------------------------------
FCFS               8.75    15.25     8.75   100.0         3
SJF                7.75    14.25     7.75   100.0         3
SRTF               6.50    13.00     4.25   100.0         4
Priority           7.75    14.25     7.75   100.0         3
Priority-P         6.50    13.00     4.25   100.0         4
RR (q=2)          12.75    19.25     2.00   100.0        12
```
- Lowest average waiting time: SRTF (6.50).
- Lowest average response time: RR (q=2) (2.00).
- Most context switches: RR (q=2) (12).
- Longest single wait: P4 waits 18 units under FCFS (starvation risk).

## Memory management
```
Algorithm   Faults  Hit ratio
FIFO            15     25.00%
LRU             12     40.00%
Optimal          9     55.00%

Allocation   Placed   Used %  Ext. frag
First Fit      3/4      43.6        959
Best Fit       4/4      68.6          0
Worst Fit      3/4      43.6        959
```
- Fewest page faults: Optimal (9); among practical algorithms LRU (12).
- Best allocation: Best Fit placed 4/4 processes (68.6% memory used).
- First Fit: external fragmentation - 959 units free in total but largest hole is only 300.
- Worst Fit: external fragmentation - 959 units free in total but largest hole is only 300.

## Deadlock
- The state is safe; safe sequence P1 -> P3 -> P4 -> P0 -> P2.
- Detection found no deadlock with the current requests.

## Storage (disk scheduling)
```
Algorithm   Movement
FCFS             640
SSTF             236
SCAN             331
C-SCAN           382
LOOK             299
C-LOOK           322
```
- Least head movement: SSTF (236 cylinders), 63% less than FCFS (640).
