"""Search trees for 8-Puzzle, Missionaries and Cannibals and Rotating Workforce Scheduling.

The trees are only drawn partly, to show how a search tree expands, not to solve the problems:
    - every node is expanded down to `full_depth` (breadth: all children of every node);
    - below that only one branch is followed down to `path_depth` (depth: one path), its
      other children are generated but not expanded (the frontier);
    - nodes that break a constraint (dead ends) and states that are already on the path
      from the root (repeated states) are never expanded.

Output: one SVG per problem in the search_trees/ folder (open them in a browser).
"""
import os
from collections import deque
from html import escape

OUT_DIR = "search_trees"


# --------------------------------------------------------------------------- 8-Puzzle

class EightPuzzle:
    title = "8-Puzzle"
    file = "8_puzzle.svg"
    start = (1, 3, 6, 5, 0, 2, 4, 7, 8)
    goal = (1, 2, 3, 4, 5, 6, 7, 8, 0)
    full_depth = 2
    path_depth = 4
    description = [
        "State: positions of the 8 tiles and the blank (_) on a 3x3 board.",
        "Initial state: the board on top.   Goal: 1 2 3 / 4 5 6 / 7 8 _",
        "Actions: move the blank Up, Down, Left or Right (b <= 4).   Path cost: 1 per move.",
        "Full tree to depth 2, then one branch (towards the goal) to depth 4.",
    ]
    moves = [("Up", -3), ("Down", 3), ("Left", -1), ("Right", 1)]

    def successors(self, s):
        i = s.index(0)
        for name, d in self.moves:
            if (name == "Up" and i < 3) or (name == "Down" and i > 5) \
                    or (name == "Left" and i % 3 == 0) or (name == "Right" and i % 3 == 2):
                continue
            t = list(s)
            t[i], t[i + d] = t[i + d], t[i]
            yield name, tuple(t)

    def check(self, s):
        return ("goal", "goal") if s == self.goal else ("ok", "")

    def render(self, s):
        cells = [str(x) if x else "_" for x in s]
        return [" ".join(cells[r * 3:r * 3 + 3]) for r in range(3)]


# --------------------------------------------------------------------------- Missionaries and Cannibals

class MissionariesCannibals:
    title = "Missionaries and Cannibals"
    file = "missionaries_cannibals.svg"
    start = (3, 3, 1)  # missionaries on the left bank, cannibals on the left bank, boat on the left
    goal = (0, 0, 0)
    full_depth = 2
    path_depth = 5
    description = [
        "State: (M, C, B) = missionaries and cannibals on the left bank, B = boat side [B].",
        "Initial state: (3, 3, left).   Goal: (0, 0, right), everyone on the right bank.",
        "Actions: the boat carries 1M, 2M, 1C, 2C or 1M 1C to the other bank (b <= 5).",
        "Constraint: missionaries may never be outnumbered by cannibals on a bank.",
        "Full tree to depth 2, then one branch (towards the goal) to depth 5.",
    ]
    loads = [(1, 0), (2, 0), (0, 1), (0, 2), (1, 1)]

    def successors(self, s):
        m, c, b = s
        for dm, dc in self.loads:
            # people on the boat's bank must be enough for the load
            if b and (dm > m or dc > c) or not b and (dm > 3 - m or dc > 3 - c):
                continue
            sign = -1 if b else 1
            load = " ".join(f"{k}{x}" for k, x in ((dm, "M"), (dc, "C")) if k)
            yield (f"{load} →" if b else f"← {load}"), (m + sign * dm, c + sign * dc, 1 - b)

    def check(self, s):
        m, c, _ = s
        if 0 < m < c or 0 < 3 - m < 3 - c:
            return "dead", "M outnumbered"
        return ("goal", "goal") if s == self.goal else ("ok", "")

    def render(self, s):
        m, c, b = s
        return [f"L {m}M {c}C {'[B]' if b else '   '}",
                f"R {3 - m}M {3 - c}C {'   ' if b else '[B]'}"]


# --------------------------------------------------------------------------- Rotating Workforce Scheduling

