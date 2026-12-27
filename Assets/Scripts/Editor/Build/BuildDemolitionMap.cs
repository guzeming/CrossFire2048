using OperationBlacktide.Shared.Battle;
using OperationBlacktide.Shared.AI;
using System;
using System.Linq;
using OperationBlacktide.Simulation;
using UnityEngine;
using UnityEngine.AI;
using UnityEditor;

namespace OperationBlacktide.EditorTools
{
    public static class BuildDemolitionMap
    {
        [Serializable] sealed class Spawn { public Vector3 position; public float yaw; }
        [Serializable] sealed class Layout
        {
            public Spawn[] attackSpawns, defendSpawns;
            public Vector3[] sites;
            public DemolitionRoute[] routes;
            public DemolitionHold[] holds;
        }
        static Layout Read(string mapId)
        {
            var source = AssetDatabase.LoadAssetAtPath<TextAsset>(MapCatalog.Get(mapId).ArtPath + "/DemolitionLayout.json");
            if (source == null) throw new InvalidOperationException("Missing tactical layout: " + mapId);
            return JsonUtility.FromJson<Layout>(source.text);
        }
        public static Vector3[] ArenaSpawns(string mapId)
        {
            var layout = Read(mapId);
            // Arena alternates teams by slot. Mirror the front row around mid so only
            // demolition uses the deeper north spawn that compensates for the two sites.
            if (mapId == MapCatalog.AmberSouk)
                return Enumerable.Range(0, BattleProtocol.MaxPlayers)
                    .Select(slot => {
                        var point = layout.attackSpawns[slot / 2].position;
                        if (slot % 2 != 0) point.z = -point.z;
                        return point;
                    }).ToArray();
            return layout.attackSpawns.Take(4).Concat(layout.defendSpawns.Take(4)).Select(s => s.position).ToArray();
        }
        public static Vector3[] FindSites(string mapId = MapCatalog.Default) => Read(mapId).sites;
        public static DemolitionMap Configure(GameObject map, Vector3[] marks, string mapId = MapCatalog.Default)
        {
            var rules = map.AddComponent<DemolitionMap>();
            var layout = Read(mapId);
            rules.AttackSpawns = layout.attackSpawns.Select(s => SpawnFloor(s.position)).ToArray();
            rules.DefendSpawns = layout.defendSpawns.Select(s => SpawnFloor(s.position)).ToArray();
            rules.AttackYaw = layout.attackSpawns.Select(s => s.yaw).ToArray();
            rules.DefendYaw = layout.defendSpawns.Select(s => s.yaw).ToArray();
            Vector3 connectedOrigin = rules.AttackSpawns[0];
            // The painted circles on this flat layout must coincide with the server's plant zones.
            float siteSnapRadius = mapId == MapCatalog.AmberSouk ? .15f : 8f;
            rules.Sites = marks.Select(p => WalkableConnected(p, siteSnapRadius, connectedOrigin)).ToArray();
            if (layout.routes == null || layout.holds == null) BuildTactics(layout, rules, MapCatalog.Get(mapId).Name);
            rules.OpeningRoutes = layout.routes;
            foreach (var route in rules.OpeningRoutes)
            {
                route.waypoints = route.waypoints.Select(p => WalkableConnected(p, 2, connectedOrigin)).ToArray();
                if ((int)route.lane <= 3) route.waypoints = route.waypoints.Concat(new[] { rules.Sites[route.site] }).ToArray();
            }
            rules.SiteHolds = layout.holds;
            foreach (var hold in rules.SiteHolds) hold.position = WalkableConnected(hold.position, 2, connectedOrigin);
            var path = new NavMeshPath();
            foreach (var p in rules.AttackSpawns.Concat(rules.DefendSpawns).Concat(rules.Sites).Concat(rules.OpeningRoutes.SelectMany(r => r.waypoints)))
                if (!NavMesh.CalculatePath(rules.AttackSpawns[0], p, NavMesh.AllAreas, path) || path.status != NavMeshPathStatus.PathComplete)
                    throw new InvalidOperationException("Demolition location has no complete navigation path: " + p);
            rules.Validate(); Debug.Log("DEMOLITION_MAP_PASS sites=" + string.Join(" / ", rules.Sites.Select(p => p.ToString("F2"))));
            return rules;
        }
        static void BuildTactics(Layout layout, DemolitionMap rules, string mapName)
        {
            layout.routes = Enum.GetValues(typeof(OpeningLane)).Cast<OpeningLane>().Select(lane =>
            {
                int i = (int)lane, site = i == 2 || i == 3 || i == 6 || i == 7 ? 1 : 0;
                Vector3 start = i < 4 ? rules.AttackSpawns[i % rules.AttackSpawns.Length] : rules.DefendSpawns[(i - 4) % rules.DefendSpawns.Length];
                var path = new NavMeshPath();
                if (!NavMesh.CalculatePath(start, rules.Sites[site], NavMesh.AllAreas, path) || path.status != NavMeshPathStatus.PathComplete)
                    throw new InvalidOperationException(mapName + " opening route is disconnected: " + lane);
                return new DemolitionRoute { lane = lane, name = mapName + " " + (site == 0 ? "A" : "B") + " / " + lane,
                    site = site, waypoints = path.corners.Skip(1).ToArray(), lookAt = rules.Sites[site] };
            }).ToArray();
            layout.holds = Enumerable.Range(0, 10).Select(i =>
            {
                int site = i / 5; float angle = i % 5 * Mathf.PI * .4f;
                var near = rules.Sites[site] + new Vector3(Mathf.Cos(angle), 0, Mathf.Sin(angle)) * 3;
                return new DemolitionHold { site = site, position = WalkableConnected(near, 5, rules.AttackSpawns[0]), lookAt = rules.Sites[site] };
            }).ToArray();
        }
        static Vector3 SpawnFloor(Vector3 source)
        {
            if (!Physics.Raycast(source + Vector3.up, Vector3.down, out var ground, 3,
                Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore) || ground.normal.y < .85f ||
                !NavMesh.SamplePosition(ground.point, out var nav, .75f, NavMesh.AllAreas))
                throw new InvalidOperationException("Map spawn has no walkable floor: " + source);
            var p = nav.position + Vector3.up * .08f;
            if (Physics.CheckCapsule(p + Vector3.up * .35f, p + Vector3.up * 1.45f, .35f,
                Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
                throw new InvalidOperationException("Map spawn is obstructed: " + source);
            return p;
        }
        static Vector3 WalkableConnected(Vector3 near, float radius, Vector3 origin)
        {
            var triangles = NavMesh.CalculateTriangulation(); var candidates = new System.Collections.Generic.List<Vector3>();
            if (NavMesh.SamplePosition(near, out var nearest, radius, NavMesh.AllAreas)) candidates.Add(nearest.position);
            for (int i = 0; i < triangles.indices.Length; i += 3)
            {
                var p = (triangles.vertices[triangles.indices[i]] + triangles.vertices[triangles.indices[i+1]] + triangles.vertices[triangles.indices[i+2]]) / 3;
                if ((p-near).sqrMagnitude <= radius*radius) candidates.Add(p);
            }
            var path = new NavMeshPath();
            foreach (var candidate in candidates.OrderBy(p => (p-near).sqrMagnitude))
                if (NavMesh.CalculatePath(origin, candidate, NavMesh.AllAreas, path) && path.status == NavMeshPathStatus.PathComplete)
                    return candidate + Vector3.up * .08f;
            if (NavMesh.SamplePosition(near, out var target, radius, NavMesh.AllAreas))
            {
                NavMesh.CalculatePath(origin, target.position, NavMesh.AllAreas, path);
                string forward = string.Join("; ", path.corners.Select(p => p.ToString("F3")));
                NavMesh.CalculatePath(target.position, origin, NavMesh.AllAreas, path);
                throw new InvalidOperationException("Disconnected demolition navigation near " + near +
                    "; forward=" + forward + "; reverse=" + string.Join("; ", path.corners.Select(p => p.ToString("F3"))));
            }
            throw new InvalidOperationException("No navigation surface near demolition location " + near);
        }
    }
}
