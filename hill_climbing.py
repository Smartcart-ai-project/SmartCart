"""
hill_climbing.py - Choosing the ORDER in which to collect the items.

Stops are numbered:
    0           = entrance
    1 .. n      = the n items on the shopping list
    n + 1       = checkout

A "route" is an order of the items, e.g. [3, 1, 2] means
    entrance -> item 3 -> item 1 -> item 2 -> checkout

Local-search formulation:
    State        : one complete order of the n items
    Initial state: the order the items were added to the list
    Neighbour    : the same order with two items swapped
    Evaluation   : total route length (walking steps) - lower is better
    Goal         : a route that no single swap can improve (local optimum)

We minimise cost, so strictly speaking this is "hill descending",
but the algorithm is exactly hill climbing on (-cost).
"""

import random
import time

from search import search


# ----------------------------------------------------------------------
# Distance table
# ----------------------------------------------------------------------
def build_distance_table(store, stops, algorithm):
    """Run the chosen search between every ordered pair of stops.

    Returns
        dist[i][j]    : steps from stop i to stop j
        results[i][j] : the full SearchResult (path + explored cells)
        time_ms       : total time for all the searches
    Note: BFS and A* give symmetric distances, but DFS does not
    (DFS from i to j can wander differently than from j to i),
    so every ordered pair is searched separately.
    """
    k = len(stops)
    dist = [[0] * k for _ in range(k)]
    results = [[None] * k for _ in range(k)]
    t0 = time.perf_counter()
    for i in range(k):
        for j in range(k):
            if i != j:
                res = search(store, stops[i], stops[j], algorithm)
                results[i][j] = res
                dist[i][j] = res.cost
    return dist, results, (time.perf_counter() - t0) * 1000


# ----------------------------------------------------------------------
# Evaluation function
# ----------------------------------------------------------------------
def route_cost(order, dist):
    """Total steps: entrance -> items in this order -> checkout."""
    checkout = len(order) + 1
    cost = dist[0][order[0]]
    for a, b in zip(order, order[1:]):
        cost += dist[a][b]
    cost += dist[order[-1]][checkout]
    return cost


# ----------------------------------------------------------------------
# Simple Hill Climbing
# ----------------------------------------------------------------------
class HCResult:
    def __init__(self, order, cost, start_cost, moves, evaluations, history):
        self.order = order                # best order found
        self.cost = cost                  # its route length
        self.start_cost = start_cost      # route length of the starting order
        self.moves = moves                # improving swaps accepted
        self.evaluations = evaluations    # neighbours evaluated
        self.history = history            # cost after every accepted move


def hill_climb(start_order, dist):
    """Simple hill climbing (first improvement):
        1. current = start order
        2. look at neighbours (swap item i with item j) one by one
        3. the first neighbour that is better becomes the new current
        4. repeat until no neighbour is better -> local optimum, stop
    """
    current = list(start_order)
    current_cost = route_cost(current, dist)
    start_cost = current_cost
    history = [current_cost]
    moves = evaluations = 0
    n = len(current)

    improved = True
    while improved:
        improved = False
        for i in range(n - 1):
            for j in range(i + 1, n):
                neighbour = current[:]
                neighbour[i], neighbour[j] = neighbour[j], neighbour[i]
                evaluations += 1
                c = route_cost(neighbour, dist)
                if c < current_cost:          # better -> move there
                    current, current_cost = neighbour, c
                    moves += 1
                    history.append(c)
                    improved = True
                    break
            if improved:
                break

    return HCResult(current, current_cost, start_cost, moves, evaluations, history)


def hill_climb_restarts(start_order, dist, restarts=10, rng=None):
    """Random-restart hill climbing.
    Run 1 starts from the list order; runs 2..R start from random orders.
    The best local optimum over all runs is kept, so the result is never
    worse than plain hill climbing."""
    rng = rng or random.Random()
    runs = []
    best = None
    for r in range(restarts):
        if r == 0:
            order = list(start_order)
        else:
            order = list(start_order)
            rng.shuffle(order)
        res = hill_climb(order, dist)
        runs.append(res)
        if best is None or res.cost < best.cost:
            best = res
    total_moves = sum(r.moves for r in runs)
    total_evals = sum(r.evaluations for r in runs)
    result = HCResult(best.order, best.cost, route_cost(start_order, dist),
                      total_moves, total_evals, best.history)
    result.runs = runs
    return result


# ----------------------------------------------------------------------
# Full route planning (used by the app and by compare.py)
# ----------------------------------------------------------------------
ORDER_METHODS = ["List order", "Hill Climbing", "HC + Restarts"]


class Plan:
    """Everything the interface needs to draw and report a route."""
    pass


def plan_route(store, products, algorithm, method, restarts=10, rng=None):
    """products: list of Product objects in the order they were added."""
    stops = [store.entrance] + [p.pickup_cell for p in products] + [store.checkout]
    n = len(products)
    t0 = time.perf_counter()

    dist, results, search_ms = build_distance_table(store, stops, algorithm)

    list_order = list(range(1, n + 1))
    list_cost = route_cost(list_order, dist)
    if method == "List order":
        hc = HCResult(list_order, list_cost, list_cost, 0, 0, [list_cost])
    elif method == "Hill Climbing":
        hc = hill_climb(list_order, dist)
    else:
        hc = hill_climb_restarts(list_order, dist, restarts, rng)

    # Join the legs of the chosen order into one walking path
    sequence = [0] + hc.order + [n + 1]
    legs = [results[a][b] for a, b in zip(sequence, sequence[1:])]
    full_path = [stops[0]]
    for leg in legs:
        full_path.extend(leg.path[1:])

    plan = Plan()
    plan.algorithm = algorithm
    plan.method = method
    plan.products = products
    plan.stops = stops
    plan.order = hc.order                         # item indices 1..n
    plan.ordered_products = [products[i - 1] for i in hc.order]
    plan.legs = legs
    plan.full_path = full_path
    plan.cost = hc.cost
    plan.list_cost = list_cost
    plan.saving_pct = 100.0 * (list_cost - hc.cost) / list_cost if list_cost else 0.0
    plan.explored = sum(leg.nodes_explored for leg in legs)
    plan.searches = len(stops) * (len(stops) - 1)
    plan.search_ms = search_ms
    plan.total_ms = (time.perf_counter() - t0) * 1000
    plan.hc = hc
    return plan


if __name__ == "__main__":
    from store import Store
    s = Store()
    items = [s.by_name[n] for n in ["Milk", "Tea", "Rice", "Chips", "Soap", "Apples", "Ice Cream"]]
    for algo in ["BFS", "DFS", "A*"]:
        for m in ORDER_METHODS:
            p = plan_route(s, items, algo, m, rng=random.Random(1))
            print(f"{algo:4} {m:14} cost={p.cost:4}  list={p.list_cost:4}  "
                  f"saved={p.saving_pct:5.1f}%  explored={p.explored:5}  "
                  f"time={p.total_ms:6.1f} ms  order={[x.name for x in p.ordered_products]}")
