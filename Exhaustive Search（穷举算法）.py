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
# 4. Exhaustive Search
# ==========================================

best_assignment = None
best_makespan = float("inf")
best_total_time = None

for combination in product(robots, repeat=len(tasks)):

    assignment = {}
    total_time = {}

    for robot in robots:
        total_time[robot] = 0

    for i, task in enumerate(tasks):

        robot = combination[i]

        assignment[task] = robot

        total_time[robot] += processing_time[task][robot]

    makespan = max(total_time.values())

    if makespan < best_makespan:

        best_makespan = makespan
        best_assignment = assignment.copy()
        best_total_time = total_time.copy()

results["Exhaustive Search"] = best_makespan

print("\n===== Exhaustive Search =====")
print("Assignment:", best_assignment)
print("Workload:", best_total_time)
print("Makespan:", best_makespan)

