"""Static planar audit. Run with Python 3, no Unity or third-party packages required."""
import argparse
import heapq
import json
import math
from itertools import combinations, product
from pathlib import Path
from statistics import mean

ART = Path(__file__).resolve().parents[3] / "Assets/Art/Maps/AmberSouk"
NAV, BODY, SITE = 0.40, 0.35, 3.5  # BuildBattleNavigation, CharacterSimulation, DemolitionMap
WALK, SPRINT = 4.5, 7.0  # MovementComponent, metres per second
EPS = 1e-8


def point(v):
    return v["x"], v["z"]


def box(b, pad=0):
    x, z = point(b)
    w, d = b["w"] / 2 + pad, b["d"] / 2 + pad
    return x - w, x + w, z - d, z + d


def corners(rects):
    for l, r, b, t in rects:
        yield from product((l, r), (b, t))


def clear(a, b, rects):
    """Segment versus rectangle interiors. Tangents may follow padded boundaries."""
    x, z = a
    dx, dz = b[0] - x, b[1] - z
    xmin, xmax = sorted((x, b[0]))
    zmin, zmax = sorted((z, b[1]))
    for left, right, low, high in rects:
        if left >= xmax or right <= xmin or low >= zmax or high <= zmin:
            continue
        start, end = 0.0, 1.0
        for lo, hi, origin, delta in ((left, right, x, dx), (low, high, z, dz)):
            if abs(delta) < EPS:
                if not lo + EPS < origin < hi - EPS:
                    break
                continue
            u, v = (lo - origin) / delta, (hi - origin) / delta
            start, end = max(start, min(u, v)), min(end, max(u, v))
            if end - start <= EPS:
                break
        else:
            return False
    return True


def exposed(a, center, radius, walls):
    """Test every angular interval across a clear target disk, ignoring range and yaw."""
    dx, dz = center[0] - a[0], center[1] - a[1]
    dist = math.hypot(dx, dz)
    if dist <= radius:
        return True
    angle, half = math.atan2(dz, dx), math.asin(radius / dist)
    cuts = [-half, half]
    # A wall can enter or leave this cone only at a corner bearing.
    for x, z in corners(walls):
        x, z = x - a[0], z - a[1]
        theta = math.atan2(dx * z - dz * x, dx * x + dz * z)
        if -half < theta < half:
            cuts.append(theta)
    cuts.sort()
    for lo, hi in zip(cuts, cuts[1:]):
        if hi - lo > EPS:
            mid = (lo + hi) / 2
            length = dist * math.cos(mid)
            hit = a[0] + length * math.cos(angle + mid), a[1] + length * math.sin(angle + mid)
            if clear(a, hit, walls):
                return True
    return False


def visibility_graph(points, rects, half_width, half_depth):
    # Square corner padding is a conservative approximation to a round NavMesh agent.
    nodes = set(points).union(corners(rects))
    graph = {p: [] for p in nodes if abs(p[0]) <= half_width - NAV and abs(p[1]) <= half_depth - NAV
             and clear(p, p, rects)}
    for a, b in combinations(graph, 2):
        if clear(a, b, rects):
            length = math.dist(a, b)
            graph[a].append((length, b))
            graph[b].append((length, a))
    return graph


def distances(graph, start):
    best, queue = {start: 0.0}, [(0.0, start)]
    while queue:
        length, p = heapq.heappop(queue)
        if length > best[p]:
            continue
        for step, q in graph[p]:
            if length + step < best.get(q, math.inf):
                best[q] = length + step
                heapq.heappush(queue, (best[q], q))
    return best


def travel(length):
    return f"{length:5.2f}m ({length / WALK:.2f}s walk / {length / SPRINT:.2f}s sprint)"


def sightlines(x, z, walls, half_width, half_depth):
    """720 planar rays to first wall or arena boundary. Half-step avoids zero divisors."""
    for i in range(720):
        a = math.tau * (i + 0.5) / 720
        dx, dz = math.cos(a), math.sin(a)
        nearest = min((math.copysign(half_width, dx) - x) / dx, (math.copysign(half_depth, dz) - z) / dz)
        for l, r, b, t in walls:
            u, v = sorted(((l - x) / dx, (r - x) / dx))
            p, q = sorted(((b - z) / dz, (t - z) / dz))
            if 0 <= max(u, p) <= min(v, q):
                nearest = min(nearest, max(u, p))
        yield nearest


