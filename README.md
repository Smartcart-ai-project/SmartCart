# SmartCart – AI Supermarket Route Planner

**AI with Python (25CS2000) – Course Project, IIITDM Kancheepuram**

Shoppers waste time walking back and forth in large supermarkets. SmartCart shows a
virtual supermarket, takes a shopping list, finds each product on its shelf, and
plans a short route that collects everything and ends at the checkout.

**Demo video (2 min):** [docs/SmartCart_Demo.mp4](docs/SmartCart_Demo.mp4)

Algorithms used: **BFS, DFS, A\*** (stop-to-stop pathfinding) and
**Hill Climbing** with an optional **random-restart** mode (choosing the order of items).

---

## Team

| Name | Roll No. |
|---|---|
| K.H.AJAY DEV | EC25I2017 |
| MISHAL MOURIYA | EC25I2021 |
| DAKSHESH.M | EC25I1021 |
| V.JAIDEV | EC25B1121 |

Course Instructor: Prof. Mukku Nisanth Kartheek

---

## 1. How to run

Requires Python 3.9+.

```bash
git clone https://github.com/Smartcart-ai-project/SmartCart.git
cd SmartCart
pip3 install -r requirements.txt
python3 main.py          # the app
python3 compare.py       # comparison table + graphs (saved in results/)
```

### Controls

| Action | Mouse | Key |
|---|---|---|
| Add / remove a product | Click it in the shopping list | – |
| Random list of 5 items | **Random 5** | R |
| Clear the list | **Clear** | C |
| Choose pathfinding | **BFS / DFS / A\*** | – |
| Choose item order | **List order / Hill Climb / HC+Restarts** | – |
| Plan and animate the route | **Plan Route** | Enter |
| Watch the search cell by cell | **Show Search** | S |
| Skip animation / next search leg | – | Space |
| Quit | Close window | Esc |

Pointing at a product in the list makes a blue ring pulse around it on the map.

---

## 2. Problem formulation

The store is an 18 × 28 grid. Shelves and display stands are blocked cells; everything
else is aisle. Each of the 32 products sits on a shelf cell and is picked up from the
aisle cell in front of it.

The problem is split into two levels.

### Level 1 – Pathfinding (one stop to the next)

