# Project Report: Smart Classroom Resource Allocation System
Operating Systems Lab, Bahria University Karachi Campus

## Objective
Four classes (threads) compete for 2 classrooms, 1 projector, 1 microphone and
2 attendance devices. Each class needs one of each.

## Design
The GUI only reads backend state. Worker threads send log lines through a queued
Qt signal. Resource allocation and CPU scheduling are separate simulations.

## OS concepts
* **Multithreading:** one thread per class.
* **Semaphores:** one per resource type, counting free units.
* **Mutex and critical sections:** one lock guards availability and ownership.
  It is never held while waiting for a semaphore.
* **FIFO and starvation:** only the front of the queue may acquire. Nobody can
  overtake, and each lecture is finite.
* **Deadlock prevention:** everyone acquires in the same order, so no circular wait.
* **Deadlock demo:** opposite lock order, wait-for cycle detection, victim abort.
* **FCFS / Round Robin:** TAT = completion - arrival; WT = TAT - burst.

## Results (sample P1(0,5) P2(1,3) P3(2,8) P4(3,6))
| Algorithm | Average waiting | Average turnaround |
|---|---|---|
| FCFS | 5.75 | 11.25 |
| Round Robin, q=2 | 9.75 | 15.25 |

## Limitations
* Head-of-line blocking is the price of strict FIFO.
* Only one projector, so lectures run one at a time.
* Waiting and turnaround times on the dashboard include any paused time.

## Demonstration order
1. Dashboard: Start; point out C2 holding a classroom while blocked on the
   projector, and the queue. Pause, Resume, then show final statistics.
2. FCFS and Round Robin: run both on the same table and compare.
3. Deadlock demo: run unsafe, then safe.
