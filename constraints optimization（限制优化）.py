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
# 5. Constraint Optimisation (OR-Tools)
# ==========================================

# Create model
model = cp_model.CpModel()

# Create decision variables
x = {}

for task in tasks:
    for robot in robots:

        x[task, robot] = model.new_bool_var(
            f"x_{task}_{robot}"
        )

# Constraint 1:
# Each task must be assigned to exactly one robot

for task in tasks:

    model.add(
        sum(x[task, robot] for robot in robots) == 1
    )

# Create makespan variable

upper_bound = 0

for task in tasks:
    upper_bound += max(processing_time[task].values())

makespan = model.new_int_var(
    0, upper_bound, "makespan"
)

# Constraint 2:
# Each robot's workload must not exceed makespan

for robot in robots:

    workload = sum(
        processing_time[task][robot] * x[task, robot]
        for task in tasks
    )

    model.add(workload <= makespan)

# Objective function

model.minimize(makespan)

# Solve the optimisation model

solver = cp_model.CpSolver()

status = solver.solve(model)

print("\n===== Constraint Optimisation =====")

if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):

    assignment = {}
    total_time = {}

    for robot in robots:
        total_time[robot] = 0

    for task in tasks:
        for robot in robots:

            if solver.value(x[task, robot]) == 1:

                assignment[task] = robot

                total_time[robot] += processing_time[task][robot]

    final_makespan = max(total_time.values())

    results["Constraint Optimisation"] = final_makespan

    print("Assignment:", assignment)
    print("Workload:", total_time)
    print("Makespan:", final_makespan)
    print("Status:", solver.status_name(status))

else:
    print("No solution found")
