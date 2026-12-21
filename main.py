"""Detyra 1 - Uninformed search techniques.
Detyra 2 - Informed search (A*), SAT, Constraint Programming, metaheuristics.
Detyra 3 - Game theory: MiniMax and Alpha-Beta pruning on a chess endgame.

Run one problem with default settings, or run each module directly for more options:
    python social_golfers.py --help
    python sudoku.py --help
    python latin_square.py --help
    python search_trees.py
    python blocked_queens.py --help
    python guest_seating_sat.py --help
    python killer_sudoku.py --help
    python torso_decomposition.py --help
    python torso_hill_climbing.py --help
    python torso_nsga2.py --help
    python chess_minimax.py --help
"""
import blocked_queens
import chess_minimax
import guest_seating_sat
import killer_sudoku
import latin_square
import search_trees
import social_golfers
import sudoku
import torso_decomposition
import torso_hill_climbing
import torso_nsga2


def main():
    print("1. Social Golfers (DFS + backtracking)")
    print("2. Sudoku (BFS + backtracking)")
    print("3. Latin Square (IDDFS and backtracking)")
    print("4. Search trees (8-Puzzle, Missionaries and Cannibals, Rotating Workforce) as SVG")
    print("--- Detyra 2 ---")
    print("5. Blocked N-Queens (A* with heuristics)")
    print("6. Seating guests at tables (SAT formula + DPLL)")
    print("7. Killer Sudoku (CSP)")
    print("8. Torso decompositions (simulated annealing)")
    print("9. Torso decompositions: hill climbing on a small graph vs the exact optimum")
    print("10. Torso decompositions (NSGA-II with OX crossover)")
    print("--- Detyra 3 ---")
    print("11. Chess endgame: MiniMax vs Alpha-Beta pruning")
    choice = input("Choose a problem: ").strip()
    if choice == "1":
        weeks = input("Weeks (empty = search for the maximum): ").strip()
        if weeks:
            social_golfers.run(8, 4, int(weeks), time_limit=60)
        else:
            social_golfers.run_max_weeks(8, 4, time_limit=60)
    elif choice == "2":
        level = input("Level (easy / medium / hard): ").strip().lower()
        if level in sudoku.PUZZLES:
            sudoku.run(level, sudoku.PUZZLES[level])
        else:
            print("Unknown level.")
    elif choice == "3":
        latin_square.run(int(input("n: ")))
    elif choice == "4":
        search_trees.main()
    elif choice == "5":
        n = input("N (empty = the example and random boards 8..20): ").strip()
        if n:
            problem = blocked_queens.BlockedQueens.random(int(n), 0.15, seed=int(n))
            blocked_queens.run(problem, f"random (seed {n})", show_board=int(n) <= 30)
        else:
            blocked_queens.run(blocked_queens.BlockedQueens.from_asp(blocked_queens.EXAMPLE), "example")
            for n in (8, 12, 16, 20):
                problem = blocked_queens.BlockedQueens.random(n, 0.15, seed=n)
                blocked_queens.run(problem, f"random (seed {n})", show_board=n <= 12)
    elif choice == "6":
        guest_seating_sat.run(seed=1, apart_pairs=200, together_pairs=30)
    elif choice == "7":
        level = input("Level (easy / hard): ").strip().lower()
        if level in killer_sudoku.PUZZLES:
            killer_sudoku.run(level, *killer_sudoku.PUZZLES[level])
        else:
            print("Unknown level.")
    elif choice == "8":
        level = input("Graph (easy / medium / hard): ").strip().lower()
        if level in torso_decomposition.PROBLEMS:
            torso_decomposition.run(f"data/torso/{level}.gr", 60, 0, None,
                                    torso_decomposition.PROBLEMS[level])
        else:
            print("Unknown graph.")
    elif choice == "9":
        n = input("Vertices n (empty = 16, at most 18 for the exact optimum): ").strip()
        restarts = input("Random restarts (empty = 20): ").strip()
        torso_hill_climbing.run(int(n or 16), 24, 1, int(restarts or 20), "data/torso/small.gr")
    elif choice == "10":
        level = input("Graph (small / easy / medium / hard): ").strip().lower()
        if level in ("small", *torso_decomposition.PROBLEMS):
            seconds = input("Time limit in seconds (empty = 60): ").strip()
            generations = 100 if level == "small" else 100_000      # small: like hill climbing
            torso_nsga2.run(f"data/torso/{level}.gr", 50, generations, float(seconds or 60), 1,
                            "random" if level == "small" else "mixed", 0.9, 0.5, 0.3,
                            "results", 10)
        else:
            print("Unknown graph.")
    elif choice == "11":
        depth = int(input("Deepest search depth (empty = 4): ").strip() or 4)
        for side in ("w", "b"):
            fen = chess_minimax.START_FEN.replace(" w ", f" {side} ")
            chess_minimax.analyse(fen, depth, min(depth, 4))
    else:
        print("Unknown choice.")


if __name__ == "__main__":
    main()
