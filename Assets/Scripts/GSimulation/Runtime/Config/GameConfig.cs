using System;
using OperationBlacktide.Shared.Combat;
using OperationBlacktide.Shared.GameLogic;
using UnityEngine;

namespace OperationBlacktide.Simulation
{
    /// <summary>Unity resource adapter for portable JSON authored outside the engine.</summary>
    public static class GameConfig
    {
        private static WeaponTable weapons;
        private static GameLogicTable modes;
        private static string weaponSource;
        private static string modeSource;
        public static WeaponInfo LoadBattleWeapon()
        {
            return (FindWeapon("battle_m4") ?? throw new InvalidOperationException("Missing battle_m4 in weapon table.")).Copy();
        }
        public static GameLogicInfo LoadMode(string id)
        {
            return LoadModes().Find(id) ?? throw new InvalidOperationException("Missing gameplay preset: " + id);
        }
        public static GameLogicInfo LoadMode(int configId)
        {
            return LoadModes().Find(configId) ?? throw new InvalidOperationException("Missing gameplay ID: " + configId);
        }
        public static WeaponInfo FindWeapon(string id)
        {
            return LoadWeapons().Find(id);
        }
        public static WeaponInfo FindWeapon(int configId)
        {
            return LoadWeapons().Find(configId);
        }
        private static WeaponTable LoadWeapons()
        {
            var source = Resources.Load<TextAsset>("Config/Weapons");
            if (source == null) throw new InvalidOperationException("Missing portable weapon configuration.");
            // Editor imports can replace JSON without a domain reload; new instances use the new data.
            if (weapons == null || weaponSource != source.text)
            {
                var loaded = JsonUtility.FromJson<WeaponTable>(source.text) ?? throw new InvalidOperationException("Empty weapon table.");
                loaded.Validate();
                weapons = loaded; weaponSource = source.text;
            }
            return weapons;
        }
        private static GameLogicTable LoadModes()
        {
            var source = Resources.Load<TextAsset>("Config/Modes");
            if (source == null) throw new InvalidOperationException("Missing gameplay table.");
            if (modes == null || modeSource != source.text)
            {
                var loaded = JsonUtility.FromJson<GameLogicTable>(source.text) ?? throw new InvalidOperationException("Empty gameplay table.");
                loaded.Validate();
                modes = loaded; modeSource = source.text;
            }
            return modes;
        }
    }
}
