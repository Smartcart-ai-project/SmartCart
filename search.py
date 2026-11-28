"""
search.py - Uninformed and informed search on the store grid.

    BFS : Breadth-First Search   (uninformed, optimal for equal step costs)
    DFS : Depth-First Search     (uninformed, NOT optimal)
    A*  : A-star Search          (informed, optimal with an admissible heuristic)

Problem formulation for one leg (going from one stop to the next):
    State         : the shopper's cell (row, col)
    Initial state : start cell
    Goal test     : cell == goal cell
    Actions       : move up / right / down / left to a walkable cell
    Step cost     : 1 per move
    Heuristic (A*): Manhattan distance |r1 - r2| + |c1 - c2|

Every function returns a SearchResult with the path found, the cells in the
order they were expanded (used by the "Show Search" animation), the path
cost and the time taken.
"""

import heapq
import time
from collections import deque


class SearchResult:
    def __init__(self, algorithm, path, explored, time_ms):
        self.algorithm = algorithm
        self.path = path                  # list of cells, start ... goal
        self.explored = explored          # cells in the order they were expanded
        self.time_ms = time_ms

    @property
    def found(self):
        return bool(self.path)

    @property
    def cost(self):
        """Number of steps in the path."""
        return len(self.path) - 1 if self.path else float("inf")

    @property
    def nodes_explored(self):
        return len(self.explored)

    def __repr__(self):
        return (f"{self.algorithm}: cost={self.cost}, "
                f"explored={self.nodes_explored}, time={self.time_ms:.3f} ms")


def reconstruct_path(parent, goal):
    """Follow parent links back from the goal to the start."""
    if goal not in parent:
        return []
    path = [goal]
    while parent[path[-1]] is not None:
        path.append(parent[path[-1]])
    path.reverse()
    return path


def manhattan(a, b):
    """Admissible heuristic: the shopper moves only in 4 directions, so the
    real walking distance can never be shorter than this."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


# ----------------------------------------------------------------------
# Breadth-First Search
# ----------------------------------------------------------------------
def bfs(store, start, goal):
    """Expand cells level by level using a FIFO queue.
    The first time the goal is reached, the path has the fewest steps."""
    t0 = time.perf_counter()
    frontier = deque([start])
    parent = {start: None}            # also acts as the visited set
    explored = []

    while frontier:
        cell = frontier.popleft()
        explored.append(cell)
        if cell == goal:
            break
        for nxt in store.neighbours(cell):
            if nxt not in parent:
                parent[nxt] = cell
                frontier.append(nxt)

    path = reconstruct_path(parent, goal)
    return SearchResult("BFS", path, explored, (time.perf_counter() - t0) * 1000)


# ----------------------------------------------------------------------
# Depth-First Search
# ----------------------------------------------------------------------
def dfs(store, start, goal):
    """Go as deep as possible along one branch before backtracking,
    using a LIFO stack. Finds *a* path, usually not the shortest."""
    t0 = time.perf_counter()
    stack = [(start, None)]           # (cell, the cell we came from)
    parent = {}
    explored = []

    while stack:
        cell, came_from = stack.pop()
        if cell in parent:            # already expanded
            continue
        parent[cell] = came_from
        explored.append(cell)
        if cell == goal:
            break
        # Push in reverse so that the first neighbour (up) is expanded first
        for nxt in reversed(list(store.neighbours(cell))):
            if nxt not in parent:
                stack.append((nxt, cell))

    path = reconstruct_path(parent, goal)
    return SearchResult("DFS", path, explored, (time.perf_counter() - t0) * 1000)


# ----------------------------------------------------------------------
# A* Search
# ----------------------------------------------------------------------
def astar(store, start, goal):
    """Always expand the cell with the smallest f(n) = g(n) + h(n).
        g(n): steps taken from the start to n
        h(n): Manhattan distance from n to the goal (estimate of what is left)
    Because h never overestimates, the first time the goal is expanded
    its path is the shortest."""
    t0 = time.perf_counter()
    counter = 0                       # tie-breaker so the heap never compares cells
    h0 = manhattan(start, goal)
    frontier = [(h0, h0, counter, start)]
    g = {start: 0}
    parent = {start: None}
    closed = set()
    explored = []

    while frontier:
        f, h, _, cell = heapq.heappop(frontier)
        if cell in closed:
            continue
        closed.add(cell)
        explored.append(cell)
        if cell == goal:
            break
        for nxt in store.neighbours(cell):
            new_g = g[cell] + 1
            if nxt not in g or new_g < g[nxt]:
                g[nxt] = new_g
                parent[nxt] = cell
                h_n = manhattan(nxt, goal)
                counter += 1
                # ties on f are broken by smaller h (closer to the goal)
                heapq.heappush(frontier, (new_g + h_n, h_n, counter, nxt))

    path = reconstruct_path(parent, goal)
    return SearchResult("A*", path, explored, (time.perf_counter() - t0) * 1000)


ALGORITHMS = {"BFS": bfs, "DFS": dfs, "A*": astar}


def search(store, start, goal, algorithm):
    return ALGORITHMS[algorithm](store, start, goal)


if __name__ == "__main__":
    from store import Store
    s = Store()
    start, goal = s.entrance, s.by_name["Tea"].pickup_cell
    print(f"Entrance {start} -> Tea {goal}")
    for name in ALGORITHMS:
        print(" ", search(s, start, goal, name))
