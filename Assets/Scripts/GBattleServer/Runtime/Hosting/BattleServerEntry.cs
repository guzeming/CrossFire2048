using System;
using System.Collections;
using System.IO;
using OperationBlacktide.Shared.Battle;
using OperationBlacktide.Shared.Modes.Demolition;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace OperationBlacktide.BattleServer
{
    /// <summary>Scene-owned entry point, retained even when player assembly constraints differ from the Editor.</summary>
    [DisallowMultipleComponent]
    public sealed class BattleServerEntry : MonoBehaviour
    {
        private IEnumerator Start()
        {
            string manifest = BattleServerHost.Argument(Environment.GetCommandLineArgs(), "--demolition-manifest", "");
            string target;
            try
            {
                string mapId = manifest.Length > 0 ? JsonUtility.FromJson<DemolitionManifest>(File.ReadAllText(manifest)).MapId
                    : BattleServerHost.Argument(Environment.GetCommandLineArgs(), "--map", MapCatalog.Default);
                target = MapCatalog.Get(mapId ?? MapCatalog.Default).ServerScene;
                if (!Application.CanStreamedLevelBeLoaded(target)) throw new InvalidOperationException("Server map is not in the build: " + target);
            }
            catch (Exception exception) { Debug.LogException(exception); Application.Quit(1); yield break; }
            if (SceneManager.GetActiveScene().path != target)
            {
                // The entry in the destination scene owns bootstrap after its colliders/navmesh load.
                yield return SceneManager.LoadSceneAsync(target, LoadSceneMode.Single);
                yield break;
            }
            if (manifest.Length > 0) DemolitionServerHost.Bootstrap();
            else BattleServerHost.Bootstrap();
        }
    }
}
