using System;
using System.Collections.Generic;
using System.Linq;

namespace OperationBlacktide.Shared.Battle
{
    public sealed class MapDefinition
    {
        public readonly string Id, Name, AssetName, TrainingScene, BattleScene, ServerScene;
        public readonly int PortOffset;
        public string ArtPath => "Assets/Art/Maps/" + AssetName;
        public string PrefabPath => ArtPath + "/Prefabs/" + AssetName + ".prefab";
        public string RadarResource => "Gameplay/" + AssetName + "Radar";
        internal MapDefinition(string id, string name, string asset, string training, string battle, string server, int portOffset)
        { Id = id; Name = name; AssetName = asset; TrainingScene = "Assets/Scenes/" + training + ".unity";
          BattleScene = "Assets/Scenes/" + battle + ".unity"; ServerScene = "Assets/Scenes/" + server + ".unity"; PortOffset = portOffset; }
    }

    // Shared by the lobby, account server and Unity processes. The server resolves a pool once per match.
    public static class MapCatalog
    {
        public const string AmberSouk = "amber-souk-v1", FiringRange = "firing-range-v1";
        public const string Default = AmberSouk;
        // Legacy preferences, tickets and manifests only.
        public const string DustII = "dust2-v1", Inferno = "inferno-v1";
        private static readonly string[] RetiredIds = { DustII, Inferno };
        public static readonly IReadOnlyList<MapDefinition> All = Array.AsReadOnly(new[] {
            new MapDefinition(AmberSouk, "琥珀集市", "AmberSouk", "AmberSouk", "AmberSoukBattleArena", "AmberSoukBattleServer", 0),
            new MapDefinition(FiringRange, "测试-靶场", "FiringRange", "FiringRange", "FiringRangeBattleArena", "FiringRangeBattleServer", 1)
        });
        private static string CanonicalId(string id) => RetiredIds.Contains(id) ? Default : id;
        public static MapDefinition Get(string id) => All.FirstOrDefault(m => m.Id == CanonicalId(id))
            ?? throw new ArgumentException("未知地图：" + id);
        public static MapDefinition ForScene(string path) => All.FirstOrDefault(m =>
            m.TrainingScene == path || m.BattleScene == path || m.ServerScene == path);
        public static string[] Normalize(string[] ids)
        {
            if (ids == null) return new[] { Default };
            // Allow one extra entry for each retired map present in an old pool.
            if (ids.Length == 0 || ids.Length > All.Count + RetiredIds.Count(retired => ids.Contains(retired)))
                throw new ArgumentException("请至少选择一张有效地图");
            var selected = new HashSet<string>(ids.Select(CanonicalId));
            var pool = All.Where(m => selected.Contains(m.Id)).Select(m => m.Id).ToArray();
            if (pool.Length != selected.Count) throw new ArgumentException("请至少选择一张有效地图");
            return pool;
        }
        public static string[] Common(IEnumerable<string[]> pools) => pools.Aggregate(All.Select(m => m.Id).ToArray(),
            (common, pool) => common.Intersect(Normalize(pool)).ToArray());
        public static string Choose(string[] ids, Func<int, int> next)
        { var pool = Normalize(ids); return pool.Length == 1 ? pool[0] : pool[next(pool.Length)]; }
        public static string Describe(string[] ids)
        { var pool = Normalize(ids); return pool.Length == 1 ? Get(pool[0]).Name : "随机 · " + pool.Length + " 张地图"; }
    }
}