class RotatingWorkforce:
    title = "Rotating Workforce Scheduling"
    file = "rotating_workforce.svg"
    employees = 3
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    shifts = ["D", "N", "-"]
    start = (None,) * 21  # cells in the order Mon E1, Mon E2, Mon E3, Tue E1, ...
    goal = None
    full_depth = 1
    path_depth = 99  # follow the DFS branch until it reaches a dead end
    description = [
        "Small instance: 3 employees (rows E1-E3, each row is one week of the rotation), 7 days,",
        "shifts D (day), N (night), - (day off).",
        "Variables: the 21 cells, filled day by day.  Domain: {D, N, -}.  Initial state: empty schedule.",
        "Constraints: every day exactly 1 D, 1 N, 1 off;  N may not be followed by D;",
        "at most 3 working days in a row.   Goal: all 21 cells filled without breaking a constraint.",
        "DFS with backtracking: the leftmost valid child is always expanded first, until a dead end.",
    ]

    def successors(self, s):
        i = s.index(None)
        day, emp = divmod(i, self.employees)
        for v in self.shifts:
            t = list(s)
            t[i] = v
            yield f"{self.days[day]} E{emp + 1} = {v}", tuple(t)

    def check(self, s):
        i = (s.index(None) if None in s else len(s)) - 1  # the cell assigned last
        day, emp = divmod(i, self.employees)
        v = s[i]
        if sum(s[day * self.employees + e] == v for e in range(self.employees)) > 1:
            return "dead", "day needs 1 D, 1 N, 1 off"
        prev = [s[(day - k) * self.employees + emp] for k in range(1, 4) if day - k >= 0]
        if v == "D" and prev and prev[0] == "N":
            return "dead", "N followed by D"
        if v != "-" and len(prev) == 3 and "-" not in prev:
            return "dead", "> 3 work days in a row"
        return ("goal", "goal") if None not in s else ("ok", "")

    def render(self, s):
        lines = ["   " + " ".join(d[0] for d in self.days)]
        for e in range(self.employees):
            row = [s[d * self.employees + e] or "." for d in range(len(self.days))]
            lines.append(f"E{e + 1} " + " ".join(row))
        return lines


# --------------------------------------------------------------------------- building the tree

class Node:
    def __init__(self, lines, action=None, status="ok", note=""):
        self.lines = lines
        self.action = action
        self.status = status  # ok (expanded), goal, dead, repeated, frontier
        self.note = note
        self.children = []
        self.on_path = False


def solution_path(problem):
    """Actions of a shortest solution (BFS), used to choose the branch to follow."""
    parent = {problem.start: None}
    queue = deque([problem.start])
    while queue:
        s = queue.popleft()
        if s == problem.goal:
            path = []
            while parent[s]:
                s, action = parent[s]
                path.append(action)
            return path[::-1]
        for action, t in problem.successors(s):
            if t not in parent and problem.check(t)[0] != "dead":
                parent[t] = (s, action)
                queue.append(t)
    return []


def build(problem):
    path = solution_path(problem) if problem.goal else None
    root = Node(problem.render(problem.start))
    root.on_path = True
    expand(problem, root, problem.start, {problem.start}, 0, path)
    return root


def expand(problem, node, state, ancestors, depth, path):
    children = []
    for action, child in problem.successors(state):
        status, note = problem.check(child)
        if status == "ok" and child in ancestors:
            status, note = "repeated", "repeated state"
        cnode = Node(problem.render(child), action, status, note)
        node.children.append(cnode)
        children.append((cnode, child))

    valid = [(c, s) for c, s in children if c.status == "ok"]
    if not valid and all(c.status == "dead" for c in node.children):
        node.note = "dead end: backtrack"
        node.status = "deadend"
        return

    if path is not None:  # follow the solution path
        chosen = next((c for c, _ in valid if depth < len(path) and c.action == path[depth]), None)
    else:  # DFS: leftmost valid child
        chosen = valid[0][0] if valid else None

    for cnode, child in valid:
        on_path = node.on_path and cnode is chosen
        cnode.on_path = on_path
        if depth + 1 < problem.full_depth or (on_path and depth + 1 < problem.path_depth):
            expand(problem, cnode, child, ancestors | {child}, depth + 1, path)
        else:
            cnode.status = "frontier"


# --------------------------------------------------------------------------- layout and SVG

CHAR_W = 7.8   # width of one monospace character at 13px
LINE_H = 16
PAD = 8
H_GAP = 14     # horizontal gap between neighbouring subtrees
V_GAP = 56     # vertical gap between levels (room for the action labels)

STYLE = {
    "ok":       ("#ffffff", "#334155", ""),
    "goal":     ("#dcfce7", "#16a34a", ""),
    "dead":     ("#fee2e2", "#dc2626", ""),
    "deadend":  ("#fff7ed", "#ea580c", ""),
    "repeated": ("#f1f5f9", "#94a3b8", "4 3"),
    "frontier": ("#ffffff", "#64748b", "4 3"),
}
LEGEND = [
    ("ok", "expanded"), ("frontier", "generated, not expanded"), ("dead", "breaks a constraint"),
    ("repeated", "repeated state"), ("deadend", "all children fail: backtrack"), ("goal", "goal"),
]


def measure(node):
    text = node.lines + ([node.note] if node.note else [])
    node.w = max(len(t) for t in text) * CHAR_W + 2 * PAD
    node.h = len(text) * LINE_H + 2 * PAD
    for c in node.children:
        measure(c)


def layout(node):
    """Place subtrees as close as possible (compare their left/right outline per level)."""
    if not node.children:
        node.contour = [(-node.w / 2, node.w / 2)]
        return
    acc, offsets = None, []
    for c in node.children:
        layout(c)
        if acc is None:
            off, acc = 0, list(c.contour)
        else:
            off = max(acc[d][1] - c.contour[d][0]
                      for d in range(min(len(acc), len(c.contour)))) + H_GAP
            for d, (l, r) in enumerate(c.contour):
                if d < len(acc):
                    acc[d] = (min(acc[d][0], l + off), max(acc[d][1], r + off))
                else:
                    acc.append((l + off, r + off))
        offsets.append(off)
    mid = (offsets[0] + offsets[-1]) / 2
    for c, off in zip(node.children, offsets):
        c.dx = off - mid
    node.contour = [(-node.w / 2, node.w / 2)] + [(l - mid, r - mid) for l, r in acc]


