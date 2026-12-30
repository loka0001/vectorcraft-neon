import numpy as np

_STRAIGHT = [(1, 0), (0, 1), (-1, 0), (0, -1)]
_DIAGONAL = [(1, 1), (-1, 1), (-1, -1), (1, -1)]


def _adjacency(pixels):
    """8-connected neighbours, skipping diagonals already joined through a corner pixel."""
    graph = {}
    for x, y in pixels:
        found = [(x + dx, y + dy) for dx, dy in _STRAIGHT if (x + dx, y + dy) in pixels]
        found += [
            (x + dx, y + dy)
            for dx, dy in _DIAGONAL
            if (x + dx, y + dy) in pixels and (x + dx, y) not in pixels and (x, y + dy) not in pixels
        ]
        graph[(x, y)] = found
    return graph


def trace_skeleton_paths(skeleton_mask, min_length=4, epsilon=1.5):
    """
    Traces a 1-pixel skeleton into polylines [(x, y), ...].

    Strokes are split at junctions and share the junction point, and closed loops
    end where they start, so the drawing has no gaps. Spurs shorter than
    `min_length` pixels are dropped as noise. Paths are Douglas-Peucker simplified.
    """
    ys, xs = np.where(skeleton_mask)
    graph = _adjacency({(int(x), int(y)) for x, y in zip(xs, ys, strict=True)})
    used = set()

    def walk(start, following):
        path = [start]
        previous, current = start, following
        used.add(frozenset((previous, current)))
        while True:
            path.append(current)
            if len(graph[current]) != 2 or current == start:
                return path
            previous, current = current, next(p for p in graph[current] if p != previous)
            used.add(frozenset((previous, current)))

    paths = []
    ordered = sorted(graph, key=lambda p: (p[1], p[0]))
    # Open strokes start at endpoints and junctions; what is left over is loops.
    for node in ordered:
        if len(graph[node]) != 2:
            for neighbour in graph[node]:
                if frozenset((node, neighbour)) not in used:
                    paths.append(walk(node, neighbour))
    for node in ordered:
        if len(graph[node]) == 2 and frozenset((node, graph[node][0])) not in used:
            paths.append(walk(node, graph[node][0]))

    def is_noise(path):
        has_free_end = len(graph[path[0]]) == 1 or len(graph[path[-1]]) == 1
        is_loop = path[0] == path[-1]
        return len(path) < min_length and (has_free_end or is_loop)

    return [simplify_path(path, epsilon=epsilon) for path in paths if not is_noise(path)]


def simplify_path(points, epsilon=1.5):
    """Douglas-Peucker simplification (iterative, so long outlines cannot overflow the stack)."""
    if len(points) <= 2:
        return list(points)

    array = np.asarray(points, dtype=float)
    keep = {0, len(points) - 1}
    pending = [(0, len(points) - 1)]
    while pending:
        first, last = pending.pop()
        if last - first < 2:
            continue
        line = array[last] - array[first]
        length = np.hypot(*line)
        offsets = array[first + 1:last] - array[first]
        if length == 0:  # closed loop: measure from the shared point
            distances = np.hypot(offsets[:, 0], offsets[:, 1])
        else:
            distances = np.abs(offsets[:, 0] * line[1] - offsets[:, 1] * line[0]) / length
        far = int(np.argmax(distances))
        if distances[far] > epsilon:
            split = first + 1 + far
            keep.add(split)
            pending += [(first, split), (split, last)]
    return [points[i] for i in sorted(keep)]
