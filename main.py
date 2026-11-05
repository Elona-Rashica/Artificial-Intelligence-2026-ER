"""Detyra 1 - Uninformed search techniques.

Run one problem with default settings, or run each module directly for more options:
    python social_golfers.py --help
    python sudoku.py --help
    python latin_square.py --help
    python search_trees.py
"""
import latin_square
import search_trees
import social_golfers
import sudoku


def main():
    print("1. Social Golfers (DFS + backtracking)")
    print("2. Sudoku (BFS + backtracking)")
    print("3. Latin Square (IDDFS and backtracking)")
    print("4. Search trees (8-Puzzle, Missionaries and Cannibals, Rotating Workforce) as SVG")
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
    else:
        print("Unknown choice.")


if __name__ == "__main__":
    main()
