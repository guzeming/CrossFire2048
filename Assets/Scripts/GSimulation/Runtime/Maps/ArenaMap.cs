using System;
using OperationBlacktide.Shared.Battle;
using UnityEngine;

namespace OperationBlacktide.Simulation
{
    // Both scenes are generated from the same map prefab and validated spawn points.
    public sealed class ArenaMap : MonoBehaviour
    {
        [SerializeField] private Vector3[] spawnPoints = Array.Empty<Vector3>();
        [SerializeField] private string mapId = MapCatalog.Default;
        public string MapId => mapId;
        [SerializeField] private float killHeight = -20;
        public float KillHeight => killHeight;
        public int SpawnCount => spawnPoints.Length;
        public Vector3 Spawn(int slot) => spawnPoints[slot % spawnPoints.Length];

        public void Configure(Vector3[] points, float bottom, string id = MapCatalog.Default)
        {
            mapId = MapCatalog.Get(id).Id;
            spawnPoints = (Vector3[])points.Clone();
            killHeight = bottom;
        }

        public static ArenaMap Initialize()
        {
            var map = FindObjectOfType<ArenaMap>();
            if (map == null || map.SpawnCount < BattleProtocol.MaxPlayers)
                throw new InvalidOperationException("Map arena is missing. Regenerate both battle scenes.");
            map.mapId = MapCatalog.Get(map.mapId ?? MapCatalog.Default).Id;
            Physics.IgnoreLayerCollision(CharacterSimulation.PawnLayer, CharacterSimulation.PawnLayer, true);
            Physics.SyncTransforms();
            return map;
        }
    }
}
