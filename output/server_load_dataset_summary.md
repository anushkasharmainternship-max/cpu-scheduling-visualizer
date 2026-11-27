# Summary: Server load dataset (mixed short and long jobs, CPU idle gap, deadlock)

## CPU scheduling
```
Algorithm        Avg WT  Avg TAT   Avg RT   CPU %  Switches
-----------------------------------------------------------
FCFS               9.33    15.50     9.33    88.1         5
SJF                3.50     9.67     3.50    88.1         5
SRTF               3.50     9.67     3.50    88.1         5
Priority           7.00    13.17     7.00    88.1         5
Priority-P         8.67    14.83     6.67    88.1         6
RR (q=3)           6.50    12.67     2.83    88.1        11
```
- Lowest average waiting time: SJF (3.50).
- Lowest average response time: RR (q=3) (2.83).
- Most context switches: RR (q=3) (11).
- Longest single wait: WEB3 waits 27 units under FCFS (starvation risk).

## Memory management
```
Algorithm   Faults  Hit ratio
FIFO             9     25.00%
LRU             10     16.67%
Optimal          7     41.67%

Allocation   Placed   Used %  Ext. frag
First Fit      5/6      74.7        460
Best Fit       6/6      87.9          0
Worst Fit      4/6      39.6       1100
```
- Fewest page faults: Optimal (7); among practical algorithms FIFO (9).
- Best allocation: Best Fit placed 6/6 processes (87.9% memory used).
- First Fit: external fragmentation - 460 units free in total but largest hole is only 160.
- Worst Fit: external fragmentation - 1100 units free in total but largest hole is only 290.
- FIFO shows Belady's anomaly: more frames gave more faults at 4 frames.

## Deadlock
- The state is unsafe; P0, P1, P2, P3, P4 cannot be guaranteed to finish.
- Detection found a deadlock among P1, P2, P3, P4; aborting P2 resolves it.

## Storage (disk scheduling)
```
Algorithm   Movement
FCFS             510
SSTF             204
SCAN             226
C-SCAN           388
LOOK             204
C-LOOK           320
```
- Least head movement: SSTF (204 cylinders), 60% less than FCFS (510).
