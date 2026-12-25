import math


def travel_seconds(distance_m: float, max_speed: float, acceleration: float) -> float:
    if distance_m < 0 or max_speed <= 0 or acceleration <= 0:
        raise ValueError("Distance must be non-negative; speed and acceleration must be positive")
    if distance_m == 0:
        return 0.0
    transition = max_speed * max_speed / acceleration
    if distance_m >= transition:
        return 2 * max_speed / acceleration + (distance_m - transition) / max_speed
    return 2 * math.sqrt(distance_m / acceleration)


def grid_path(start: int | None, target: int | None) -> list[int | None]:
    source = 0 if start is None else start
    destination = 0 if target is None else target
    path = [source]
    col, row = source % 4, source // 4
    target_col, target_row = destination % 4, destination // 4
    while col != target_col:
        col += 1 if target_col > col else -1
        path.append(row * 4 + col)
    while row != target_row:
        row += 1 if target_row > row else -1
        path.append(row * 4 + col)
    if start is None:
        path.insert(0, None)
    if target is None and path[-1] is not None:
        path.append(None)
    return path


def edge_distance(source: int | None, target: int | None, cell_m: float) -> float:
    if source is None or target is None:
        return cell_m
    return cell_m
