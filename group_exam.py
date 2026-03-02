from pyomo.environ import *

## Task 1
# Naming for output later:
naming_factory = {"f1": "Factory 1", "f2": "Factory 2", "f3": "Factory 3"}
naming_pipeline = {"pa": "Pipeline A", "pb": "Pipeline B"}


# Sets
factories = {"f1", "f2", "f3"}
ports = {"pa", "pb"}
time = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}

# Parameters
co2_production = {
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
pipeline_transport_cost = {
    "f1": {"pa": 13, "pb": 19},
    "f2": {"pa": 15, "pb": 17},
    "f3": {"pa": 18, "pb": 15},
}

# parameters (constants)
capture_capacity = 90
storage_capacity = 40
pipeline_capacity = 45
initial_storage = 0
required_capture = 1700

# Task 2 parameters
capture_level = {1, 2, 3}
storage_level = {1, 2, 3}
pipeline_level = {1, 2, 3, 4}

setup_capture = {
    1: {"capacity": 45, "cost": 3000},
    2: {"capacity": 90, "cost": 4400},
    3: {"capacity": 135, "cost": 5500},
}
setup_storage = {
    1: {"capacity": 20, "cost": 1200},
    2: {"capacity": 40, "cost": 2000},
    3: {"capacity": 60, "cost": 2600},
}
setup_pipeline = {
    1: {"capacity": 18, "cost": 5000},
    2: {"capacity": 36, "cost": 8000},
    3: {"capacity": 54, "cost": 10400},
    4: {"capacity": 72, "cost": 12200},
}
# Task 3 Parameters
ship_capacity = 350
shipment_cost = {"pa": 22000, "pb": 18000}
port_capacity = {"pa": 400, "pb": 500}
port_cost = {"pa": 14, "pb": 12}


def solve_task(task):
    # model
    model = ConcreteModel()

    # decision variables

    model.carbon_capture = Var(factories, time, domain=NonNegativeReals)

    model.storage_amount = Var(factories, time, domain=NonNegativeReals)

    model.pipeline_amount = Var(factories, time, ports, domain=NonNegativeReals)

    if task >= 2:
        model.capture_level = Var(factories, capture_level, domain=Binary)
        model.storage_level = Var(factories, storage_level, domain=Binary)
        model.pipeline_level = Var(factories, ports, pipeline_level, domain=Binary)
    if task >= 3:
        model.ship = Var(time, ports, domain=NonNegativeIntegers)

        model.amount_shipped = Var(time, ports, domain=NonNegativeReals)

        model.port_storage = Var(time, ports, domain=NonNegativeReals)

    # objective function (1) task 1
    def objective_function_task_1(model):
        return sum(
            model.carbon_capture[f, t] * capture_cost[f]
            + model.storage_amount[f, t] * storage_cost[f]
            + sum(
                model.pipeline_amount[f, t, p] * pipeline_transport_cost[f][p]
                for p in ports
            )
            for f in factories
            for t in time
        )

    # objecitve function (1) task 2
    def objective_function_task_2(model):
        return sum(
            model.carbon_capture[f, t] * capture_cost[f]
            + model.storage_amount[f, t] * storage_cost[f]
            + sum(
                model.pipeline_amount[f, t, p] * pipeline_transport_cost[f][p]
                for p in ports
            )
            for f in factories
            for t in time
        ) + sum(
            sum(
                model.capture_level[f, c] * setup_capture[c]["cost"]
                for c in capture_level
            )
            + sum(
                model.storage_level[f, s] * setup_storage[s]["cost"]
                for s in storage_level
            )
            + sum(
                model.pipeline_level[f, p, pi] * setup_pipeline[pi]["cost"]
                for t in ports
                for pi in pipeline_level
            )
            for f in factories
        )

    # objective function (1) task 3
    def objective_function_task_3(model):
        return (
            sum(
                model.carbon_capture[f, t] * capture_cost[f]
                + model.storage_amount[f, t] * storage_cost[f]
                + sum(
                    model.pipeline_amount[f, t, p] * pipeline_transport_cost[f][p]
                    for p in ports
                )
                for f in factories
                for t in time
            )
            + sum(
                sum(
                    model.capture_level[f, c] * setup_capture[c]["cost"]
                    for c in capture_level
                )
                + sum(
                    model.storage_level[f, s] * setup_storage[s]["cost"]
                    for s in storage_level
                )
                + sum(
                    model.pipeline_level[f, p, pi] * setup_pipeline[pi]["cost"]
                    for p in ports
                    for pi in pipeline_level
                )
                for f in factories
            )
            + sum(
                model.ship[t, p] * shipment_cost[p]
                + model.port_storage[t, p] * port_cost[p]
                for p in ports
                for t in time
            )
        )

    # constraints
    # (2)
    def min_capture_rule(model):
        return (
            sum(model.carbon_capture[f, t] for f in factories for t in time)
            >= minimum_carbon_capture
        )

    # (3)
    def capture_limitation_rule_task1(model, f, t):
        return model.carbon_capture[f, t] <= min(capture_limitation, co2_prod[f][t])

    # (3) task2
    def capture_limitation_rule_task2(model, f, t):
        return model.carbon_capture[f, t] <= sum(
            model.capture_level[f, c] * setup_levels_capture[c]["capacity"]
            for c in capture_level_opt
        )

    def capture_limitation_rule_task2_2(model, f, t):
        return model.carbon_capture[f, t] <= co2_prod[f][t]

    # (4)
    def storage_limitation_rule_task1(model, f, t):
        return model.storage_amount[f, t] <= storage_limitation

    # (4) task2
    def storage_limitation_rule_task2(model, f, t):
        return model.storage_amount[f, t] <= sum(
            model.storage_level[f, s] * setup_levels_storage[s].get("capacity")
            for s in storage_level_opt
        )

    # (5)
    def pipeline_limitation_rule_task1(model, f, t, p):
        return model.pipeline_amount[f, t, p] <= pipeline_limitation

    # (5) task2
    def pipeline_limitation_rule_task2(model, f, t, p):
        return model.pipeline_amount[f, t, p] <= sum(
            model.pipeline_level[f, p, pi] * setup_levels_pipeline[pi].get("capacity")
            for pi in pipeline_level_opt
        )

    # (6)
    def capture_constraint_rule(model, f, t):
        return model.storage_amount[f, t] == model.carbon_capture[f, t] + (
            model.storage_amount[f, t - 1] if t > 1 else initial_storage
        ) - sum(model.pipeline_amount[f, t, p] for p in ports)

    # (7) task 2
    def capture_level_rule(model, f):
        return sum(model.capture_level[f, c] for c in capture_level_opt) == 1

    # (8)
    def storage_level_rule(model, f):
        return sum(model.storage_level[f, s] for s in storage_level_opt) == 1

    # (9)
    def pipeline_level_rule(model, f, p):
        return sum(model.pipeline_level[f, p, pi] for pi in pipeline_level_opt) == 1

    # (10) task 3 --> kan ikke shippe mer co2 enn kapasiteten til de brukte skipene
    def ship_capacity_rule(model, t, p):
        return model.amount_shipped[t, p] <= model.ship[t, p] * ship_capacity

    # (11) task 3 --> regne ut mengde CO2 i porten
    def port_storage_balance_rule(model, t, p):
        return

    # (12) task 3 --> ikke overskride maks kapasitet per port
    def port_storage_limitation_rule(model, t, p):
        return model.port_storage[t, p] <= pipeline_storage_capacity[p]

    # All tasks Constraints
    # (2)
    model.minimum_capture_constraint = Constraint(rule=min_capture_rule)
    # (6)
    model.capture_constraint = Constraint(factories, time, rule=capture_constraint_rule)

    # task 1
    if task == 1:
        # (1) Objective function
        model.sum_of_costs = Objective(expr=objective_function_task_1, sense=minimize)
        # (3)
        model.capture_limitation_constraint = Constraint(
            factories, time, rule=capture_limitation_rule_task1
        )
        # (4)
        model.storage_limitation_constraint = Constraint(
            factories, time, rule=storage_limitation_rule_task1
        )
        # (5)
        model.pipeline_limitation_constraint = Constraint(
            factories, time, ports, rule=pipeline_limitation_rule_task1
        )

    if task == 2:
        # (1) Objective function
        model.sum_of_costs = Objective(expr=objective_function_task_2, sense=minimize)
        # (3) (1)
        model.capture_limitation_constraint = Constraint(
            factories, time, rule=capture_limitation_rule_task2
        )
        # (3) (2)
        model.capture_limitation_constraint_2 = Constraint(
            factories, time, rule=capture_limitation_rule_task2_2
        )
        # (4)
        model.storage_limitation_constraint = Constraint(
            factories, time, rule=storage_limitation_rule_task2
        )
        # (5)
        model.pipeline_limitation_constraint = Constraint(
            factories,
            time,
            ports,
            rule=pipeline_limitation_rule_task2,
        )
        # (7)
        model.capture_level_constraint = Constraint(factories, rule=capture_level_rule)
        model.storage_level_constraint = Constraint(factories, rule=storage_level_rule)
        model.pipeline_level_constraint = Constraint(
            factories, ports, rule=pipeline_level_rule
        )

    if task == 3:
        pass

    SolverFactory("cbc").solve(model)
    return model


result_task1 = solve_task(1)
result_task2 = solve_task(2)
print("Task 1")
print("-" * 77)
print(f"Total Minimized Cost: {value(result_task1.sum_of_costs):.2f}")
print("-" * 77)
print(
    f"{'Period':<8} | {'Factory':<12} | {'Captured':<10} | {'Stored':<10} | {'To Port A':<12} | {'To Port B':<12}"
)
print("-" * 77)

sum_captured = 0
for p in sorted(time):
    for f in sorted(factories):
        cap = value(result_task1.carbon_capture[f, p])
        stor = value(result_task1.storage_amount[f, p])
        pipe_a = value(result_task1.pipeline_amount[f, p, "pa"])
        pipe_b = value(result_task1.pipeline_amount[f, p, "pb"])

        sum_captured += cap
        print(
            f"{p:<8} | {naming_factory[f]:<12} | {cap:<10.1f} | {stor:<10.1f} | {pipe_a:<12.1f} | {pipe_b:<12.1f}"
        )

print("-" * 77)
print(f"Sum captured carbon: {sum_captured:.1f} (Minimum: {minimum_carbon_capture})")
print()
print()
print("Task 2")
print("-" * 77)
print(f"Total Minimized Cost: {value(result_task2.sum_of_costs):.2f}")
print("-" * 77)
print(
    f"{'Period':<8} | {'Factory':<12} | {'Captured':<10} | {'Stored':<10} | {'To Port A':<12} | {'To Port B':<12}"
)
print("-" * 77)

sum_captured = 0
for p in sorted(time):
    for f in sorted(factories):
        cap = value(result_task2.carbon_capture[f, p])
        stor = value(result_task2.storage_amount[f, p])
        pipe_a = value(result_task2.pipeline_amount[f, p, "pa"])
        pipe_b = value(result_task2.pipeline_amount[f, p, "pb"])

        sum_captured += cap
        print(
            f"{p:<8} | {naming_factory[f]:<12} | {cap:<10.1f} | {stor:<10.1f} | {pipe_a:<12.1f} | {pipe_b:<12.1f}"
        )

print("-" * 77)
print(f"Sum captured carbon: {sum_captured:.1f} (Minimum: {minimum_carbon_capture})")
