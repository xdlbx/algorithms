from phase_window_counter import count as finish


def count(xs, w, c):
    n = len(xs)
    unrestricted = True
    for i in range(n - c):
        if i + 2 * c < n and xs[i + 2 * c] - xs[i] <= w:
            return 0
        if xs[i + c] - xs[i] < w:
            unrestricted = False
    return w if unrestricted else finish(xs, w, c)


def separated(xs, w, c):
    for i in range(len(xs) - c):
        if xs[i + c] - xs[i] < w:
            return finish(xs, w, c)
    return w


def crowded(xs, w, c):
    for i in range(len(xs) - 2 * c):
        if xs[i + 2 * c] - xs[i] <= w:
            return 0
    return finish(xs, w, c)