def audit(geometry, layout, details=False):
    blocks = geometry["blocks"]
    half_width, half_depth = geometry["width"] / 2, geometry["depth"] / 2
    padded = [box(b, NAV + 1e-6) for b in blocks]  # close zero-width seams
    cover = [b for b in blocks if b["h"] >= 1.7]  # cover standing head samples
    walls = [box(b) for b in cover]

    def diagnose(label, a, b, objects, rects):
        if details:
            names = [obj["name"] for obj, rect in zip(objects, rects) if not clear(a, b, [rect])]
            segment = f"{a} -> {b}" if a != b else str(a)
            print(f"{label} {segment}: {', '.join(names) or 'outside arena'}")

    sites = dict(zip("AB", map(point, layout["sites"])))
    teams = {team: [point(s["position"]) for s in layout[team + "Spawns"]]
             for team in ("attack", "defend")}
    routes, holds = layout["routes"], layout["holds"]
    if len(layout["sites"]) != 2 or min(map(len, teams.values())) < 5:
        raise ValueError("Expected two sites and at least five slots per team")
    if sorted(r["lane"] for r in routes) != list(range(9)) or any(not r["waypoints"] for r in routes):
        raise ValueError("Expected nonempty opening lanes 0..8")
    if sorted(h["site"] for h in holds) != [0] * 5 + [1] * 5:
        raise ValueError("Expected five holds per site")
    points = dict(sites)
    for team, spawns in teams.items():
        points.update({f"{team}{i}": p for i, p in enumerate(spawns)})
    for route in routes:
        points.update({f"lane{route['lane']}.{i}": point(p) for i, p in enumerate(route["waypoints"])})
    points.update({f"hold{i}": point(h["position"]) for i, h in enumerate(holds)})
    graph = visibility_graph(points.values(), padded, half_width, half_depth)
    errors = [f"blocked or outside arena: {k} {p}" for k, p in points.items() if p not in graph]
    if errors:
        for k, p in points.items():
            if p not in graph:
                diagnose(k, p, p, blocks, padded)
        return errors
    for route in routes:
        steps = list(map(point, route["waypoints"]))
        if route["lane"] < 4:
            steps.append(point(layout["sites"][route["site"]]))
        crossings = [(a, b) for a, b in zip(steps, steps[1:]) if not clear(a, b, padded)]
        if crossings:
            errors.append(f"lane {route['lane']} cuts through cover")
            for a, b in crossings:
                diagnose(f"lane {route['lane']} movement", a, b, blocks, padded)
        if not clear(steps[-1], point(route["lookAt"]), walls):
            errors.append(f"lane {route['lane']} ends facing a wall")
            diagnose(f"lane {route['lane']} sightline", steps[-1], point(route["lookAt"]), cover, walls)
    for i, hold in enumerate(holds):
        if not clear(point(hold["position"]), point(hold["lookAt"]), walls):
            errors.append(f"hold {i} is screened from its intended target")
            diagnose(f"hold {i} sightline", point(hold["position"]), point(hold["lookAt"]), cover, walls)
    paths = {k: distances(graph, p) for k, p in sites.items()}
    disconnected = [f"disconnected: {k} {p}" for k, p in points.items() if p not in paths["A"]]
    if disconnected:
        return errors + disconnected
    print(f"{len(routes)} routes and {len(holds)} holds connected. A-B centers: {travel(paths['A'][sites['B']])}")
    for label, (x, z) in sites.items():
        rays = list(sightlines(x, z, walls, half_width, half_depth))
        print(f"{label} sightlines: max {max(rays):.2f}m, mean {mean(rays):.2f}m, "
              f"{sum(d > 12 for d in rays) / len(rays):.1%} beyond 12m")
        if abs(x) + SITE + NAV > half_width or abs(z) + SITE + NAV > half_depth:
            errors.append(f"{label} circle exceeds arena")
        for block, (l, r, b, t) in zip(blocks, padded):
            if math.hypot(max(l - x, x - r, 0), max(b - z, z - t, 0)) < SITE - 1e-5:
                errors.append(f"{label} circle lacks clearance at {block['name']}")
    if math.dist(*sites.values()) <= 2 * SITE:
        errors.append("plant circles overlap")
    for a, b in product(*teams.values()):
        if exposed(a, b, BODY, walls) or exposed(b, a, BODY, walls):
            errors.append(f"spawn sightline {a} to {b}")
    first = {}
    for team, spawns in teams.items():
        if min(math.dist(a, b) for a, b in combinations(spawns, 2)) < 2 * BODY:
            errors.append(f"{team} spawn bodies overlap")
        # For an unobstructed disk, the last SITE metres of a shortest path are straight.
        for i, p in enumerate(spawns):
            print(f"{team}{i}", *(f"{k} {travel(paths[k][p] - SITE)}" for k in sites))
            for k, center in sites.items():
                if exposed(p, center, SITE, walls):
                    errors.append(f"{team}{i} can see part of {k} circle")
        times = {k: [(paths[k][p] - SITE) / SPRINT for p in spawns] for k in sites}
        first[team] = {k: min(times[k]) for k in sites}
        for label, metric in (("first", min), ("mean", mean)):
            delta = abs(metric(times["A"]) - metric(times["B"]))
            print(f"{team} A/B {label} sprint gap: {delta:.3f}s")
            if delta > 0.55 + EPS:
                errors.append(f"{team} A/B {label} sprint gap exceeds 0.55s")
    lead = {k: first["attack"][k] - first["defend"][k] for k in sites}
    for k in sites:
        print(f"{k} first defender sprint lead: {lead[k]:.3f}s")
        if not 0.8 - EPS <= lead[k] <= 2.4 + EPS:
            errors.append(f"{k} defender sprint lead outside 0.8-2.4s")
    if abs(lead["A"] - lead["B"]) > 0.55 + EPS:
        errors.append("A/B defender sprint leads differ by more than 0.55s")
    return errors


