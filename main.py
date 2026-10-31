"""Detyra 1 - Uninformed search techniques.

Run one problem with default settings, or run each module directly for more options:
    python social_golfers.py --help
    python sudoku.py --help
    python latin_square.py --help
"""
import latin_square
import social_golfers
import sudoku


def main():
    print("1. Social Golfers (DFS + backtracking)")
    print("2. Sudoku (BFS + backtracking)")
    print("3. Latin Square (IDDFS + backtracking)")
    choice = input("Choose a problem: ").strip()
    if choice == "1":
        weeks = input("Weeks (empty = search for the maximum): ").strip()
        if weeks:
            social_golfers.run(8, 4, int(weeks), time_limit=60)
        else:
            social_golfers.run_max_weeks(8, 4, time_limit=60)
    elif choice == "2":
        level = input("Level (easy / medium / hard): ").strip().lower()
        sudoku.run(level, sudoku.PUZZLES[level])
    elif choice == "3":
        latin_square.run(int(input("n: ")))
    else:
        print("Unknown choice.")


if __name__ == "__main__":
    main()
