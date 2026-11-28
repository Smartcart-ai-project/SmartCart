"""
ui.py - Pygame interface for SmartCart.

Layout
    +------------------------------------------+--------------------+
    | title bar                                                     |
    +------------------------------------------+--------------------+
    | store map (grid)                         | shopping list      |
    |                                          | pathfinding toggle |
    |                                          | item order toggle  |
    +------------------------------------------+ buttons            |
    | stats bar                                |                    |
    +------------------------------------------+--------------------+
"""

import math
import random

import pygame

from store import Store
from hill_climbing import plan_route

# ----------------------------------------------------------------------
# Layout constants
# ----------------------------------------------------------------------
CELL = 30
TITLE_H = 44
MAP_X, MAP_Y = 0, TITLE_H
MAP_W, MAP_H = 28 * CELL, 18 * CELL
STATS_Y = MAP_Y + MAP_H
STATS_H = 80
PANEL_X = MAP_W
PANEL_W = 320
WIDTH = MAP_W + PANEL_W
HEIGHT = STATS_Y + STATS_H

# ----------------------------------------------------------------------
# Colours
# ----------------------------------------------------------------------
BG_FLOOR = (246, 243, 236)
GRID_LINE = (232, 227, 217)
DARK = (34, 40, 49)
TEXT = (40, 44, 52)
MUTED = (120, 126, 136)
PANEL_BG = (250, 250, 252)
BORDER = (214, 216, 222)
WHITE = (255, 255, 255)
ACCENT = (37, 99, 235)
ACCENT_LIGHT = (219, 234, 254)
ROUTE = (220, 38, 38)
ROUTE_LIGHT = (248, 180, 180)
EXPLORED = (253, 224, 132)
FRONTIER = (245, 158, 11)
GOOD = (22, 163, 74)
BAD = (220, 38, 38)
ENTRANCE_C = (22, 163, 74)
CHECKOUT_C = (220, 38, 38)
STAND_C = (170, 170, 176)
SELECT_C = (250, 204, 21)

FONT_NAMES = "arial,helvetica,liberationsans,dejavusans"


def darker(c, f=0.75):
    return tuple(int(v * f) for v in c)


def lighter(c, f=0.5):
    return tuple(int(v + (255 - v) * f) for v in c)


def cell_rect(cell):
    r, c = cell
    return pygame.Rect(MAP_X + c * CELL, MAP_Y + r * CELL, CELL, CELL)