def audit_streets(geometry, layout):
    from streets import avenues, alleys, crossings, segments, verges
    errors = []
    padded = [box(b, NAV) for b in geometry["blocks"]]
    for i, road in enumerate(avenues + alleys):
        for start, end, _ in segments([road]):
            if not clear(start, end, padded):
                errors.append(f"street {i} crosses a blocker: {start} to {end}")

    # Take a cross section through the two solid blocks on each bank.
    # The only east-west gaps must be the T street, one connector and the CT street.
    for x in (-26, 26):
        openings = []
        bottom = -geometry["depth"]/2 + NAV
        for low, high in sorted((b,t) for l,r,b,t in padded if l < x < r):
            if low > bottom:
                openings.append((bottom,low))
            bottom = max(bottom,high)
        if len(openings) != 3 or not (openings[0][1] < -40 and openings[2][0] > 40):
            errors.append(f"unexpected passages across x={x}: {openings}")
    if len(crossings) != 3 or len(alleys) != 2:
        errors.append("expected three river crossings and two shortcuts")
    grass = geometry["grass"]
    if [tuple(p[k] for k in ("x","z","w","d")) for p in grass] != verges:
        errors.append("grass geometry and visibility data differ")
    for i,p in enumerate(grass):
        l,r,b,t = box(p)
        for other in geometry["blocks"] + grass[:i]:
            a,c,u,v = box(other)
            if l < c-EPS and a < r-EPS and b < v-EPS and u < t-EPS:
                errors.append(f"grass {i} overlaps {other.get('name','another patch')}")
        for x,z in map(point,layout["sites"]):
            if math.hypot(max(l-x,x-r,0),max(b-z,z-t,0)) < SITE+NAV:
                errors.append(f"grass {i} overlaps a plant zone")
        for team in ("attackSpawns","defendSpawns"):
            for spawn in layout[team]:
                x,z = point(spawn["position"])
                if l-BODY < x < r+BODY and b-BODY < z < t+BODY:
                    errors.append(f"grass {i} overlaps spawn {x,z}")
    if not errors:
        print(f"Three lane crossings, two connectors and {len(grass)} clear grass beds.")
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", action="store_true", help="Show blocked segments and obstacle names")
    args = parser.parse_args()
    geometry = json.loads((ART / "Blocks.json").read_text(encoding="utf-8-sig"))
    layout = json.loads((ART / "DemolitionLayout.json").read_text(encoding="utf-8-sig"))
    issues = audit(geometry, layout, args.details) + audit_streets(geometry, layout)
    if issues:
        raise SystemExit("\n".join(issues))
    print("PASS: clear plant circles, connected routes, balanced sprint times and blocked spawn sightlines.")
