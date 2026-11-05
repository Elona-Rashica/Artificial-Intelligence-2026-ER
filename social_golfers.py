"""Social Golfers Problem - Depth First Search (DFS) with backtracking.

Model
-----
n = g * p golfers (0 .. n-1) play once a week, always in g groups of p.
Can they play for w weeks so that no two golfers play in the same group more than once?

Representation:
    schedule[week][group] = list of the p golfers in that group.
Variables:
    the slots (week, group, position), w * g * p of them, filled in this order
    (one variable per level of the search tree).
Domain:
    {0, ..., n-1} for every slot.
Hard constraints:
    1. every golfer plays exactly once in every week;
    2. two golfers share a group at most once over all weeks.
Symmetry breaking (removes schedules that are the same up to renaming groups / reordering
a group, it is not a heuristic):
    golfers inside a group are in increasing order and the groups of a week are ordered by
    their first golfer, so the first slot of a group always gets the smallest golfer that
    is still free in that week.

Search problem:
    initial state: the empty schedule, no slot assigned
    actions:       put a golfer into the next free slot (week, group, position)
    goal test:     all w * g * p slots filled without breaking a constraint
    path cost:     not relevant, every solution is at depth w * g * p

Objective function:
    f(S) = sum over all pairs {i, j} of max(0, meetings(i, j) - 1)
    S is a solution when f(S) = 0 (and every week is a partition of the golfers).
    The question "for how many weeks?" is the optimization version:
    maximize w such that a schedule S with f(S) = 0 exists (upper bound (n-1) / (p-1)).

Landscape (size of the search space):
    naive (every golfer picks one of g groups each week):  g^(n*w)
    each week a partition of n golfers into g groups of p:  (n! / ((p!)^g * g!))^w
"""
import argparse
import sys
import time
from itertools import combinations
from math import factorial

from common import sci, tree_nodes


class SearchTimeout(Exception):
    pass


class SocialGolfers:
    def __init__(self, groups, size, weeks):
        self.g = groups
        self.p = size
        self.w = weeks
        self.n = groups * size
        self.nodes = 0

    def solve(self, time_limit=None):
        """Return the schedule found by DFS, None if none exists, raise SearchTimeout."""
        self.schedule = [[[] for _ in range(self.g)] for _ in range(self.w)]
        self.used = [0] * self.w  # bitmask of golfers already placed in each week
        self.met = [0] * self.n   # bitmask of golfers each golfer has already played with
        self.nodes = 0
        self.deadline = time.time() + time_limit if time_limit else None
        sys.setrecursionlimit(max(1000, self.w * self.n + 100))
        return self.schedule if self._dfs(0) else None

    def _dfs(self, slot):
        self.nodes += 1
        if slot == self.w * self.n:
            return True
        if self.deadline and self.nodes % 20000 == 0 and time.time() > self.deadline:
            raise SearchTimeout

        week, rest = divmod(slot, self.n)
        group, pos = divmod(rest, self.p)
        members = self.schedule[week][group]
        used = self.used[week]

        if pos == 0:
            first_free = (~used & (used + 1)).bit_length() - 1
            candidates = [first_free]
        else:
            candidates = range(members[-1] + 1, self.n)

        group_mask = 0
        for m in members:
            group_mask |= 1 << m

        for c in candidates:
            # backtracking: skip values that already violate a constraint
            if used >> c & 1 or self.met[c] & group_mask:
                continue
            members.append(c)
            self.used[week] |= 1 << c
            for m in members[:-1]:
                self.met[m] |= 1 << c
                self.met[c] |= 1 << m

            if self._dfs(slot + 1):
                return True

            members.pop()
            self.used[week] &= ~(1 << c)
            for m in members:
                self.met[m] &= ~(1 << c)
                self.met[c] &= ~(1 << m)
        return False


def objective(schedule):
    """f(S) = sum over pairs of max(0, meetings - 1); 0 means a valid schedule."""
    meetings = {}
    for week in schedule:
        for group in week:
            for pair in combinations(sorted(group), 2):
                meetings[pair] = meetings.get(pair, 0) + 1
    return sum(max(0, m - 1) for m in meetings.values())


def is_partition(schedule, n):
    return all(sorted(x for group in week for x in group) == list(range(n)) for week in schedule)


def landscape(g, p, w):
    n = g * p
    per_week = factorial(n) // (factorial(p) ** g * factorial(g))
    return {
        "naive g^(n*w)": g ** (n * w),
        "partitions per week n!/((p!)^g g!)": per_week,
        "partitions for w weeks": per_week ** w,
        "worst-case DFS tree nodes (b=n, d=n*w)": tree_nodes(n, n * w),
    }


def print_schedule(schedule):
    g = len(schedule[0])
    print("        | " + " | ".join(f"Group {i + 1:<4}" for i in range(g)))
    for i, week in enumerate(schedule):
        print(f"Week {i + 1:<2} | " + " | ".join(f"{','.join(map(str, grp)):<10}" for grp in week))


def run(g, p, w, time_limit):
    n = g * p
    print(f"Social Golfers: {n} golfers, {g} groups of {p}, {w} weeks")
    print(f"Upper bound on weeks: floor((n-1)/(p-1)) = {(n - 1) // (p - 1)}")
    print("Landscape:")
    for name, value in landscape(g, p, w).items():
        print(f"  {name}: {sci(value)}")

    solver = SocialGolfers(g, p, w)
    start = time.time()
    try:
        schedule = solver.solve(time_limit)
    except SearchTimeout:
        print(f"DFS stopped after {time_limit}s ({solver.nodes} nodes), no schedule found yet.")
        return None
    elapsed = time.time() - start

    if schedule is None:
        print(f"No schedule exists (whole tree searched, {solver.nodes} nodes, {elapsed:.2f}s).")
        return None
    print(f"Found with DFS + backtracking: {solver.nodes} nodes, {elapsed:.2f}s")
    print_schedule(schedule)
    print(f"Objective f(S) = {objective(schedule)}, every week a partition: {is_partition(schedule, n)}")
    return schedule


def run_max_weeks(g, p, time_limit):
    """Increase w until DFS cannot find a schedule within the time limit."""
    best = 0
    for w in range(1, (g * p - 1) // (p - 1) + 1):
        print()
        if run(g, p, w, time_limit) is None:
            break
        best = w
    print(f"\nMost weeks found: {best}")


def main():
    parser = argparse.ArgumentParser(description="Social Golfers Problem with DFS + backtracking")
    parser.add_argument("-g", "--groups", type=int, default=8)
    parser.add_argument("-p", "--size", type=int, default=4)
    parser.add_argument("-w", "--weeks", type=int, help="number of weeks; omit to search for the maximum")
    parser.add_argument("-t", "--time-limit", type=float, default=60, help="seconds per run")
    args = parser.parse_args()
    if args.weeks:
        run(args.groups, args.size, args.weeks, args.time_limit)
    else:
        run_max_weeks(args.groups, args.size, args.time_limit)


if __name__ == "__main__":
    main()