def place(node, x, depth, level_h, out):
    node.x, node.y = x, depth * level_h
    out.append((node, depth))
    for c in node.children:
        place(c, x + c.dx, depth + 1, level_h, out)


def text_el(x, y, s, size=13, anchor="middle", weight="normal", color="#0f172a", mono=True):
    family = "Consolas, 'Courier New', monospace" if mono else "Segoe UI, Arial, sans-serif"
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}" '
            f'xml:space="preserve">{escape(s)}</text>')


def node_el(node, ox, oy):
    fill, stroke, dash = STYLE[node.status]
    x, y = ox + node.x - node.w / 2, oy + node.y
    width = 2.2 if node.on_path else 1.3
    parts = [f'<rect x="{x:.1f}" y="{y:.1f}" width="{node.w:.1f}" height="{node.h:.1f}" rx="6" '
             f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"'
             + (f' stroke-dasharray="{dash}"' if dash else "") + "/>"]
    ty = y + PAD + LINE_H - 4
    for line in node.lines:
        parts.append(text_el(ox + node.x, ty, line))
        ty += LINE_H
    if node.note:
        parts.append(text_el(ox + node.x, ty, node.note, size=11, color=stroke, mono=False))
    return "\n".join(parts)


def edge_el(parent, child, ox, oy):
    x1, y1 = ox + parent.x, oy + parent.y + parent.h
    x2, y2 = ox + child.x, oy + child.y
    color = "#2563eb" if child.on_path and parent.on_path else "#94a3b8"
    width = 2.2 if child.on_path and parent.on_path else 1.2
    lx, ly = x1 + (x2 - x1) * 0.62, y1 + (y2 - y1) * 0.62
    label_w = len(child.action) * 6.6 + 8
    return "\n".join([
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}"/>',
        f'<rect x="{lx - label_w / 2:.1f}" y="{ly - 9:.1f}" width="{label_w:.1f}" height="15" rx="3" fill="#ffffff" opacity="0.9"/>',
        text_el(lx, ly + 3, child.action, size=11, color="#1e3a8a", mono=False),
    ])


def render_svg(problem, root):
    measure(root)
    layout(root)
    nodes = []
    level_h = max_h(root) + V_GAP
    place(root, 0, 0, level_h, nodes)

    left = min(n.x - n.w / 2 for n, _ in nodes)
    right = max(n.x + n.w / 2 for n, _ in nodes)
    depth_max = max(d for _, d in nodes)
    margin = 70  # room for the depth labels on the left

    header = [text_el(20, 34, f"Search tree: {problem.title}", size=20, anchor="start",
                      weight="bold", mono=False)]
    y = 58
    for line in problem.description:
        header.append(text_el(20, y, line, size=13, anchor="start", color="#334155", mono=False))
        y += 19
    y += 8
    lx = 20
    present = {n.status for n, _ in nodes}
    for status, label in LEGEND:
        if status not in present:
            continue
        fill, stroke, dash = STYLE[status]
        header.append(f'<rect x="{lx}" y="{y - 12}" width="22" height="15" rx="3" fill="{fill}" '
                      f'stroke="{stroke}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
        header.append(text_el(lx + 28, y, label, size=12, anchor="start", mono=False))
        lx += 40 + len(label) * 6.6
    header.append(f'<line x1="{lx + 4}" y1="{y - 4}" x2="{lx + 30}" y2="{y - 4}" stroke="#2563eb" stroke-width="2.2"/>')
    header.append(text_el(lx + 36, y, "followed branch", size=12, anchor="start", mono=False))
    header_w = lx + 160

    oy = y + 40
    ox = margin - left
    width = max(right - left + margin + 30, header_w)
    height = oy + depth_max * level_h + max_h(root) + 30

    body = []
    for d in range(depth_max + 1):
        body.append(text_el(14, oy + d * level_h + 20, f"depth {d}", size=11, anchor="start",
                            color="#64748b", mono=False))
    for n, _ in nodes:
        for c in n.children:
            body.append(edge_el(n, c, ox, oy))
    for n, _ in nodes:
        body.append(node_el(n, ox, oy))

    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
            f'viewBox="0 0 {width:.0f} {height:.0f}">\n'
            f'<rect width="100%" height="100%" fill="#ffffff"/>\n'
            + "\n".join(header + body) + "\n</svg>\n")


def max_h(node):
    return max([node.h] + [max_h(c) for c in node.children])


def count(node):
    return 1 + sum(count(c) for c in node.children)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for problem in (EightPuzzle(), MissionariesCannibals(), RotatingWorkforce()):
        root = build(problem)
        path = os.path.join(OUT_DIR, problem.file)
        with open(path, "w", encoding="utf-8") as f:
            f.write(render_svg(problem, root))
        print(f"{problem.title}: {count(root)} nodes -> {path}")


if __name__ == "__main__":
    main()
