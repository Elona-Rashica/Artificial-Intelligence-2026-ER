"""Small helpers shared by the three solvers."""


def sci(x):
    """Format a (possibly huge) integer in scientific notation, e.g. 1.96e77."""
    s = str(x)
    if len(s) <= 6:
        return s
    return f"{s[0]}.{s[1:3]}e{len(s) - 1}"


def tree_nodes(b, d):
    """Worst-case number of nodes in a search tree with branching factor b and depth d:
    1 + b + b^2 + ... + b^d = (b^(d+1) - 1) / (b - 1)."""
    if b == 1:
        return d + 1
    return (b ** (d + 1) - 1) // (b - 1)
