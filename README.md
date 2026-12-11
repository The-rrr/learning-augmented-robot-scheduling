# Multi-Robot Task Scheduling

Does assigning each warehouse task to its fastest robot also finish the whole workload fastest? This Python project starts with two robots and four simulated tasks. It uses an exhaustive solver to check the simple assignment rule and includes a separate comparison of five methods on a shared processing-time table.

## 1. Choose an introductory script

| File | What it does |
| --- | --- |
| [基础任务分配程序.py](%E5%9F%BA%E7%A1%80%E4%BB%BB%E5%8A%A1%E5%88%86%E9%85%8D%E7%A8%8B%E5%BA%8F.py) | Assigns each task to the faster robot using a fixed duration table. This introductory fixture is separate and uses minutes. |
| [进阶任务分配程序.py](%E8%BF%9B%E9%98%B6%E4%BB%BB%E5%8A%A1%E5%88%86%E9%85%8D%E7%A8%8B%E5%BA%8F.py) | Checks robot capabilities, estimates travel time as distance divided by speed, and assigns each task to its fastest eligible robot. This fixture uses seconds. |
| [基础优化求解器.py](%E5%9F%BA%E7%A1%80%E4%BC%98%E5%8C%96%E6%B1%82%E8%A7%A3%E5%99%A8.py) | Uses the same four-task fixture as the capability-aware script. B and C have one eligible robot each; the solver tries all four assignments for A and D and keeps the schedule with the shortest makespan. |

## 2. Run the introductory scripts

Use **Python 3.12 or newer** to run the three introductory scripts. They use Python's standard library and embedded example data.

Open a script in Thonny and press **F5**, or run it from the repository directory:

```bash
python "基础任务分配程序.py"
python "进阶任务分配程序.py"
python "基础优化求解器.py"
```

## 3. Check the outputs

- **Basic assignment** reaches a makespan of 18 minutes on its own fixture.
- **Capability-aware assignment:** R1 takes A, B and D (100 s, 9 items); R2 takes C (60 s, 1 item). The makespan is **100 s** because the robots work in parallel.
- **Exhaustive solver:** prints candidate makespans of **100, 135, 105 and 180 s** and selects **100 s**, with the same assignment as the capability-aware baseline. The baseline is therefore already optimal on this particular fixture.

See the [V0.2 benchmark notes](docs/v0.2-benchmark.md) for the full enumeration and a second fixture. In that fixture, changing only D's distance to 84 m gives expected makespans of **120 s** for the baseline and **105 s** for the exhaustive optimum.

## 4. Compare five methods on the same input

The five scripts below use the same fixed processing-time table for tasks A–D and robots R1–R2. The robots work in parallel, and each robot processes its assigned tasks one at a time. The makespan is the largest sum of processing times assigned to any one robot. The values below are in example time units.

| Method | Script | Assignment rule | Makespan |
| --- | --- | --- | ---: |
| Random | [Random algorithm（随机算法）.py](Random%20algorithm%EF%BC%88%E9%9A%8F%E6%9C%BA%E7%AE%97%E6%B3%95%EF%BC%89.py) | Chooses a robot at random for each task using seed `42`. | 13 |
| Round robin | [Round Robin（轮询算法）.py](Round%20Robin%EF%BC%88%E8%BD%AE%E8%AF%A2%E7%AE%97%E6%B3%95%EF%BC%89.py) | Cycles through the robots in task order. | 11 |
| Greedy (earliest finish) | [Greedy algorithm(贪心算法).py](Greedy%20algorithm%28%E8%B4%AA%E5%BF%83%E7%AE%97%E6%B3%95%29.py) | Assigns each task to the robot with the lowest sum of current workload and task duration. | 10 |
| Exhaustive search | [Exhaustive Search（穷举算法）.py](Exhaustive%20Search%EF%BC%88%E7%A9%B7%E4%B8%BE%E7%AE%97%E6%B3%95%EF%BC%89.py) | Evaluates all 16 possible assignments and keeps one with the lowest makespan. | 7 |
| Constraint optimisation (CP-SAT) | [constraints optimization（限制优化）.py](constraints%20optimization%EF%BC%88%E9%99%90%E5%88%B6%E4%BC%98%E5%8C%96%EF%BC%89.py) | Assigns every task to exactly one robot and minimises the largest workload with OR-Tools. | 7 |

Install OR-Tools with the same Python interpreter you use to run the scripts. All five import OR-Tools, and the constraint optimisation script uses its CP-SAT solver.

```bash
python -m pip install ortools
python "Random algorithm（随机算法）.py"
python "Round Robin（轮询算法）.py"
python "Greedy algorithm(贪心算法).py"
python "Exhaustive Search（穷举算法）.py"
python "constraints optimization（限制优化）.py"
```

Tested with Python 3.12 and OR-Tools 9.15. Each script prints its task assignment, per-robot workloads and makespan. Exhaustive search and CP-SAT both reach **7** on this example. In their solution, R1 takes B and C (7 time units) and R2 takes A and D (5 time units). CP-SAT also reports its solver status.

## 5. Current scope and next steps

The examples assume all tasks are available at the start. The capability-aware fixture models one-way travel time and records item count separately from duration. The introductory exhaustive solver enumerates assignments for that fixture. The capability-aware script defines an availability flag, and applying it is a next step. The five-method example uses fixed processing times and allows either robot to take any task.

Next, apply availability filtering, report infeasible tasks, and run the **earliest-finish** baseline alongside fastest-per-task and exhaustive search on the capability-aware fixtures.
