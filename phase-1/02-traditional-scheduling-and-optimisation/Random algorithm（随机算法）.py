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
# 1. Random Assignment
# ==========================================

assignment = {}
total_time = {}

for robot in robots:
    total_time[robot] = 0

for task in tasks:

    robot = random.choice(robots)

    assignment[task] = robot

    total_time[robot] += processing_time[task][robot]

makespan = max(total_time.values())

results["Random"] = makespan

print("\n===== Random Assignment =====")
print("Assignment:", assignment)
print("Workload:", total_time)
print("Makespan:", makespan)