def cell_center(cell):
    r, c = cell
    return (MAP_X + c * CELL + CELL // 2, MAP_Y + r * CELL + CELL // 2)


# ----------------------------------------------------------------------
# Simple button
# ----------------------------------------------------------------------
class Button:
    def __init__(self, rect, label, primary=False):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.primary = primary
        self.active = False          # for toggle buttons

    def draw(self, surf, font, hover):
        if self.primary:
            bg = darker(ACCENT, 0.85) if hover else ACCENT
            fg, border = WHITE, bg
        elif self.active:
            bg, fg, border = ACCENT, WHITE, ACCENT
        else:
            bg = (238, 240, 244) if hover else WHITE
            fg, border = TEXT, BORDER
        pygame.draw.rect(surf, bg, self.rect, border_radius=7)
        pygame.draw.rect(surf, border, self.rect, 1, border_radius=7)
        img = font.render(self.label, True, fg)
        surf.blit(img, img.get_rect(center=self.rect.center))

    def hit(self, pos):
        return self.rect.collidepoint(pos)


# ----------------------------------------------------------------------
# The application
# ----------------------------------------------------------------------
class App:
    def __init__(self, screen):
        self.screen = screen
        self.store = Store()
        self.rng = random.Random()

        f = lambda size, bold=False: pygame.font.SysFont(FONT_NAMES, size, bold=bold)
        self.f_title = f(22, True)
        self.f_sub = f(14)
        self.f_head = f(13, True)
        self.f_item = f(13)
        self.f_btn = f(14, True)
        self.f_btn_small = f(12, True)
        self.f_label = f(13, True)
        self.f_tiny = f(11, True)
        self.f_stats = f(14)
        self.f_stats_b = f(14, True)

        # state
        self.selected = []                    # product names, in the order added
        self.algorithm = "A*"
        self.method = "Hill Climbing"
        self.plan = None
        self.mode = "idle"                    # idle | route | search
        self.status = "Tick products on the right, then press Plan Route."
        self.status_colour = MUTED
        self.hover_product = None
        self.time = 0.0

        self._build_panel()
        self._precompute_labels()

    # ------------------------------------------------------------------
    # Panel layout
    # ------------------------------------------------------------------
    def _build_panel(self):
        x0, pad = PANEL_X, 14
        inner = PANEL_W - 2 * pad

        # Product list: two columns of 16
        self.list_top = MAP_Y + 34
        self.row_h = 19
        col_w = inner // 2
        self.item_rects = {}
        for i, p in enumerate(self.store.products):
            col, row = divmod(i, 16)
            self.item_rects[p.name] = pygame.Rect(
                x0 + pad + col * col_w, self.list_top + row * self.row_h, col_w - 4, self.row_h)

        y = self.list_top + 16 * self.row_h + 8
        half = (inner - 8) // 2
        self.btn_random = Button((x0 + pad, y, half, 28), "Random 5")
        self.btn_clear = Button((x0 + pad + half + 8, y, half, 28), "Clear")

        self.path_label_y = y + 40
        y = self.path_label_y + 18
        third = (inner - 12) // 3
        self.algo_buttons = []
        for i, name in enumerate(["BFS", "DFS", "A*"]):
            b = Button((x0 + pad + i * (third + 6), y, third, 28), name)
            b.value = name
            self.algo_buttons.append(b)

        self.order_label_y = y + 40
        y = self.order_label_y + 18
        self.method_buttons = []
        for i, (name, label) in enumerate([("List order", "List order"),
                                           ("Hill Climbing", "Hill Climb"),
                                           ("HC + Restarts", "HC+Restarts")]):
            b = Button((x0 + pad + i * (third + 6), y, third, 28), label)
            b.value = name
            self.method_buttons.append(b)

        y += 42
        self.btn_plan = Button((x0 + pad, y, inner, 36), "Plan Route", primary=True)
        y += 44
        self.btn_search = Button((x0 + pad, y, inner, 34), "Show Search")
        self._sync_toggles()

    def _sync_toggles(self):
        for b in self.algo_buttons:
            b.active = b.value == self.algorithm
        for b in self.method_buttons:
            b.active = b.value == self.method

    def _precompute_labels(self):
        """Find a free run of shelf cells in each block to print its name on."""
        product_cells = {p.shelf_cell for p in self.store.products}
        self.section_labels = []
        from store import SHELF_BLOCKS
        for section, r0, c0, h, w in SHELF_BLOCKS:
            best = None
            for r in range(r0, r0 + h):
                run = []
                for c in range(c0, c0 + w + 1):
                    free = (c < c0 + w and self.store.blocked[r][c]
                            and (r, c) not in product_cells)
                    if free:
                        run.append(c)
                    else:
                        if run and (best is None or len(run) > len(best[1])):
                            best = (r, run)
                        run = []
            r, run = best
            x = MAP_X + run[0] * CELL
            rect = pygame.Rect(x, MAP_Y + r * CELL, len(run) * CELL, CELL)
            self.section_labels.append((section, rect))

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def selected_products(self):
        return [self.store.by_name[n] for n in self.selected]

    def reset_plan(self):
        self.plan = None
        self.mode = "idle"

    def set_status(self, text, colour=MUTED):
        self.status, self.status_colour = text, colour

    def toggle_product(self, name):
        if name in self.selected:
            self.selected.remove(name)
        else:
            self.selected.append(name)
        self.reset_plan()
        self.set_status(f"{len(self.selected)} item(s) on the list. Press Plan Route when ready.")

    def random_list(self, k=5):
        self.selected = [p.name for p in self.rng.sample(self.store.products, k)]
        self.reset_plan()
        self.set_status(f"Random list: {', '.join(self.selected)}")

    def clear(self):
        self.selected = []
        self.reset_plan()
        self.set_status("List cleared. Tick products to start a new list.")

    def do_plan(self, animate=True):
        if not self.selected:
            self.set_status("Your list is empty - tick at least one product first.", BAD)
            return False
        self.plan = plan_route(self.store, self.selected_products(),
                               self.algorithm, self.method, rng=self.rng)
        # index in full_path where each stop is reached
        idx, self.stop_index = 0, []
        for leg in self.plan.legs:
            idx += len(leg.path) - 1
            self.stop_index.append(idx)
        self.stop_number = {p.name: i + 1 for i, p in enumerate(self.plan.ordered_products)}
        if animate:
            self.mode = "route"
            self.cart_pos = 0.0
            # speed so that even very long (DFS) routes finish in about 8 s
            self.cart_speed = max(18.0, len(self.plan.full_path) / 8.0)
        else:
            self.mode = "idle"
            self.cart_pos = len(self.plan.full_path) - 1
        return True

    def start_search_demo(self):
        if self.plan is None and not self.do_plan(animate=False):
            return
        self.mode = "search"
        self.leg_i = 0
        self.reveal = 0.0
        self.hold = 0.0

    def stop_animation(self):
        if self.plan:
            self.cart_pos = len(self.plan.full_path) - 1
        self.mode = "idle"
        self.set_status("Animation skipped.")

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def handle_event(self, e):
        if e.type == pygame.MOUSEMOTION:
            self.hover_product = None
            for name, rect in self.item_rects.items():
                if rect.collidepoint(e.pos):
                    self.hover_product = name
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.click(e.pos)
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_RETURN:
                self.do_plan()
            elif e.key == pygame.K_s:
                self.start_search_demo()
            elif e.key == pygame.K_r:
                self.random_list()
            elif e.key == pygame.K_c:
                self.clear()
            elif e.key == pygame.K_SPACE:
                if self.mode == "search":
                    self._next_leg()
                elif self.mode == "route":
                    self.stop_animation()

    def click(self, pos):
        for name, rect in self.item_rects.items():
            if rect.collidepoint(pos):
                self.toggle_product(name)
                return
        if self.btn_random.hit(pos):
            self.random_list()
        elif self.btn_clear.hit(pos):
            self.clear()
        elif self.btn_plan.hit(pos):
            self.do_plan()
        elif self.btn_search.hit(pos):
            if self.mode == "search":
                self.mode = "idle"
                self.set_status("Search demo stopped.")
            else:
                self.start_search_demo()
        else:
            for b in self.algo_buttons:
                if b.hit(pos) and self.algorithm != b.value:
                    self.algorithm = b.value
                    self._sync_toggles()
                    self.reset_plan()
                    self.set_status(f"Pathfinding set to {b.value}. Press Plan Route.")
            for b in self.method_buttons:
                if b.hit(pos) and self.method != b.value:
                    self.method = b.value
                    self._sync_toggles()
                    self.reset_plan()
                    self.set_status(f"Item order set to {b.value}. Press Plan Route.")

    # ------------------------------------------------------------------
    # Animation update
    # ------------------------------------------------------------------
    def _next_leg(self):
        self.leg_i += 1
        self.reveal = 0.0
        self.hold = 0.0
        if self.leg_i >= len(self.plan.legs):
            self.mode = "idle"
            self.set_status(f"Search demo finished: {self.plan.algorithm} explored "
                            f"{self.plan.explored} cells over {len(self.plan.legs)} legs.", GOOD)

    def update(self, dt):
        self.time += dt
        if self.mode == "route":
            self.cart_pos = min(self.cart_pos + self.cart_speed * dt,
                                len(self.plan.full_path) - 1)
            done = sum(1 for i in self.stop_index[:-1] if i <= self.cart_pos)
            n = len(self.plan.ordered_products)
            if self.cart_pos >= len(self.plan.full_path) - 1:
                self.mode = "idle"
                self.set_status(f"Done! Collected all {n} items and reached the checkout "
                                f"in {self.plan.cost} steps.", GOOD)
            elif done < n:
                self.set_status(f"Walking... next stop {done + 1}/{n}: "
                                f"{self.plan.ordered_products[done].name}", TEXT)
            else:
                self.set_status("All items collected - heading to the checkout.", TEXT)

        elif self.mode == "search":
            leg = self.plan.legs[self.leg_i]
            total = len(leg.explored)
            speed = max(60.0, total / 0.9)        # each leg revealed in ~0.9 s
            if self.reveal < total:
                self.reveal = min(total, self.reveal + speed * dt)
            else:
                self.hold += dt
                if self.hold > 0.45:
                    self._next_leg()
                    return
            names = (["Entrance"] + [p.name for p in self.plan.ordered_products]
                     + ["Checkout"])
            self.set_status(f"{self.plan.algorithm} leg {self.leg_i + 1}/{len(self.plan.legs)}: "
                            f"{names[self.leg_i]} -> {names[self.leg_i + 1]}   |   "
                            f"cells explored {int(self.reveal)}/{total}   |   "
                            f"path {leg.cost} steps   (Space = next leg)", TEXT)

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def draw(self):
        s = self.screen
        s.fill(BG_FLOOR)
        self._draw_map(s)
        if self.mode == "search":
            self._draw_search(s)
        elif self.plan:
            self._draw_route(s)
        self._draw_markers(s)
        self._draw_title(s)
        self._draw_stats(s)
        self._draw_panel(s)

    def _draw_title(self, s):
        pygame.draw.rect(s, DARK, (0, 0, WIDTH, TITLE_H))
        img = self.f_title.render("SmartCart", True, WHITE)
        s.blit(img, (16, (TITLE_H - img.get_height()) // 2))
        sub = self.f_sub.render("AI Supermarket Route Planner   |   BFS  -  DFS  -  A*  -  Hill Climbing",
                                True, (180, 188, 200))
        s.blit(sub, (16 + img.get_width() + 18, (TITLE_H - sub.get_height()) // 2 + 1))

    def _draw_map(self, s):
        st = self.store
        # floor grid
        for r in range(st.rows + 1):
            y = MAP_Y + r * CELL
            pygame.draw.line(s, GRID_LINE, (MAP_X, y), (MAP_X + MAP_W, y))
        for c in range(st.cols + 1):
            x = MAP_X + c * CELL
            pygame.draw.line(s, GRID_LINE, (x, MAP_Y), (x, MAP_Y + MAP_H))

        # shelves
        for (r, c), section in st.section_of.items():
            col = lighter(st_colour(section), 0.15)
            pygame.draw.rect(s, col, cell_rect((r, c)))
        for (r, c), section in st.section_of.items():
            rect = cell_rect((r, c))
            edge = darker(st_colour(section), 0.6)
            for dr, dc, a, b in ((-1, 0, rect.topleft, rect.topright),
                                 (1, 0, rect.bottomleft, rect.bottomright),
                                 (0, -1, rect.topleft, rect.bottomleft),
                                 (0, 1, rect.topright, rect.bottomright)):
                if st.section_of.get((r + dr, c + dc)) != section:
                    pygame.draw.line(s, edge, a, b, 2)
            # back-to-back divider between the two shelf rows of a block
            if st.section_of.get((r + 1, c)) == section:
                pygame.draw.line(s, darker(st_colour(section), 0.85),
                                 rect.bottomleft, rect.bottomright, 1)

        for section, rect in self.section_labels:
            img = self.f_tiny.render(section.upper(), True, WHITE)
            if img.get_width() > rect.width - 4:
                img = pygame.transform.smoothscale(
                    img, (rect.width - 4, int(img.get_height() * (rect.width - 4) / img.get_width())))
            s.blit(img, img.get_rect(center=rect.center))

        # display stands
        from store import DISPLAY_STANDS
        for cell in DISPLAY_STANDS:
            rect = cell_rect(cell).inflate(-6, -6)
            pygame.draw.rect(s, STAND_C, rect, border_radius=4)
            pygame.draw.rect(s, darker(STAND_C), rect, 1, border_radius=4)

        # entrance / checkout
        for cell, colour, tag, label, side in ((st.entrance, ENTRANCE_C, "IN", "Entrance", 1),
                                               (st.checkout, CHECKOUT_C, "OUT", "Checkout", -1)):
            rect = cell_rect(cell)
            pygame.draw.rect(s, colour, rect.inflate(-2, -2), border_radius=5)
            img = self.f_tiny.render(tag, True, WHITE)
            s.blit(img, img.get_rect(center=rect.center))
            lab = self.f_tiny.render(label, True, darker(colour))
            if side > 0:
                s.blit(lab, (rect.right + 6, rect.centery - lab.get_height() // 2))
            else:
                s.blit(lab, (rect.left - 6 - lab.get_width(), rect.centery - lab.get_height() // 2))

    def _draw_markers(self, s):
        """Product markers on the shelves (drawn on top of routes)."""
        picked = self._picked_names()
        for p in self.store.products:
            centre = cell_center(p.shelf_cell)
            if p.name in self.selected:
                num = self.stop_number.get(p.name) if self.plan else None
                fill = WHITE if num else SELECT_C
                if p.name in picked:
                    fill = (187, 247, 208)
                pygame.draw.circle(s, fill, centre, 11)
                pygame.draw.circle(s, DARK, centre, 11, 2)
                if num:
                    img = self.f_tiny.render(str(num), True, DARK)
                    s.blit(img, img.get_rect(center=centre))
                # small dot where the shopper stands to pick it
                pygame.draw.circle(s, darker(p.colour, 0.7), cell_center(p.pickup_cell), 4)
            else:
                pygame.draw.circle(s, lighter(p.colour, 0.55), centre, 5)
                pygame.draw.circle(s, darker(p.colour, 0.6), centre, 5, 1)

        # pulsing ring around the product the mouse is pointing at in the list
        if self.hover_product:
            p = self.store.by_name[self.hover_product]
            radius = 15 + 3 * math.sin(self.time * 8)
            pygame.draw.circle(s, ACCENT, cell_center(p.shelf_cell), int(radius), 3)

    def _picked_names(self):
        if not self.plan or self.mode == "search":
            return set()
        return {p.name for p, idx in zip(self.plan.ordered_products, self.stop_index)
                if idx <= self.cart_pos}

    def _draw_route(self, s):
        path = self.plan.full_path
        pts = [cell_center(c) for c in path]
        if len(pts) > 1:
            pygame.draw.lines(s, ROUTE_LIGHT, False, pts, 3)
        k = int(self.cart_pos)
        travelled = pts[:k + 1]
        frac = self.cart_pos - k
        if k + 1 < len(pts):
            a, b = pts[k], pts[k + 1]
            cart = (a[0] + (b[0] - a[0]) * frac, a[1] + (b[1] - a[1]) * frac)
        else:
            cart = pts[-1]
        if len(travelled) > 1:
            pygame.draw.lines(s, ROUTE, False, travelled + [cart], 4)
        self._draw_cart(s, cart)

    def _draw_cart(self, s, pos):
        x, y = int(pos[0]), int(pos[1])
        pygame.draw.circle(s, WHITE, (x, y), 13)
        pygame.draw.circle(s, DARK, (x, y), 13, 2)
        basket = [(x - 7, y - 5), (x + 7, y - 5), (x + 5, y + 2), (x - 5, y + 2)]
        pygame.draw.polygon(s, ACCENT, basket)
        pygame.draw.line(s, DARK, (x - 9, y - 7), (x - 7, y - 5), 2)
        pygame.draw.circle(s, DARK, (x - 4, y + 6), 2)
        pygame.draw.circle(s, DARK, (x + 4, y + 6), 2)

    def _draw_search(self, s):
        plan = self.plan
        # paths of legs already finished
        for leg in plan.legs[:self.leg_i]:
            pts = [cell_center(c) for c in leg.path]
            if len(pts) > 1:
                pygame.draw.lines(s, ROUTE_LIGHT, False, pts, 3)
        leg = plan.legs[self.leg_i]
        k = int(self.reveal)
        overlay = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
        overlay.fill((*EXPLORED, 200))
        for cell in leg.explored[:k]:
            s.blit(overlay, cell_rect(cell))
        for cell in leg.explored[max(0, k - 6):k]:          # newest cells
            pygame.draw.rect(s, FRONTIER, cell_rect(cell).inflate(-6, -6), border_radius=3)
        # start and goal of this leg
        pygame.draw.rect(s, ENTRANCE_C, cell_rect(leg.path[0]).inflate(-4, -4), 3, border_radius=4)
        pygame.draw.rect(s, ROUTE, cell_rect(leg.path[-1]).inflate(-4, -4), 3, border_radius=4)
        if k >= len(leg.explored):
            pts = [cell_center(c) for c in leg.path]
            if len(pts) > 1:
                pygame.draw.lines(s, ROUTE, False, pts, 4)

    def _draw_stats(self, s):
        rect = pygame.Rect(0, STATS_Y, MAP_W, STATS_H)
        pygame.draw.rect(s, WHITE, rect)
        pygame.draw.line(s, BORDER, rect.topleft, rect.topright, 1)
        x, y = 16, STATS_Y + 10

        if self.plan:
            p = self.plan
            parts = [(f"{p.algorithm}  +  {p.method}", True),
                     (f"Route: {p.cost} steps", True),
                     (f"Cells explored (route legs): {p.explored}", False),
                     (f"Searches: {p.searches}", False),
                     (f"Time: {p.total_ms:.1f} ms", False)]
        else:
            parts = [("No route planned yet", True),
                     (f"Pathfinding: {self.algorithm}", False),
                     (f"Item order: {self.method}", False),
                     (f"Items on list: {len(self.selected)}", False)]
        self._blit_parts(s, parts, x, y)

        y += 22
        if self.plan:
            p = self.plan
            if p.method == "List order":
                line = [("Baseline: items visited in the order they were added (no optimisation)", False)]
            else:
                line = [(f"List order: {p.list_cost} steps", False),
                        (f"Saved: {p.list_cost - p.cost} steps ({p.saving_pct:.1f}%)", True),
                        (f"Improving swaps: {p.hc.moves}", False),
                        (f"Neighbours checked: {p.hc.evaluations}", False)]
                if p.method == "HC + Restarts":
                    line.append((f"Restarts: {len(p.hc.runs)}", False))
            self._blit_parts(s, line, x, y,
                             colour_bold=GOOD if p.method != "List order" else TEXT)
        else:
            img = self.f_stats.render("Shortcuts: Enter = plan   S = show search   R = random   "
                                      "C = clear   Space = skip", True, MUTED)
            s.blit(img, (x, y))

        y += 24
        img = self.f_stats_b.render(self.status, True, self.status_colour)
        s.blit(img, (x, y))

    def _blit_parts(self, s, parts, x, y, colour_bold=TEXT):
        for i, (text, bold) in enumerate(parts):
            if i:
                sep = self.f_stats.render("   |   ", True, BORDER)
                s.blit(sep, (x, y))
                x += sep.get_width()
            font = self.f_stats_b if bold else self.f_stats
            img = font.render(text, True, colour_bold if bold and i else TEXT)
            s.blit(img, (x, y))
            x += img.get_width()

    def _draw_panel(self, s):
        rect = pygame.Rect(PANEL_X, MAP_Y, PANEL_W, HEIGHT - MAP_Y)
        pygame.draw.rect(s, PANEL_BG, rect)
        pygame.draw.line(s, BORDER, rect.topleft, rect.bottomleft, 1)
        mouse = pygame.mouse.get_pos() if pygame.display.get_init() else (-1, -1)

        x0 = PANEL_X + 14
        head = self.f_head.render("SHOPPING LIST", True, MUTED)
        s.blit(head, (x0, MAP_Y + 12))
        cnt = self.f_head.render(f"{len(self.selected)} selected", True, ACCENT)
        s.blit(cnt, (PANEL_X + PANEL_W - 14 - cnt.get_width(), MAP_Y + 12))

        picked = self._picked_names()
        for p in self.store.products:
            r = self.item_rects[p.name]
            on = p.name in self.selected
            if p.name == self.hover_product:
                pygame.draw.rect(s, ACCENT_LIGHT, r, border_radius=4)
            box = pygame.Rect(r.x + 3, r.y + 3, 13, 13)
            if on:
                pygame.draw.rect(s, p.colour, box, border_radius=3)
                pygame.draw.lines(s, WHITE, False,
                                  [(box.x + 3, box.y + 7), (box.x + 5, box.y + 10),
                                   (box.x + 10, box.y + 3)], 2)
            else:
                pygame.draw.rect(s, WHITE, box, border_radius=3)
                pygame.draw.rect(s, p.colour, box, 2, border_radius=3)
            colour = MUTED if p.name in picked else TEXT
            img = self.f_item.render(p.name, True, colour)
            tx = box.right + 6
            s.blit(img, (tx, r.y + (r.height - img.get_height()) // 2))
            if p.name in picked:
                yy = r.y + r.height // 2
                pygame.draw.line(s, MUTED, (tx, yy), (tx + img.get_width(), yy), 1)
            if on and self.plan and p.name in self.stop_number:
                num = str(self.stop_number[p.name])
                badge = pygame.Rect(0, 0, 18, 15)
                badge.midright = (r.right - 2, r.centery)
                pygame.draw.rect(s, DARK, badge, border_radius=7)
                nimg = self.f_tiny.render(num, True, WHITE)
                s.blit(nimg, nimg.get_rect(center=badge.center))

        self.btn_random.draw(s, self.f_btn, self.btn_random.hit(mouse))
        self.btn_clear.draw(s, self.f_btn, self.btn_clear.hit(mouse))

        s.blit(self.f_label.render("PATHFINDING  (stop to stop)", True, MUTED), (x0, self.path_label_y))
        for b in self.algo_buttons:
            b.draw(s, self.f_btn, b.hit(mouse))
        s.blit(self.f_label.render("ITEM ORDER", True, MUTED), (x0, self.order_label_y))
        for b in self.method_buttons:
            b.draw(s, self.f_btn_small, b.hit(mouse))

        self.btn_plan.draw(s, self.f_btn, self.btn_plan.hit(mouse))
        self.btn_search.label = "Stop Search Demo" if self.mode == "search" else "Show Search"
        self.btn_search.draw(s, self.f_btn, self.btn_search.hit(mouse))


def st_colour(section):
    from store import SECTION_COLOURS
    return SECTION_COLOURS[section]
