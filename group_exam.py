# from pyomo.environ import ConcreteModel, Constraint, Objective, SolverFactory, Var
from pyomo.environ import (
    Binary,
    ConcreteModel,
    Constraint,
    NonNegativeIntegers,
    NonNegativeReals,
    Objective,
    SolverFactory,
    Var,
    minimize,
    value,
)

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
capture_levels = {1, 2, 3}
storage_levels = {1, 2, 3}
pipeline_levels = {1, 2, 3, 4}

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
inital_port_storage = 0


def solve_task(task):
    # model
    model = ConcreteModel()

    # decision variables

    model.carbon_capture = Var(factories, time, domain=NonNegativeReals)

    model.storage_amount = Var(factories, time, domain=NonNegativeReals)

    model.pipeline_amount = Var(factories, time, ports, domain=NonNegativeReals)

    if task >= 2:
        model.capture_level = Var(factories, capture_levels, domain=Binary)
        model.storage_level = Var(factories, storage_levels, domain=Binary)
        model.pipeline_level = Var(factories, ports, pipeline_levels, domain=Binary)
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
                for c in capture_levels
            )
            + sum(
                model.storage_level[f, s] * setup_storage[s]["cost"]
                for s in storage_levels
            )
            + sum(
                model.pipeline_level[f, p, pl] * setup_pipeline[pl]["cost"]
                for p in ports
                for pl in pipeline_levels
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
                    for c in capture_levels
                )
                + sum(
                    model.storage_level[f, s] * setup_storage[s]["cost"]
                    for s in storage_levels
                )
                + sum(
                    model.pipeline_level[f, p, pl] * setup_pipeline[pl]["cost"]
                    for p in ports
                    for pl in pipeline_levels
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
    # (2) all tasks
    def min_capture_rule(model):
        return (
            sum(model.carbon_capture[f, t] for f in factories for t in time)
            >= required_capture
        )

    # (3) task 1
    def capture_limitation_rule_task1(model, f, t):
        return model.carbon_capture[f, t] <= min(capture_capacity, co2_production[f][t])

    # (3) task 2
    def capture_limitation_rule_task2(model, f, t):
        return model.carbon_capture[f, t] <= sum(
            model.capture_level[f, cl] * setup_capture[cl]["capacity"]
            for cl in capture_levels
        )

    # (4) task 2
    def capture_limitation_rule_task2_2(model, f, t):
        return model.carbon_capture[f, t] <= co2_production[f][t]

    # (5) task 1
    def storage_limitation_rule_task1(model, f, t):
        return model.storage_amount[f, t] <= storage_capacity

    # (5) task 2
    def storage_limitation_rule_task2(model, f, t):
        return model.storage_amount[f, t] <= sum(
            model.storage_level[f, sl] * setup_storage[sl].get("capacity")
            for sl in storage_levels
        )

    # (6) task 1
    def pipeline_limitation_rule_task1(model, f, t, p):
        return model.pipeline_amount[f, t, p] <= pipeline_capacity

    # (6) task 2
    def pipeline_limitation_rule_task2(model, f, t, p):
        return model.pipeline_amount[f, t, p] <= sum(
            model.pipeline_level[f, p, pl] * setup_pipeline[pl].get("capacity")
            for pl in pipeline_levels
        )

    # (7) all tasks
    def storage_amount_rule(model, f, t):
        return model.storage_amount[f, t] == model.carbon_capture[f, t] + (
            model.storage_amount[f, t - 1] if t > 1 else initial_storage
        ) - sum(model.pipeline_amount[f, t, p] for p in ports)

    # (8) task 2
    def capture_level_rule(model, f):
        return sum(model.capture_level[f, cl] for cl in capture_levels) == 1

    # (9) task 2
    def storage_level_rule(model, f):
        return sum(model.storage_level[f, sl] for sl in storage_levels) == 1

    # (10) task 2
    def pipeline_level_rule(model, f, p):
        return sum(model.pipeline_level[f, p, pl] for pl in pipeline_levels) == 1

    # (11) task 3
    def ship_capacity_rule(model, t, p):
        return model.amount_shipped[t, p] <= model.ship[t, p] * ship_capacity

    # (12) task 3
    def port_storage_capacity_rule(model, t, p):
        return model.port_storage[t, p] <= port_capacity[p]

    # (13) task 3
    def port_storage_balance_rule(model, t, p):
        return (
            model.port_storage[t, p]
            == (model.port_storage[t - 1, p] if t > 1 else inital_port_storage)
            + sum(model.pipeline_amount[f, t, p] for f in factories)
            - model.amount_shipped[t, p]
        )

    # (14) task 3
    def total_shipped_rule(model):
        return sum(model.amount_shipped[t, p] for t in time for p in ports) == sum(
            model.carbon_capture[f, t] for f in factories for t in time
        )

    # (14) task 3
    # def shipped_amount_rule(model, t, p):
    #     return model.amount_shipped[t, p] <= model.port_storage[t, p]

    # All tasks Constraints
    # (2)
    model.minimum_capture_constraint = Constraint(rule=min_capture_rule)
    # (6)
    model.storage_definition = Constraint(factories, time, rule=storage_amount_rule)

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

    if task >= 2:
        # (1) Objective function
        if task == 2:
            model.sum_of_costs = Objective(
                expr=objective_function_task_2, sense=minimize
            )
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
            model.sum_of_costs = Objective(
                expr=objective_function_task_3, sense=minimize
            )
            model.ship_capacity_constraint = Constraint(
                time, ports, rule=ship_capacity_rule
            )
            model.port_capacity_constraint = Constraint(
                time, ports, rule=port_storage_capacity_rule
            )
            model.port_storage_definition = Constraint(
                time, ports, rule=port_storage_balance_rule
            )
            # model.shipped_amount_constraint = Constraint(
            #     time, ports, rule=shipped_amount_rule
            # )
            model.total_shipped_constraint = Constraint(rule=total_shipped_rule)
    SolverFactory("cbc").solve(model)
    return model


result_task1 = solve_task(1)
result_task2 = solve_task(2)
result_task3 = solve_task(3)


def print_solution(task):
    print("-" * 77)
    print(f"Total Minimized Cost: {value(task.sum_of_costs):.2f}")
    print("-" * 77)
    print(
        f"{'Period':<8} | {'Factory':<12} | {'Captured':<10} | {'Stored':<10} | {'To Port A':<12} | {'To Port B':<12}"
    )
    print("-" * 77)

    sum_captured = 0
    for p in sorted(time):
        for f in sorted(factories):
            cap = value(task.carbon_capture[f, p])
            stor = value(task.storage_amount[f, p])
            pipe_a = value(task.pipeline_amount[f, p, "pa"])
            pipe_b = value(task.pipeline_amount[f, p, "pb"])

            sum_captured += cap
            print(
                f"{p:<8} | {naming_factory[f]:<12} | {cap:<10.1f} | {stor:<10.1f} | {pipe_a:<12.1f} | {pipe_b:<12.1f}"
            )

    print("-" * 77)
    try:
        value(task.capture_level["f1", 1])
        list_factories = ["f1", "f2", "f3"]
        for f in list_factories:
            print(f"For factory {f}:")
            for cl in capture_levels:
                if value(task.capture_level[f, cl]) == 1:
                    print(f"Capture Capacity: {setup_capture[cl]['capacity']}")
            for sl in storage_levels:
                if value(task.storage_level[f, sl]) == 1:
                    print(f"Storage Capacity: {setup_storage[sl]['capacity']}")
            for pl in pipeline_levels:
                for p in ports:
                    if value(task.pipeline_level[f, p, pl]) == 1:
                        print(
                            f"Pipeline Capacity for pipeline to port {p}: {setup_pipeline[pl]['capacity']}"
                        )
            print()
    except AttributeError or TypeError:
        pass
    print()
    print()
    try:
        for p in ports:
            print(
                f"Total ships used for port {p}: {sum(value(task.ship[t, p]) for t in time)}"
            )

    except AttributeError or TypeError:
        pass
    print()
    print(f"Sum captured carbon: {sum_captured:.1f} (Minimum: {required_capture})")
    print()
    print()


print("Task 1:")
print_solution(result_task1)

print("Task 2:")
print_solution(result_task2)

print("Task 3:")
print_solution(result_task3)
