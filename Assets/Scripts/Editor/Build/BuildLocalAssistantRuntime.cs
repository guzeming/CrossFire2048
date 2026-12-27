using System.IO;
using OperationBlacktide.Client.Content.Packages;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace OperationBlacktide.Client.Editor
{
    /// <summary>Only the pinned manifest ships with the game. Runtime and models are downloaded together.</summary>
    public sealed class BuildLocalAssistantRuntime : IPreprocessBuildWithReport
    {
        public int callbackOrder => 100;
        public static void ValidatePackageMetadata()
        {
            var asset = Resources.Load<TextAsset>("Config/AssistantPackage");
            if (asset == null) throw new BuildFailedException("Generate the AI component first: GTools/LocalAssistant/package.ps1");
            JsonUtility.FromJson<ContentPackageManifest>(asset.text).Validate();
            if (Directory.Exists(Path.Combine(Application.streamingAssetsPath, "LocalAssistant")))
                throw new BuildFailedException("Optional component files must stay outside StreamingAssets.");
        }
        public void OnPreprocessBuild(BuildReport report)
        {
            if (report.summary.platform != BuildTarget.StandaloneWindows64 || report.summary.GetSubtarget<StandaloneBuildSubtarget>() == StandaloneBuildSubtarget.Server) return;
            ValidatePackageMetadata();
            if (Directory.Exists(Path.Combine(Path.GetDirectoryName(report.summary.outputPath), "AssistantRuntime")))
                throw new BuildFailedException("This output folder contains an older AssistantRuntime. Choose a fresh output folder for the optional-component build.");
        }
    }
}
