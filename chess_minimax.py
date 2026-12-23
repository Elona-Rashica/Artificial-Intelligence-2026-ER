"""Chess endgame - MiniMax and Alpha-Beta pruning (AIMA chapter 5, adversarial search).

Game (AIMA 5.1)
---------------
    S0           the start position, given as FEN:  8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8
                 analysed twice: White to move ("w") and Black to move ("b")
    PLAYER(s)    White = MAX, Black = MIN; all scores are from White's point of view
    ACTIONS(s)   the legal chess moves (own move generator, checked with perft below)
    RESULT(s,a)  make the move on the board (make / unmake, no copies)
    TERMINAL(s)  checkmate, stalemate, repetition of a position, 50-move rule
    UTILITY(s)   +/-(MATE - ply) for a mate (a quicker mate is worth more), 0 for a draw

Cutoff (AIMA 5.4.2): the tree is cut at a fixed depth d (in plies). A position at the
cutoff that is not terminal gets the heuristic EVAL(s) instead of its true utility.

Evaluation function EVAL(s) (AIMA 5.4.1), a weighted sum of features, in centipawns
(100 = one pawn), White minus Black:
    1. material      P 100, N 320, B 330, R 500, Q 900, bishop pair +30
    2. position      piece-square tables (the "simplified evaluation function"); the
                     king table is blended between middlegame and endgame by the phase
                     (phase = remaining N, B, R, Q material; 24 = full board)
    3. king safety   counted only while the enemy has a queen:
                       + pawn shield: own pawns 1 or 2 ranks in front of the king
                       - squares around the king attacked by enemy pieces
                       - enemy queen close to the king (queen tropism)
    4. mobility      number of squares every N, B, R, Q can move to
    5. pawns         passed pawns (more the further they are), doubled and isolated pawns

Search algorithms
-----------------
    minimax     AIMA fig. 5.3: MAX-VALUE / MIN-VALUE over the whole tree to depth d;
                time O(b^d).
    alphabeta   AIMA fig. 5.7: the same tree, but a branch is cut as soon as it cannot
                change the decision (alpha >= beta). Same move order as minimax, so it
                must return exactly the same value and the same best move.
    alphabeta+  alpha-beta with move ordering (AIMA 5.3.1): iterative deepening, the
                principal variation of depth d-1 is tried first, then captures (most
                valuable victim / least valuable attacker), promotions, killer moves.
                Its node count includes all iterations 1..d.
A node is one position visited by the search (one call of the search function).

Principal variation (PV): the line both players choose when they play the moves the
search thinks are best, starting with the best move.

Landscape: 8 legal moves for White (its queen is pinned on d5-g2) and 28 for Black at the
start; measured over the tree minimax grows by b = 18..25 positions per ply, so depth 5
already means 2.4e6 (White) and 6.9e6 (Black) positions, depth 6 about 1.6e8.
"""
import argparse
import json
import os
import time

START_FEN = "8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 w - - 0 1"
MATE = 100_000
INF = 10 ** 9

# ---------------------------------------------------------------------------------------
# Board: 10x12 mailbox. Index = 21 + file + 10 * (7 - rank), so a8 = 21 and h1 = 98.
# The two border rows / columns hold ' ' (off the board), so no bounds checks are needed.
# White pieces are upper case, black pieces lower case, '.' is an empty square.
# ---------------------------------------------------------------------------------------
N, S, E, W = -10, 10, 1, -1
KNIGHT_STEPS = (N + N + E, N + N + W, S + S + E, S + S + W, E + E + N, E + E + S, W + W + N, W + W + S)
KING_STEPS = (N, S, E, W, N + E, N + W, S + E, S + W)
DIAGONAL = (N + E, N + W, S + E, S + W)
STRAIGHT = (N, S, E, W)
SLIDES = {"B": DIAGONAL, "R": STRAIGHT, "Q": DIAGONAL + STRAIGHT}
SQUARES = [21 + f + 10 * r for r in range(8) for f in range(8)]       # a8, b8, ..., h1
WHITE = frozenset("PNBRQK")
BLACK = frozenset("pnbrqk")
# castling rights that are lost when a piece moves from / to these squares
CASTLE_LOSS = {95: "KQ", 98: "K", 91: "Q", 25: "kq", 28: "k", 21: "q"}


