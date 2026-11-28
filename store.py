"""
store.py - The virtual supermarket.

The store is a grid of ROWS x COLS cells.
  * Shelf cells are blocked (the shopper cannot walk through them).
  * Every other cell is an aisle cell (walkable).
  * Each product sits on a shelf cell. It is picked up from the aisle
    cell directly in front of it (its "pickup cell").

Cells are written as (row, col) tuples.
"""

ROWS = 18
COLS = 28

ENTRANCE = (17, 1)
CHECKOUT = (17, 26)

# Section name -> colour (R, G, B)
SECTION_COLOURS = {
    "Beverages":    (79, 142, 214),
    "Snacks":       (232, 145, 58),
    "Bakery":       (196, 140, 92),
    "Household":    (145, 112, 196),
    "Dairy":        (110, 180, 220),
    "Frozen":       (84, 196, 196),
    "Fruits & Veg": (106, 176, 76),
    "Grains & Dal": (214, 184, 70),
}

# Shelf blocks: (section, top_row, left_col, height, width)
# Two columns of blocks (left and right) and four rows of blocks.
# Between them run the aisles.
SHELF_BLOCKS = [
    ("Beverages",     2,  2, 2, 11),
    ("Snacks",        2, 15, 2, 11),
    ("Bakery",        6,  2, 2, 11),
    ("Household",     6, 15, 2, 11),
    ("Dairy",        10,  2, 2, 11),
    ("Frozen",       10, 15, 2, 11),
    ("Fruits & Veg", 14,  2, 2, 11),
    ("Grains & Dal", 14, 15, 2, 11),
]

# Gaps cut through some shelf blocks (cross passages a shopper can use)
SHELF_GAPS = [(6, 7), (7, 7), (10, 20), (11, 20)]

# Free-standing display stands in the aisles (also blocked)
DISPLAY_STANDS = [(4, 13), (12, 14)]

# Products in each section, in the order they are placed on the shelf.
SECTION_PRODUCTS = {
    "Beverages":    ["Tea", "Coffee", "Juice", "Soft Drink"],
    "Snacks":       ["Chips", "Biscuits", "Namkeen", "Chocolate"],
    "Bakery":       ["Bread", "Buns", "Cake", "Cookies"],
    "Household":    ["Soap", "Detergent", "Dish Wash", "Tissues"],
    "Dairy":        ["Milk", "Curd", "Paneer", "Butter"],
    "Frozen":       ["Ice Cream", "Frozen Peas", "Frozen Corn", "Paratha"],
    "Fruits & Veg": ["Apples", "Bananas", "Tomatoes", "Onions"],
    "Grains & Dal": ["Rice", "Atta", "Toor Dal", "Sugar"],
}

# Where the 4 products go inside a block: (row offset, col offset).
# Row offset 0 = top shelf row (picked from the aisle above),
# row offset 1 = bottom shelf row (picked from the aisle below).
PRODUCT_SLOTS = [(0, 1), (1, 3), (0, 7), (1, 9)]


class Product:
    def __init__(self, name, section, shelf_cell, pickup_cell):
        self.name = name
        self.section = section
        self.shelf_cell = shelf_cell      # where it is drawn
        self.pickup_cell = pickup_cell    # where the shopper stands
        self.colour = SECTION_COLOURS[section]

    def __repr__(self):
        return f"Product({self.name}, {self.section}, pickup={self.pickup_cell})"


class Store:
    """Grid model of the supermarket."""

    def __init__(self):
        self.rows = ROWS
        self.cols = COLS
        self.entrance = ENTRANCE
        self.checkout = CHECKOUT

        # blocked[r][c] is True for shelves and display stands
        self.blocked = [[False] * COLS for _ in range(ROWS)]
        self.section_of = {}            # shelf cell -> section name
        for section, r0, c0, h, w in SHELF_BLOCKS:
            for r in range(r0, r0 + h):
                for c in range(c0, c0 + w):
                    if (r, c) in SHELF_GAPS:
                        continue
                    self.blocked[r][c] = True
                    self.section_of[(r, c)] = section
        for cell in DISPLAY_STANDS:
            self.blocked[cell[0]][cell[1]] = True

        # Place the products
        self.products = []
        for section, r0, c0, h, w in SHELF_BLOCKS:
            for name, (dr, dc) in zip(SECTION_PRODUCTS[section], PRODUCT_SLOTS):
                shelf = (r0 + dr, c0 + dc)
                pickup = (r0 - 1, c0 + dc) if dr == 0 else (r0 + h, c0 + dc)
                assert not self.blocked[pickup[0]][pickup[1]], name
                self.products.append(Product(name, section, shelf, pickup))
        self.by_name = {p.name: p for p in self.products}

    # ------------------------------------------------------------------
    def in_bounds(self, cell):
        r, c = cell
        return 0 <= r < self.rows and 0 <= c < self.cols

    def is_walkable(self, cell):
        return self.in_bounds(cell) and not self.blocked[cell[0]][cell[1]]

    def neighbours(self, cell):
        """Walkable cells reachable in one step: up, right, down, left."""
        r, c = cell
        for dr, dc in ((-1, 0), (0, 1), (1, 0), (0, -1)):
            nxt = (r + dr, c + dc)
            if self.is_walkable(nxt):
                yield nxt

    def walkable_count(self):
        return sum(not b for row in self.blocked for b in row)


if __name__ == "__main__":
    s = Store()
    print(f"Store: {s.rows} x {s.cols} grid, {s.walkable_count()} walkable cells")
    print(f"{len(s.products)} products")
    for p in s.products:
        print(" ", p)
