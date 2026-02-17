from pyomo.environ import *

# Naming for output later:
naming_factory = {"f1": "Factory 1", "f2": "Factory 2", "f3": "Factory 3"}
naming_pipeline = {"pa": "Pipeline A", "pb": "Pipeline B"}


# Sets
factories = {"f1", "f2", "f3"}
pipelines = {"pa", "pb"}
periods = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}

# Parameters
co2_prod = {
    "f1": {
        1: 61,
        2: 41,
        3: 110,
        4: 123,
        5: 262,
        6: 30,
        7: 80,
        8: 36,
        9: 31,
        10: 30,
        11: 45,
        12: 20,
    },
    "f2": {
        1: 75,
        2: 76,
        3: 52,
        4: 31,
        5: 68,
        6: 84,
        7: 47,
        8: 35,
        9: 75,
        10: 65,
        11: 52,
        12: 37,
    },
    "f3": {
        1: 52,
        2: 22,
        3: 24,
        4: 27,
        5: 50,
        6: 30,
        7: 64,
        8: 75,
        9: 66,
        10: 30,
        11: 21,
        12: 20,
    },
}
capture_cost = {"f1": 10, "f2": 12, "f3": 15}
storage_cost = {"f1": 5, "f2": 6, "f3": 3}
pipeline_cost = {
    "f1": {"pa": 13, "pb": 19},
    "f2": {"pa": 15, "pb": 17},
    "f3": {"pa": 18, "pb": 15},
}

# parameters (constants)
capture_limitation = 90
storage_limitation = 40
pipeline_limitation = 45
initial_storage = 0
minimum_carbon_capture = 1700

# model
model = ConcreteModel()

# decision variables

model.carbon_capture = Var(factories, periods, domain=NonNegativeReals)

model.storage_amount = Var(factories, periods, domain=NonNegativeReals)

model.pipeline_amount = Var(factories, periods, pipelines, domain=NonNegativeReals)


# objective function (1)
def objective_function(model):
    return sum(
        model.carbon_capture[f, p] * capture_cost[f]
        + model.storage_amount[f, p] * storage_cost[f]
        + sum(model.pipeline_amount[f, p, t] * pipeline_cost[f][t] for t in pipelines)
        for f in factories
        for p in periods
    )


model.sum_of_costs = Objective(expr=objective_function, sense=minimize)


# constraints
# (2)
def min_capture_rule(model):
    return (
        sum(model.carbon_capture[f, p] for f in factories for p in periods)
        >= minimum_carbon_capture
    )


model.minimum_capture_constraint = Constraint(rule=min_capture_rule)


# (3)
def capture_limitation_rule(model, f, p):
    return model.carbon_capture[f, p] <= min(capture_limitation, co2_prod[f][p])


model.capture_limitation_constraint = Constraint(
    factories, periods, rule=capture_limitation_rule
)


# (4)
def storage_limitation_rule(model, f, p):
    return model.storage_amount[f, p] <= storage_limitation


model.storage_limitation_constraint = Constraint(
    factories, periods, rule=storage_limitation_rule
)


# (5)
def pipeline_limitation_rule(model, f, p, t):
    return model.pipeline_amount[f, p, t] <= pipeline_limitation


model.pipeline_limitation_constraint = Constraint(
    factories, periods, pipelines, rule=pipeline_limitation_rule
)


# (6)
def capture_constraint_rule(model, f, p):
    return model.storage_amount[f, p] == model.carbon_capture[f, p] + (
        model.storage_amount[f, p - 1] if p > 1 else initial_storage
    ) - sum(model.pipeline_amount[f, p, t] for t in pipelines)


model.capture_constraint = Constraint(factories, periods, rule=capture_constraint_rule)

results = SolverFactory("cbc").solve(model)
results


sum_captured = 0
for f in factories:
    for p in periods:
        print(
            f"Factory {naming_factory.get(f)} Period {p} Capture: {value(model.carbon_capture[f, p])}"
        )
        sum_captured += value(model.carbon_capture[f, p])
print(f"Sum captured Carbon = {sum_captured}")
for f in factories:
    for p in periods:
        print(
            f"Factory {naming_factory.get(f)} Period {p} Stored: {value(model.storage_amount[f, p])}"
        )

for f in factories:
    for p in periods:
        for t in pipelines:
            print(
                f"Factory {naming_factory.get(f)} Period {p} Transported in pipe {naming_pipeline.get(t)}: {value(model.pipeline_amount[f, p, t])}"
            )



print("-" * 77)
print(f"Total Minimized Cost: {value(model.sum_of_costs):.2f}")
print("-" * 77)
print(f"{'Period':<8} | {'Factory':<12} | {'Captured':<10} | {'Stored':<10} | {'To Port A':<12} | {'To Port B':<12}")
print("-" * 77)

sum_captured = 0
for p in sorted(periods):
    for f in sorted(factories):
        cap = value(model.carbon_capture[f, p])
        stor = value(model.storage_amount[f, p])
        pipe_a = value(model.pipeline_amount[f, p, "pa"])
        pipe_b = value(model.pipeline_amount[f, p, "pb"])

        sum_captured += cap
        print(f"{p:<8} | {naming_factory[f]:<12} | {cap:<10.1f} | {stor:<10.1f} | {pipe_a:<12.1f} | {pipe_b:<12.1f}")

print("-" * 77)
print(f"Sum captured carbon: {sum_captured:.1f} (Minimum: {minimum_carbon_capture})")

