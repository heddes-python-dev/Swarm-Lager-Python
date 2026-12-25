from dataclasses import dataclass

from sim_core.motion import edge_distance, grid_path, travel_seconds


@dataclass(frozen=True)
class RoutePlan:
    start_s: float
    arrival_s: float
    travel_s: float
    wait_s: float
    distance_m: float
    vertical_m: float
    path: tuple[str, ...]


class ReservationTable:
    def __init__(self):
        self.reservations = []

    def plan(self, bot_id, origin, target, now_s, motion, capacity, vertical_m=0.0):
        self.reservations[:] = [r for r in self.reservations if r["end_s"] > now_s]
        points = grid_path(origin, target)
        cursor = now_s
        waited = 0.0
        distance = 0.0
        route = []
        for index, point in enumerate(points):
            node = "node:port" if point is None else f"node:slot-{point}"
            node_capacity = motion.get("ports", 1) if point is None else 1
            cursor, delay = self._reserve(node, cursor, 0.2, node_capacity, bot_id)
            waited += delay
            if index + 1 == len(points):
                route.append(node)
                continue
            next_point = points[index + 1]
            edge = _edge_name(point, next_point)
            length = edge_distance(point, next_point, motion["distance_per_cell_m"])
            duration = travel_seconds(length, motion["max_speed_mps"], motion["acceleration_mps2"])
            cursor, delay = self._reserve(edge, cursor, duration, capacity, bot_id)
            waited += delay
            distance += length
            route.extend((node, edge))
        if vertical_m > 0:
            duration = travel_seconds(
                vertical_m, motion["vertical_speed_mps"], motion["acceleration_mps2"],
            )
            cursor, delay = self._reserve(
                f"lift:slot-{target}", cursor, duration, 1, bot_id,
            )
            waited += delay
            distance += vertical_m
            route.append(f"lift:slot-{target}")
        total = cursor - now_s
        drive_s = max(0.0, total - waited)
        return RoutePlan(now_s, cursor, drive_s, waited, distance, vertical_m, tuple(route))

    def _reserve(self, resource, start_s, duration_s, capacity, bot_id):
        candidate = start_s
        while True:
            overlaps = [r for r in self.reservations if r["resource"] == resource
                        and r["start_s"] < candidate + duration_s and r["end_s"] > candidate]
            if len(overlaps) < capacity:
                break
            candidate = min(r["end_s"] for r in overlaps)
        end_s = candidate + duration_s
        self.reservations.append({
            "resource": resource, "start_s": round(candidate, 3),
            "end_s": round(end_s, 3), "bot_id": bot_id,
        })
        return end_s, candidate - start_s


def _edge_name(source, target):
    left = "port" if source is None else str(source)
    right = "port" if target is None else str(target)
    return f"edge:{min(left, right)}-{max(left, right)}"