def sq_name(sq):
    return "abcdefgh"[(sq - 21) % 10] + str(8 - (sq - 21) // 10)


def sq_index(name):
    return 21 + "abcdefgh".index(name[0]) + 10 * (8 - int(name[1]))


class Position:
    """A chess position with make / unmake. A move is (from, to, promotion, flag) with
    flag 0 = normal, 1 = pawn double step, 2 = en passant, 3 = castling."""

    def __init__(self, fen=START_FEN):
        self.board = [" "] * 120
        parts = fen.split()
        for r, row in enumerate(parts[0].split("/")):
            f = 0
            for ch in row:
                if ch.isdigit():
                    for _ in range(int(ch)):
                        self.board[21 + f + 10 * r] = "."
                        f += 1
                else:
                    self.board[21 + f + 10 * r] = ch
                    f += 1
        self.white = parts[1] == "w"
        self.castling = "" if parts[2] == "-" else parts[2]
        self.ep = 0 if parts[3] == "-" else sq_index(parts[3])
        self.halfmove = int(parts[4]) if len(parts) > 4 else 0
        self.fullmove = int(parts[5]) if len(parts) > 5 else 1
        self.kings = [self.board.index("K"), self.board.index("k")]     # [white, black]
        self.undo = []
        self.history = [self.key()]          # keys of the positions so far (repetitions)

    def key(self):
        return "".join(self.board) + ("w" if self.white else "b") + self.castling + str(self.ep)

    def fen(self):
        rows = []
        for r in range(8):
            row, empty = "", 0
            for f in range(8):
                p = self.board[21 + f + 10 * r]
                if p == ".":
                    empty += 1
                else:
                    row += (str(empty) if empty else "") + p
                    empty = 0
            rows.append(row + (str(empty) if empty else ""))
        return (f"{'/'.join(rows)} {'w' if self.white else 'b'} {self.castling or '-'} "
                f"{sq_name(self.ep) if self.ep else '-'} {self.halfmove} {self.fullmove}")

    def show(self):
        lines = []
        for r in range(8):
            cells = [self.board[21 + f + 10 * r] for f in range(8)]
            lines.append(f"{8 - r} " + " ".join(cells))
        lines.append("  a b c d e f g h")
        return "\n".join(lines)

    # --- attacks ------------------------------------------------------------------------
    def attacked(self, sq, by_white):
        """Is square sq attacked by a piece of the given colour?"""
        b = self.board
        if by_white:
            if b[sq + 9] == "P" or b[sq + 11] == "P":
                return True
            knight, king, bishop, rook, queen = "N", "K", "B", "R", "Q"
        else:
            if b[sq - 9] == "p" or b[sq - 11] == "p":
                return True
            knight, king, bishop, rook, queen = "n", "k", "b", "r", "q"
        for d in KNIGHT_STEPS:
            if b[sq + d] == knight:
                return True
        for d in KING_STEPS:
            if b[sq + d] == king:
                return True
        for d in DIAGONAL:
            t = sq + d
            while b[t] == ".":
                t += d
            if b[t] == bishop or b[t] == queen:
                return True
        for d in STRAIGHT:
            t = sq + d
            while b[t] == ".":
                t += d
            if b[t] == rook or b[t] == queen:
                return True
        return False

    def in_check(self, white=None):
        white = self.white if white is None else white
        return self.attacked(self.kings[0 if white else 1], not white)

    # --- move generation ----------------------------------------------------------------
    def pseudo_moves(self):
        """All moves that obey the piece rules; the own king may be left in check."""
        b, white, moves = self.board, self.white, []
        own, enemy = (WHITE, BLACK) if white else (BLACK, WHITE)
        fwd = N if white else S
        for sq in SQUARES:
            p = b[sq]
            if p not in own:
                continue
            kind = p.upper()
            if kind == "P":
                last = (21 <= sq + fwd <= 28) if white else (91 <= sq + fwd <= 98)
                promos = ("Q", "R", "B", "N") if white else ("q", "r", "b", "n")
                t = sq + fwd
                if b[t] == ".":
                    if last:
                        moves.extend((sq, t, q, 0) for q in promos)
                    else:
                        moves.append((sq, t, "", 0))
                        if (81 <= sq <= 88 if white else 31 <= sq <= 38) and b[t + fwd] == ".":
                            moves.append((sq, t + fwd, "", 1))
                for t in (sq + fwd + W, sq + fwd + E):
                    if b[t] in enemy:
                        if last:
                            moves.extend((sq, t, q, 0) for q in promos)
                        else:
                            moves.append((sq, t, "", 0))
                    elif t == self.ep:
                        moves.append((sq, t, "", 2))
            elif kind == "N" or kind == "K":
                for d in (KNIGHT_STEPS if kind == "N" else KING_STEPS):
                    t = sq + d
                    if b[t] == "." or b[t] in enemy:
                        moves.append((sq, t, "", 0))
            else:
                for d in SLIDES[kind]:
                    t = sq + d
                    while b[t] == ".":
                        moves.append((sq, t, "", 0))
                        t += d
                    if b[t] in enemy:
                        moves.append((sq, t, "", 0))
        if self.castling:
            moves.extend(self.castle_moves())
        return moves

    def castle_moves(self):
        b, c, moves = self.board, self.castling, []
        if self.white:
            if "K" in c and b[96] == b[97] == "." and not any(self.attacked(s, False) for s in (95, 96, 97)):
                moves.append((95, 97, "", 3))
            if "Q" in c and b[94] == b[93] == b[92] == "." and not any(self.attacked(s, False) for s in (95, 94, 93)):
                moves.append((95, 93, "", 3))
        else:
            if "k" in c and b[26] == b[27] == "." and not any(self.attacked(s, True) for s in (25, 26, 27)):
                moves.append((25, 27, "", 3))
            if "q" in c and b[24] == b[23] == b[22] == "." and not any(self.attacked(s, True) for s in (25, 24, 23)):
                moves.append((25, 23, "", 3))
        return moves

    def make(self, m):
        frm, to, promo, flag = m
        b = self.board
        piece, captured = b[frm], b[to]
        self.undo.append((m, piece, captured, self.castling, self.ep, self.halfmove))
        b[to] = promo or piece
        b[frm] = "."
        if flag == 2:                                    # en passant: the pawn behind `to`
            b[to + (S if self.white else N)] = "."
        elif flag == 3:                                  # castling: move the rook as well
            rook_from, rook_to = (to + 1, to - 1) if to > frm else (to - 2, to + 1)
            b[rook_to], b[rook_from] = b[rook_from], "."
        if piece == "K":
            self.kings[0] = to
        elif piece == "k":
            self.kings[1] = to
        if self.castling and (frm in CASTLE_LOSS or to in CASTLE_LOSS):
            lost = CASTLE_LOSS.get(frm, "") + CASTLE_LOSS.get(to, "")
            self.castling = "".join(ch for ch in self.castling if ch not in lost)
        self.ep = (frm + to) // 2 if flag == 1 else 0
        self.halfmove = 0 if piece in "Pp" or captured != "." or flag == 2 else self.halfmove + 1
        if not self.white:
            self.fullmove += 1
        self.white = not self.white
        self.history.append(self.key())

    def unmake(self):
        (frm, to, promo, flag), piece, captured, self.castling, self.ep, self.halfmove = self.undo.pop()
        self.history.pop()
        self.white = not self.white
        if not self.white:
            self.fullmove -= 1
        b = self.board
        b[frm], b[to] = piece, captured
        if flag == 2:
            b[to + (S if self.white else N)] = "p" if self.white else "P"
        elif flag == 3:
            rook_from, rook_to = (to + 1, to - 1) if to > frm else (to - 2, to + 1)
            b[rook_from], b[rook_to] = b[rook_to], "."
        if piece == "K":
            self.kings[0] = frm
        elif piece == "k":
            self.kings[1] = frm

    def legal_moves(self):
        moves = []
        for m in self.pseudo_moves():
            self.make(m)
            if not self.in_check(not self.white):        # the side that just moved
                moves.append(m)
            self.unmake()
        return moves

    def has_legal_move(self):
        for m in self.pseudo_moves():
            self.make(m)
            ok = not self.in_check(not self.white)
            self.unmake()
            if ok:
                return True
        return False

    def is_draw(self):
        """Repetition (the position already happened since the last pawn move / capture)
        or the 50-move rule."""
        if self.halfmove >= 100:
            return True
        h = self.history
        return h[-1] in h[max(0, len(h) - 1 - self.halfmove):-1]

    # --- notation -----------------------------------------------------------------------
    def san(self, m):
        """Standard algebraic notation of a legal move, e.g. Qxd5, exd8=Q+, O-O."""
        frm, to, promo, flag = m
        b = self.board
        kind = b[frm].upper()
        if flag == 3:
            s = "O-O" if to > frm else "O-O-O"
        else:
            capture = b[to] != "." or flag == 2
            if kind == "P":
                s = (sq_name(frm)[0] + "x" if capture else "") + sq_name(to)
                s += "=" + promo.upper() if promo else ""
            else:
                rivals = [o[0] for o in self.legal_moves()
                          if o[1] == to and o[0] != frm and b[o[0]] == b[frm]]
                dis = ""
                if rivals:
                    if all(sq_name(r)[0] != sq_name(frm)[0] for r in rivals):
                        dis = sq_name(frm)[0]
                    elif all(sq_name(r)[1] != sq_name(frm)[1] for r in rivals):
                        dis = sq_name(frm)[1]
                    else:
                        dis = sq_name(frm)
                s = kind + dis + ("x" if capture else "") + sq_name(to)
        self.make(m)
        if self.in_check():
            s += "+" if self.has_legal_move() else "#"
        self.unmake()
        return s

    def line_san(self, moves):
        """A list of moves as 1. Qxd5 Kh6 2. ... (the moves are made and taken back)."""
        out = []
        for i, m in enumerate(moves):
            if self.white:
                out.append(f"{self.fullmove}.")
            elif i == 0:
                out.append(f"{self.fullmove}...")
            out.append(self.san(m))
            self.make(m)
        for _ in moves:
            self.unmake()
        return " ".join(out)


def perft(pos, depth):
    """Number of leaf positions of the legal move tree; compared with published values
    to check the move generator."""
    if depth == 0:
        return 1
    total = 0
    for m in pos.legal_moves():
        pos.make(m)
        total += perft(pos, depth - 1)
        pos.unmake()
    return total


# (FEN, depth, expected) - standard perft test positions (chessprogramming.org/Perft_Results)
PERFT_TESTS = [
    ("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", 3, 8_902),
    ("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", 3, 97_862),
    ("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", 4, 43_238),
    ("r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1", 3, 9_467),
    ("rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8", 3, 62_379),
]

# ---------------------------------------------------------------------------------------
# Evaluation function
# ---------------------------------------------------------------------------------------
VALUE = {"P": 100, "N": 320, "B": 330, "R": 500, "Q": 900, "K": 0}
PHASE = {"N": 1, "B": 1, "R": 2, "Q": 4}
MOBILITY = {"N": 4, "B": 4, "R": 2, "Q": 1}       # centipawns per reachable square
PASSED = (0, 10, 15, 25, 40, 65, 100, 0)          # by rank counted from the own side
DOUBLED, ISOLATED, BISHOP_PAIR = 15, 12, 30
SHIELD = (10, 5)                                  # own pawn 1 / 2 ranks in front of the king
ZONE_ATTACK = 8                                   # per attacked square next to the king
TROPISM = 4                                       # per step the enemy queen is closer than 7

# piece-square tables from White's side, a8 first (Tomasz Michniewski's simplified tables)
PST = {
    "P": [0, 0, 0, 0, 0, 0, 0, 0,
          50, 50, 50, 50, 50, 50, 50, 50,
          10, 10, 20, 30, 30, 20, 10, 10,
          5, 5, 10, 25, 25, 10, 5, 5,
          0, 0, 0, 20, 20, 0, 0, 0,
          5, -5, -10, 0, 0, -10, -5, 5,
          5, 10, 10, -20, -20, 10, 10, 5,
          0, 0, 0, 0, 0, 0, 0, 0],
    "N": [-50, -40, -30, -30, -30, -30, -40, -50,
          -40, -20, 0, 0, 0, 0, -20, -40,
          -30, 0, 10, 15, 15, 10, 0, -30,
          -30, 5, 15, 20, 20, 15, 5, -30,
          -30, 0, 15, 20, 20, 15, 0, -30,
          -30, 5, 10, 15, 15, 10, 5, -30,
          -40, -20, 0, 5, 5, 0, -20, -40,
          -50, -40, -30, -30, -30, -30, -40, -50],
    "B": [-20, -10, -10, -10, -10, -10, -10, -20,
          -10, 0, 0, 0, 0, 0, 0, -10,
          -10, 0, 5, 10, 10, 5, 0, -10,
          -10, 5, 5, 10, 10, 5, 5, -10,
          -10, 0, 10, 10, 10, 10, 0, -10,
          -10, 10, 10, 10, 10, 10, 10, -10,
          -10, 5, 0, 0, 0, 0, 5, -10,
          -20, -10, -10, -10, -10, -10, -10, -20],
    "R": [0, 0, 0, 0, 0, 0, 0, 0,
          5, 10, 10, 10, 10, 10, 10, 5,
          -5, 0, 0, 0, 0, 0, 0, -5,
          -5, 0, 0, 0, 0, 0, 0, -5,
          -5, 0, 0, 0, 0, 0, 0, -5,
          -5, 0, 0, 0, 0, 0, 0, -5,
          -5, 0, 0, 0, 0, 0, 0, -5,
          0, 0, 0, 5, 5, 0, 0, 0],
    "Q": [-20, -10, -10, -5, -5, -10, -10, -20,
          -10, 0, 0, 0, 0, 0, 0, -10,
          -10, 0, 5, 5, 5, 5, 0, -10,
          -5, 0, 5, 5, 5, 5, 0, -5,
          0, 0, 5, 5, 5, 5, 0, -5,
          -10, 5, 5, 5, 5, 5, 0, -10,
          -10, 0, 5, 0, 0, 0, 0, -10,
          -20, -10, -10, -5, -5, -10, -10, -20],
    "K": [-30, -40, -40, -50, -50, -40, -40, -30,       # middlegame: hide behind pawns
          -30, -40, -40, -50, -50, -40, -40, -30,
          -30, -40, -40, -50, -50, -40, -40, -30,
          -30, -40, -40, -50, -50, -40, -40, -30,
          -20, -30, -30, -40, -40, -30, -30, -20,
          -10, -20, -20, -20, -20, -20, -20, -10,
          20, 20, 0, 0, 0, 0, 20, 20,
          20, 30, 10, 0, 0, 10, 30, 20],
    "K_END": [-50, -40, -30, -20, -20, -30, -40, -50,   # endgame: go to the centre
              -30, -20, -10, 0, 0, -10, -20, -30,
              -30, -10, 20, 30, 30, 20, -10, -30,
              -30, -10, 30, 40, 40, 30, -10, -30,
              -30, -10, 30, 40, 40, 30, -10, -30,
              -30, -10, 20, 30, 30, 20, -10, -30,
              -30, -30, 0, 0, 0, 0, -30, -30,
              -50, -30, -30, -30, -30, -30, -30, -50],
}


def _table(name, white):
    """Mailbox-indexed table: White reads it as printed, Black reads it upside down."""
    t = [0] * 120
    for i, sq in enumerate(SQUARES):
        t[sq] = PST[name][i if white else i ^ 56]
    return t


TABLE = {p: _table(p, True) for p in "PNBRQ"}
TABLE.update({p.lower(): _table(p, False) for p in "PNBRQ"})
KING_MG, KING_EG = (_table("K", True), _table("K", False)), (_table("K_END", True), _table("K_END", False))


def evaluate(pos, detail=False):
    """EVAL(s) in centipawns from White's side. With detail=True also returns every
    feature for White, for Black and their difference."""
    b = pos.board
    feats = {k: [0, 0] for k in ("material", "position", "king safety", "mobility", "pawns")}
    pawn_files = ([0] * 8, [0] * 8)
    pawns = ([], [])
    queens, bishops, phase = [0, 0], [0, 0], 0
    zones = [set(pos.kings[c] + d for d in KING_STEPS) | {pos.kings[c]} for c in (0, 1)]
    zone_hits = [0, 0]                       # attacks on the king zone of colour c
    for sq in SQUARES:
        p = b[sq]
        if p == ".":
            continue
        c = 0 if p in WHITE else 1
        kind = p.upper()
        if kind == "K":
            continue
        feats["material"][c] += VALUE[kind]
        feats["position"][c] += TABLE[p][sq]
        phase += PHASE.get(kind, 0)
        if kind == "P":
            f = (sq - 21) % 10
            pawn_files[c][f] += 1
            pawns[c].append(sq)
            continue
        if kind == "Q":
            queens[c] = sq
        elif kind == "B":
            bishops[c] += 1
        own = WHITE if c == 0 else BLACK
        enemy_zone, reach = zones[1 - c], 0
        steps = KNIGHT_STEPS if kind == "N" else SLIDES[kind]
        for d in steps:
            t = sq + d
            while b[t] == ".":
                reach += 1
                if t in enemy_zone:
                    zone_hits[1 - c] += 1
                if kind == "N":
                    break
                t += d
            if b[t] != " " and b[t] not in own:
                reach += 1
                if t in enemy_zone:
                    zone_hits[1 - c] += 1
        feats["mobility"][c] += MOBILITY[kind] * reach

    mg = min(phase, 24) / 24                 # 1 = middlegame, 0 = pure endgame
    for c in (0, 1):
        if bishops[c] >= 2:
            feats["material"][c] += BISHOP_PAIR
        ksq = pos.kings[c]
        feats["position"][c] += round(mg * KING_MG[c][ksq] + (1 - mg) * KING_EG[c][ksq])
        # pawn structure
        enemy_files = pawn_files[1 - c]
        for sq in pawns[c]:
            f, rank = (sq - 21) % 10, 7 - (sq - 21) // 10       # rank 0 = first rank
            if pawn_files[c][f] > 1:
                feats["pawns"][c] -= DOUBLED / pawn_files[c][f]    # the pair costs DOUBLED
            if (f == 0 or not pawn_files[c][f - 1]) and (f == 7 or not pawn_files[c][f + 1]):
                feats["pawns"][c] -= ISOLATED
            ahead = range(rank + 1, 8) if c == 0 else range(0, rank)
            if not any(enemy_files[g] and any((s - 21) % 10 == g and 7 - (s - 21) // 10 in ahead
                                              for s in pawns[1 - c])
                       for g in (f - 1, f, f + 1) if 0 <= g < 8):
                feats["pawns"][c] += PASSED[rank if c == 0 else 7 - rank]
        # king safety, only while the enemy queen can attack
        if queens[1 - c]:
            fwd = N if c == 0 else S
            pawn = "P" if c == 0 else "p"
            shield = 0
            for d in (W, 0, E):
                if b[ksq + fwd + d] == pawn:
                    shield += SHIELD[0]
                elif b[ksq + 2 * fwd + d] == pawn:
                    shield += SHIELD[1]
            q = queens[1 - c]
            dist = max(abs((q - 21) % 10 - (ksq - 21) % 10), abs((q - 21) // 10 - (ksq - 21) // 10))
            feats["king safety"][c] += shield - ZONE_ATTACK * zone_hits[c] - TROPISM * (7 - dist)

    score = round(sum(w - k for w, k in feats.values()))
    if not detail:
        return score
    return score, {name: (round(w), round(k), round(w - k)) for name, (w, k) in feats.items()}


# ---------------------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------------------
class Search:
    """MiniMax, Alpha-Beta and Alpha-Beta with move ordering on one position.
    Every function returns (value, principal variation)."""

    def __init__(self, pos):
        self.pos = pos
        self.nodes = 0
        self.killers = {}
        self.prev_pv = []

    def leaf(self, ply):
        """CUTOFF-TEST / TERMINAL-TEST that do not need the move list. Returns a value or None."""
        pos = self.pos
        if ply and pos.is_draw():
            return 0
        return None

    def no_moves(self, ply):
        """Checkmate (for the side to move) or stalemate."""
        if self.pos.in_check():
            return -(MATE - ply) if self.pos.white else MATE - ply
        return 0

    def at_cutoff(self, ply):
        pos = self.pos
        if not pos.has_legal_move():
            return self.no_moves(ply)
        return evaluate(pos)

    # AIMA fig. 5.3 -------------------------------------------------------------------
    def minimax(self, depth, ply=0):
        self.nodes += 1
        v = self.leaf(ply)
        if v is not None:
            return v, []
        if depth == 0:
            return self.at_cutoff(ply), []
        pos = self.pos
        moves = pos.legal_moves()
        if not moves:
            return self.no_moves(ply), []
        maximize = pos.white
        best, best_pv = (-INF if maximize else INF), []
        for m in moves:
            pos.make(m)
            v, pv = self.minimax(depth - 1, ply + 1)
            pos.unmake()
            if (v > best) if maximize else (v < best):
                best, best_pv = v, [m] + pv
        return best, best_pv

    # AIMA fig. 5.7 -------------------------------------------------------------------
    def alphabeta(self, depth, alpha=-INF, beta=INF, ply=0, ordered=False):
        self.nodes += 1
        v = self.leaf(ply)
        if v is not None:
            return v, []
        if depth == 0:
            return self.at_cutoff(ply), []
        pos = self.pos
        moves = pos.legal_moves()
        if not moves:
            return self.no_moves(ply), []
        if ordered:
            moves = self.order(moves, ply)
        maximize = pos.white
        best, best_pv = (-INF if maximize else INF), []
        for m in moves:
            pos.make(m)
            v, pv = self.alphabeta(depth - 1, alpha, beta, ply + 1, ordered)
            pos.unmake()
            if maximize:
                if v > best:
                    best, best_pv = v, [m] + pv
                alpha = max(alpha, best)
            else:
                if v < best:
                    best, best_pv = v, [m] + pv
                beta = min(beta, best)
            if alpha >= beta:                    # the other player will never allow this
                if ordered and pos.board[m[1]] == ".":
                    self.killers.setdefault(ply, []).insert(0, m)
                    del self.killers[ply][2:]
                break
        return best, best_pv

    def order(self, moves, ply):
        """AIMA 5.3.1: try the likely best moves first."""
        b = self.pos.board
        pv_move = self.prev_pv[ply] if ply < len(self.prev_pv) else None
        killers = self.killers.get(ply, ())

        def score(m):
            if m == pv_move:
                return 1_000_000
            victim = b[m[1]]
            if victim != "." or m[3] == 2:       # captures: most valuable victim first
                return 100_000 + 10 * VALUE[victim.upper() if victim != "." else "P"] - VALUE[b[m[0]].upper()] // 100
            if m[2]:
                return 90_000 + VALUE[m[2].upper()]
            if m in killers:
                return 80_000 - killers.index(m)
            return 0
        return sorted(moves, key=score, reverse=True)

    def iterative_deepening(self, depth):
        result = (0, [])
        for d in range(1, depth + 1):
            result = self.alphabeta(d, ordered=True)
            self.prev_pv = result[1]
        return result


ALGORITHMS = ("MiniMax", "Alpha-Beta", "Alpha-Beta + ordering")


def run_search(pos, algorithm, depth):
    s = Search(pos)
    t = time.perf_counter()
    if algorithm == "MiniMax":
        value, pv = s.minimax(depth)
    elif algorithm == "Alpha-Beta":
        value, pv = s.alphabeta(depth)
    else:
        value, pv = s.iterative_deepening(depth)
    ms = (time.perf_counter() - t) * 1000
    return {"algorithm": algorithm, "depth": depth, "nodes": s.nodes, "time_ms": round(ms, 1),
            "score": value, "score_text": score_text(value),
            "best_move": pos.san(pv[0]) if pv else "-", "pv": pos.line_san(pv)}


def score_text(v):
    if abs(v) >= MATE - 1000:
        plies = MATE - abs(v)
        return f"{'+' if v > 0 else '-'}M{(plies + 1) // 2}"   # mate in n moves
    return f"{v / 100:+.2f}"


def print_eval(pos):
    score, parts = evaluate(pos, detail=True)
    print(f"{'feature':<12} {'White':>7} {'Black':>7} {'W - B':>7}")
    for k, (w, b, d) in parts.items():
        print(f"{k:<12} {w:>7} {b:>7} {d:>+7}")
    print(f"{'EVAL(s)':<12} {'':>7} {'':>7} {score:>+7}  ({score_text(score)} pawns, White's view)")


def analyse(fen, max_depth, minimax_depth, algorithms=ALGORITHMS):
    pos = Position(fen)
    side = "White" if pos.white else "Black"
    print(f"\n=== {side} to move: {fen} ===")
    print(pos.show())
    print(f"Legal moves: {len(pos.legal_moves())}")
    print_eval(pos)
    print(f"\n{'d':>2} {'algorithm':<22} {'nodes':>11} {'time ms':>11} {'best':>7} {'score':>7}  PV")
    rows = []
    for depth in range(1, max_depth + 1):
        for alg in algorithms:
            if alg == "MiniMax" and depth > minimax_depth:
                continue
            r = run_search(pos, alg, depth)
            rows.append(r)
            print(f"{depth:>2} {alg:<22} {r['nodes']:>11,} {r['time_ms']:>11,.1f} "
                  f"{r['best_move']:>7} {r['score_text']:>7}  {r['pv']}", flush=True)
        same = {(r["score"], r["best_move"]) for r in rows if r["depth"] == depth
                and r["algorithm"] in ("MiniMax", "Alpha-Beta")}
        if len(same) > 1:
            print("   !! MiniMax and Alpha-Beta disagree at this depth")
    return {"fen": fen, "side": side, "eval": evaluate(pos, detail=True)[1], "results": rows}


# ---------------------------------------------------------------------------------------
# Chart: nodes and time per depth, log scale, one panel per (measure, side to move)
# ---------------------------------------------------------------------------------------
SERIES = {"MiniMax": ("#257de0", "circle"), "Alpha-Beta": ("#f47230", "square"),
          "Alpha-Beta + ordering": ("#00b894", "triangle")}


def _marker(shape, x, y, color, tip):
    if shape == "circle":
        m = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5"'
    elif shape == "square":
        m = f'<rect x="{x - 4:.1f}" y="{y - 4:.1f}" width="8" height="8" rx="1.5"'
    else:
        m = f'<path d="M{x:.1f},{y - 5.5:.1f} L{x + 5:.1f},{y + 3.5:.1f} L{x - 5:.1f},{y + 3.5:.1f} Z"'
    return f'{m} fill="{color}" class="ring"><title>{tip}</title></{"circle" if shape == "circle" else "rect" if shape == "square" else "path"}>'


def chart_svg(report, path):
    import math
    pw, ph, left, top, gap_x, gap_y = 360, 230, 70, 120, 170, 80
    width = left + 2 * pw + gap_x + 110
    height = top + 2 * ph + gap_y + 60
    measures = [("nodes", "Nodes explored"), ("time_ms", "Execution time (ms)")]
    depths = sorted({r["depth"] for s in report for r in s["results"]})
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" font-family="Segoe UI, Helvetica, Arial, sans-serif">',
           "<style>.bg{fill:#fff}.t1{fill:#191919}.t2{fill:#666}.grid{stroke:#e6e6e6}"
           ".axis{stroke:#999}.ring{stroke:#fff;stroke-width:2}"
           "@media (prefers-color-scheme: dark){.bg{fill:#191919}.t1{fill:#efefef}.t2{fill:#9c9c9c}"
           ".grid{stroke:#333}.axis{stroke:#666}.ring{stroke:#191919}}</style>",
           f'<rect class="bg" width="{width}" height="{height}"/>',
           '<text class="t1" x="20" y="30" font-size="18" font-weight="600">'
           'MiniMax vs Alpha-Beta in the endgame 8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8</text>',
           '<text class="t2" x="20" y="52" font-size="13">Log scale: every grid line is 10x. '
           'Alpha-Beta + ordering counts all iterative-deepening iterations.</text>']
    lx = 20
    for name, (color, shape) in SERIES.items():                 # legend
        out.append(_marker(shape, lx + 6, 74, color, name))
        out.append(f'<text class="t1" x="{lx + 16}" y="78" font-size="13">{name}</text>')
        lx += 44 + 7.2 * len(name)
    for row, (key, label) in enumerate(measures):
        values = [r[key] for s in report for r in s["results"] if r[key] > 0]
        lo = 10 ** math.floor(math.log10(min(values)))
        hi = 10 ** math.ceil(math.log10(max(values)))
        for col, side in enumerate(report):
            x0 = left + col * (pw + gap_x)
            y0 = top + row * (ph + gap_y)
            sx = lambda d: x0 + (d - depths[0]) / max(1, depths[-1] - depths[0]) * pw
            sy = lambda v: y0 + ph - (math.log10(v) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) * ph
            out.append(f'<text class="t1" x="{x0}" y="{y0 - 12}" font-size="14" font-weight="600">'
                       f'{label}: {side["side"]} to move</text>')
            e = int(math.log10(lo))
            while 10 ** e <= hi:
                y = sy(10 ** e)
                out.append(f'<line class="grid" x1="{x0}" x2="{x0 + pw}" y1="{y:.1f}" y2="{y:.1f}"/>')
                out.append(f'<text class="t2" x="{x0 - 8}" y="{y + 4:.1f}" font-size="11" '
                           f'text-anchor="end">{10 ** e:,}</text>')
                e += 1
            out.append(f'<line class="axis" x1="{x0}" x2="{x0 + pw}" y1="{y0 + ph}" y2="{y0 + ph}"/>')
            for d in depths:
                out.append(f'<text class="t2" x="{sx(d):.1f}" y="{y0 + ph + 18}" font-size="11" '
                           f'text-anchor="middle">{d}</text>')
            out.append(f'<text class="t2" x="{x0 + pw / 2}" y="{y0 + ph + 36}" font-size="12" '
                       f'text-anchor="middle">search depth (plies)</text>')
            ends = []
            for name, (color, shape) in SERIES.items():
                pts = [(r["depth"], r[key]) for r in side["results"] if r["algorithm"] == name and r[key] > 0]
                if not pts:
                    continue
                line = " ".join(f"{sx(d):.1f},{sy(v):.1f}" for d, v in pts)
                out.append(f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="2" '
                           f'stroke-linejoin="round"/>')
                for d, v in pts:
                    unit = " ms" if key == "time_ms" else " nodes"
                    out.append(_marker(shape, sx(d), sy(v), color, f"{name}, depth {d}: {v:,}{unit}"))
                ends.append([sy(pts[-1][1]), sx(pts[-1][0]), name])
            ends.sort()
            for i in range(1, len(ends)):                       # keep end labels 14px apart
                ends[i][0] = max(ends[i][0], ends[i - 1][0] + 14)
            for y, x, name in ends:
                short = {"MiniMax": "MiniMax", "Alpha-Beta": "Alpha-Beta", "Alpha-Beta + ordering": "AB + ordering"}[name]
                out.append(f'<text class="t1" x="{x + 9:.1f}" y="{y + 4:.1f}" font-size="11">{short}</text>')
    out.append("</svg>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))


def markdown_table(report):
    lines = []
    for side in report:
        lines.append(f"\n{side['side']} to move\n")
        lines.append("| Depth | Algorithm | Nodes Explored | Execution Time (ms) | Best Move | Score | Principal Variation |")
        lines.append("|:-:|:--|--:|--:|:-:|--:|:--|")
        for r in side["results"]:
            lines.append(f"| {r['depth']} | {r['algorithm']} | {r['nodes']:,} | {r['time_ms']:,.1f} | "
                         f"{r['best_move']} | {r['score_text']} | {r['pv']} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Chess endgame: MiniMax vs Alpha-Beta")
    parser.add_argument("--fen", default=START_FEN, help="position (default: the assignment)")
    parser.add_argument("--side", choices=["w", "b", "both"], default="both",
                        help="who moves in the position (default: both scenarios)")
    parser.add_argument("--depth", type=int, default=4, help="deepest Alpha-Beta search (plies)")
    parser.add_argument("--minimax-depth", type=int, default=4, help="deepest MiniMax search")
    parser.add_argument("--perft", action="store_true", help="check the move generator and exit")
    parser.add_argument("--out", help="save the results as JSON (+ .svg chart and .md table)")
    parser.add_argument("--chart", metavar="JSON", help="only redraw the chart / table of a saved JSON")
    args = parser.parse_args()

    if args.chart:
        with open(args.chart) as f:
            report = json.load(f)
        chart_svg(report, args.chart[:-5] + ".svg")
        with open(args.chart[:-5] + ".md", "w", encoding="utf-8") as f:
            f.write(markdown_table(report) + "\n")
        print(f"Saved {args.chart[:-5]}.svg and .md")
        return

    if args.perft:
        for fen, d, expected in PERFT_TESTS:
            t = time.perf_counter()
            got = perft(Position(fen), d)
            print(f"perft({d}) = {got:>7}  expected {expected:>7}  "
                  f"{'OK' if got == expected else 'WRONG'}  {time.perf_counter() - t:.1f}s  {fen}")
        return

    parts = args.fen.split()
    sides = ["w", "b"] if args.side == "both" else [args.side]
    report = []
    for side in sides:
        fen = " ".join([parts[0], side] + parts[2:])
        report.append(analyse(fen, args.depth, args.minimax_depth))
    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w") as f:
            json.dump(report, f, indent=2)
        base = args.out[:-5] if args.out.endswith(".json") else args.out
        chart_svg(report, base + ".svg")
        with open(base + ".md", "w", encoding="utf-8") as f:
            f.write(markdown_table(report) + "\n")
        print(f"\nSaved {args.out}, {base}.svg and {base}.md")


if __name__ == "__main__":
    main()
