using System;
using System.IO;
using UnityEditor;
using UnityEngine;
using OperationBlacktide.Shared.GameLogic;
using OperationBlacktide.Shared.Combat;
using OperationBlacktide.Client.Features.Lobby;

namespace OperationBlacktide.Client.Editor
{
    public static class ImportGameConfig
    {
        [MenuItem("OperationBlacktide/Configuration/Import Portable Config")]
        public static void Import()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Stop play mode before importing configuration.");
            string source = Path.GetFullPath("GConfig");
            var files = new[] { "Weapons.json", "Modes.json", "DemolitionRules.json", "AssistantGuide.json" };
            // Validate the complete set before changing generated assets.
            foreach (string file in files)
            {
                string json = File.ReadAllText(Path.Combine(source, file));
                if (file == "AssistantGuide.json") JsonUtility.FromJson<AssistantGuide>(json).Validate();
                else if (file == "DemolitionRules.json") JsonUtility.FromJson<OperationBlacktide.Shared.Modes.Demolition.DemolitionRules>(json).Validate();
                else if (file == "Modes.json") JsonUtility.FromJson<GameLogicTable>(json).Validate();
                else JsonUtility.FromJson<WeaponTable>(json).Validate();
            }
            foreach (string file in files)
            {
                string target = Path.Combine("Assets/Resources/Config", file);
                Directory.CreateDirectory(Path.GetDirectoryName(target));
                File.Copy(Path.Combine(source, file), target, true);
            }
            AssetDatabase.Refresh();
            Debug.Log("GAME_CONFIG_IMPORT_PASS");
        }
    }
}
