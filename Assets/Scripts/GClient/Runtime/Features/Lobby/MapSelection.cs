using System;
using System.Linq;
using OperationBlacktide.Shared.Battle;
using UnityEngine;

namespace OperationBlacktide.Client.Features.Lobby
{
    public static class MapSelection
    {
        const string Preference = "lobby.selected-maps.v1";
        public static string[] Selected
        {
            get
            {
                string stored = PlayerPrefs.GetString(Preference, MapCatalog.Default);
                string[] selected;
                try { selected = MapCatalog.Normalize(stored.Split(',')); }
                catch (ArgumentException) { selected = new[] { MapCatalog.Default }; }
                // Persist migrated IDs once, retaining the player's other selections.
                string canonical = string.Join(",", selected);
                if (canonical != stored) Save(canonical);
                return selected;
            }
        }
        public static bool Toggle(string id)
        {
            var pool = Selected.ToList();
            if (pool.Contains(id)) { if (pool.Count == 1) return false; pool.Remove(id); }
            else pool.Add(id);
            Save(string.Join(",", MapCatalog.Normalize(pool.ToArray())));
            return true;
        }
        static void Save(string selection)
        {
            PlayerPrefs.SetString(Preference, selection);
            PlayerPrefs.Save();
        }
        public static Texture2D Preview(string assetName = null)
        {
            const string folder = "UI/MapPreviews/";
            if (!string.IsNullOrEmpty(assetName))
            {
                var preview = Resources.Load<Texture2D>(folder + assetName);
                if (preview != null) return preview;
            }
            return Resources.Load<Texture2D>(folder + MapCatalog.Get(MapCatalog.Default).AssetName);
        }
        public static string Pick() => MapCatalog.Choose(Selected, count => UnityEngine.Random.Range(0, count));
    }
}