| Element | Definition |
|---|---|
| State | The shopper's cell (row, col) |
| Initial state | The current stop (entrance or an item's pickup cell) |
| Goal state | The next stop |
| Actions | Move up, right, down or left into a walkable cell |
| Constraints | Cannot enter shelf or display-stand cells; must stay inside the store |
| Step cost | 1 per move |
| Heuristic (A\*) | Manhattan distance `h(n) = |r - r_goal| + |c - c_goal|` |

Manhattan distance is **admissible**: the shopper moves only in four directions and can
never pass through shelves, so the real walking distance is never shorter than `h(n)`.
That is why A\* still returns the shortest path.

### Level 2 – Item order (which item to collect next)

| Element | Definition |
|---|---|
| State | One complete order of the n items, e.g. `[Milk, Tea, Rice]` |
| Initial state | The order in which the items were added to the list |
| Goal | An order that no single swap can improve (a local optimum) |
| Action / neighbour | Swap the positions of two items |
| Evaluation function | Total route length = dist(entrance, 1st item) + … + dist(last item, checkout) |

The distances come from the Level 1 search, so the two levels work together.

---

## 3. Algorithms

| Algorithm | Data structure | Optimal? | Role in SmartCart |
|---|---|---|---|
| **BFS** | FIFO queue | Yes (equal step costs) | Shortest path; explores evenly in all directions |
| **DFS** | LIFO stack | No | Finds *a* path quickly, often a long, wandering one |
| **A\*** | Priority queue on `f = g + h` | Yes (admissible h) | Shortest path while exploring the fewest cells |
| **Hill Climbing** | Current order only | No (local optimum) | Improves the visiting order by swapping items |
| **HC + Restarts** | Best of 10 runs | No, but better | Run 1 starts from the list order, runs 2–10 from random orders; the best result is kept |

**Simple Hill Climbing (first improvement):**
1. current = list order
2. Try swapping item *i* and item *j*, one pair at a time.
3. The first swap that shortens the route becomes the new current order.
4. Repeat until no swap helps → local optimum.

We are minimising route length, so strictly this is "hill descending" – the same
algorithm applied to −cost.

### How a route is planned
1. Stops = entrance + pickup cells of the chosen items + checkout.
2. The chosen search (BFS / DFS / A\*) is run between **every ordered pair** of stops,
   giving a distance table. (DFS distances are not symmetric, so i→j and j→i are both searched.)
3. The chosen ordering method picks the visiting order using that table.
4. The legs are joined into one path and animated.

---

## 4. Results

From `python3 compare.py`: 20 random shopping lists per size, seed 2026.

### Part 1 – Pathfinding (items visited in list order)

| Items | Algorithm | Route length | Cells explored | Time (ms) |
|---|---|---|---|---|
| 5 | BFS | 107.7 | 1027.0 | 7.2 |
| 5 | DFS | 718.4 | 1003.9 | 10.3 |
| 5 | A\* | 107.7 | **149.8** | 1.7 |
| 10 | BFS | 191.5 | 1876.8 | 21.1 |
| 10 | DFS | 1415.5 | 1969.5 | 30.0 |
| 10 | A\* | 191.5 | **288.9** | 5.4 |
| 15 | BFS | 280.2 | 2769.2 | 47.9 |
| 15 | DFS | 2028.8 | 2869.8 | 64.1 |
| 15 | A\* | 280.2 | **415.9** | 12.1 |

### Part 2 – Item order (A\* distances)

| Items | Method | Route length | Saved vs list order | Neighbours checked |
|---|---|---|---|---|
| 5 | List order | 107.7 | – | 0 |
| 5 | Hill Climbing | 75.2 | 28.5 % | 22 |
| 5 | HC + Restarts | **69.6** | **33.8 %** | 230 |
| 10 | List order | 191.5 | – | 0 |
| 10 | Hill Climbing | 114.4 | 39.1 % | 211 |
| 10 | HC + Restarts | **101.5** | **46.1 %** | 1991 |
| 15 | List order | 280.2 | – | 0 |
| 15 | Hill Climbing | 157.4 | 43.4 % | 620 |
| 15 | HC + Restarts | **135.5** | **51.3 %** | 6426 |

Timing numbers depend on the computer; route lengths and cell counts are exact for this seed.

### Observations
- **BFS and A\* always give the same route length** (both are optimal), but A\* explores
  about **6–7× fewer cells**, because the heuristic steers it toward the goal.
- **DFS explores about as many cells as BFS but its routes are about 7× longer**, which shows
  that DFS is complete but not optimal.
- **Hill Climbing cuts the walk by 28–43 %** compared with following the list as written.
- **Random restarts save a further 5–8 %**. Plain Hill Climbing reached the best route
  in 13/20 lists of 5 items but in 0/20 lists of 15 items: with more items there are more
  local optima to get stuck in, and restarts give it more chances to escape.
- The cost of restarts is about 10× more neighbours checked, still only a few milliseconds.

Graphs: `results/1_cells_explored.png`, `results/2_path_length.png`, `results/3_route_length.png`.

---

## 5. Limitations

- The store is a fixed grid; real stores have diagonal walking, varied aisle widths and crowds.
- Every step costs the same; crowded aisles or slow zones are not modelled.
- Hill Climbing does not guarantee the best possible order, only a local optimum.
- Product locations are fixed and known in advance.
- All pairwise searches are repeated each time a route is planned (no caching).

**Possible extensions:** weighted aisles with Uniform Cost Search, simulated annealing for
the order, constraints such as "frozen items last", and loading real store layouts.

---

## 6. Files

| File | Contents |
|---|---|
| `main.py` | Starts the app (Pygame main loop) |
| `store.py` | Store grid, sections, shelves, 32 products and their pickup cells |
| `search.py` | BFS, DFS and A\*; each returns the path, explored cells and time |
| `hill_climbing.py` | Distance table, route cost, Hill Climbing, random restarts, route planning |
| `ui.py` | Interface: map, shopping list, buttons, route and search animations, stats bar |
| `compare.py` | Experiments, results table, CSV files and graphs |
| `results/` | `results.csv`, `summary.csv` and the 3 graphs |
| `screenshots/` | Screenshots of the working app |
| `requirements.txt` | Python dependencies |
| `docs/SmartCart_Presentation.pptx` | Project presentation |
| `docs/SmartCart_Demo.mp4` | 2-minute demo video of the working app |

Each module can also be run on its own for a quick check, e.g. `python3 search.py`.
