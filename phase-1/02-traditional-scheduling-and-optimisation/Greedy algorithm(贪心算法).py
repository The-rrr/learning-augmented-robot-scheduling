import random
from itertools import product
from ortools.sat.python import cp_model

# ==========================================
# 0. Input data
# ==========================================

tasks = ["A", "B", "C", "D"]
robots = ["R1", "R2"]

processing_time = {
    "A": {"R1": 2, "R2": 3},
    "B": {"R1": 3, "R2": 9},
    "C": {"R1": 4, "R2": 8},
    "D": {"R1": 8, "R2": 2}
}

random.seed(42)

results = {}
# ==========================================
# 3. Greedy Assignment
# ==========================================

assignment = {}
total_time = {}

for robot in robots:
    total_time[robot] = 0

for task in tasks:

    best_robot = None
    best_completion_time = float("inf")

    for robot in robots:

        completion_time = (
            total_time[robot]
            + processing_time[task][robot]
        )

        if completion_time < best_completion_time:

            best_completion_time = completion_time
            best_robot = robot

    assignment[task] = best_robot

    total_time[best_robot] += processing_time[task][best_robot]

makespan = max(total_time.values())

results["Greedy"] = makespan

print("\n===== Greedy Assignment =====")
print("Assignment:", assignment)
print("Workload:", total_time)
print("Makespan:", makespan)