using System;
using System.IO;
using OperationBlacktide.Client.Editor;
using OperationBlacktide.Shared.Battle;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace OperationBlacktide.EditorTools
{
    /// <summary>Small, reproducible test map made entirely from Unity primitives.</summary>
    public static class BuildFiringRange
    {
        const string Art = "Assets/Art/Maps/FiringRange";

        [MenuItem("OperationBlacktide/Maps/Generate test firing range")]
        public static void Build()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Stop Play Mode before authoring the firing range.");
            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            Directory.CreateDirectory(Art + "/Materials");
            Directory.CreateDirectory(Art + "/Prefabs");
            AssetDatabase.Refresh();
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var floor = Material("Floor", new Color(.36f, .39f, .4f));
            var frame = Material("Frame", new Color(.16f, .19f, .21f));
            var paper = Material("Paper", new Color(.91f, .89f, .81f));
            var dark = Material("Ring", new Color(.045f, .055f, .06f));
            var gold = Material("Bullseye", new Color(.96f, .52f, .12f));
            var map = new GameObject("FiringRange");
            // The top face is exactly y=0, including the bases of every target stand.
            Primitive("Ground", map.transform, PrimitiveType.Cube, new Vector3(0, -.125f, 0),
                new Vector3(80, .25f, 80), floor);
            var targets = new GameObject("Targets").transform;
            targets.SetParent(map.transform, false);
            for (int i = 0; i < 5; i++)
            {
                var target = new GameObject("Target " + (i + 1)).transform;
                target.SetParent(targets, false);
                target.localPosition = new Vector3((i - 2) * 5, 0, -19 + i * 5);
                Primitive("Base", target, PrimitiveType.Cube, new Vector3(0, .04f, 0), new Vector3(.7f, .08f, .5f), frame);
                Primitive("Stand", target, PrimitiveType.Cube, new Vector3(0, .5f, 0), new Vector3(.12f, 1, .12f), frame);
                Primitive("Board", target, PrimitiveType.Cube, new Vector3(0, 1.5f, 0), new Vector3(1.1f, 1.4f, .14f), paper);
                // Thin, concentric discs on both faces share the board's single hit collider.
                for (int face = -1; face <= 1; face += 2)
                    for (int ring = 0; ring < 5; ring++)
                    {
                        float diameter = .86f - ring * .16f;
                        var disc = Primitive("Ring " + face + " " + ring, target, PrimitiveType.Cylinder,
                            new Vector3(0, 1.5f, face * (.073f + ring * .004f)),
                            new Vector3(diameter, .001f, diameter), ring == 4 ? gold : ring % 2 == 0 ? dark : paper, false);
                        disc.transform.localRotation = Quaternion.Euler(90, 0, 0);
                    }
            }
            PrefabUtility.SaveAsPrefabAssetAndConnect(map, MapCatalog.Get(MapCatalog.FiringRange).PrefabPath, InteractionMode.AutomatedAction);
            Lighting();
            var camera = new GameObject("Main Camera", typeof(Camera), typeof(AudioListener)).GetComponent<Camera>();
            camera.tag = "MainCamera";
            camera.transform.position = new Vector3(24, 21, -39);
            camera.transform.LookAt(new Vector3(0, 0, -10));
            camera.fieldOfView = 52;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(.31f, .38f, .46f);
            SavePreview(camera);
            EditorSceneManager.SaveScene(scene, MapCatalog.Get(MapCatalog.FiringRange).TrainingScene);
            BuildBattleArena.PrepareFiringRange();
            BuildTrainingScene.BuildMap(MapCatalog.FiringRange);
            BuildMapSelectionUI.Build();
            AssetDatabase.SaveAssets();
            Debug.Log("FIRING_RANGE_CONTENT_PASS targets=5 floor=80x80 maps=training,arena,demolition");
        }

        static Material Material(string name, Color color)
        {
            string path = Art + "/Materials/" + name + ".mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                var shader = Shader.Find("Universal Render Pipeline/Lit");
                if (shader == null) throw new InvalidOperationException("Firing range requires the URP Lit shader.");
                material = new Material(shader) { name = name };
                AssetDatabase.CreateAsset(material, path);
            }
            material.SetColor("_BaseColor", color);
            material.SetFloat("_Smoothness", .12f);
            EditorUtility.SetDirty(material);
            return material;
        }

        static GameObject Primitive(string name, Transform parent, PrimitiveType type, Vector3 position,
            Vector3 scale, Material material, bool collide = true)
        {
            var item = GameObject.CreatePrimitive(type);
            item.name = name; item.transform.SetParent(parent, false);
            item.transform.localPosition = position; item.transform.localScale = scale;
            item.GetComponent<Renderer>().sharedMaterial = material;
            if (!collide) Object.DestroyImmediate(item.GetComponent<Collider>());
            return item;
        }

        static void Lighting()
        {
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(.57f, .62f, .68f);
            RenderSettings.ambientEquatorColor = new Color(.42f, .44f, .46f);
            RenderSettings.ambientGroundColor = new Color(.25f, .25f, .25f);
            RenderSettings.fog = false;
            var light = new GameObject("Daylight").AddComponent<Light>();
            light.type = LightType.Directional; light.intensity = 1.2f; light.shadows = LightShadows.Soft;
            light.transform.rotation = Quaternion.Euler(55, -30, 0); RenderSettings.sun = light;
        }

        static void SavePreview(Camera camera)
        {
            const string path = "Assets/Resources/UI/MapPreviews/FiringRange.png";
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            var target = RenderTexture.GetTemporary(960, 540, 24, RenderTextureFormat.ARGB32);
            var previous = RenderTexture.active;
            var texture = new Texture2D(960, 540, TextureFormat.RGB24, false);
            try
            {
                camera.targetTexture = target; camera.Render(); RenderTexture.active = target;
                texture.ReadPixels(new Rect(0, 0, 960, 540), 0, 0); texture.Apply();
                File.WriteAllBytes(path, texture.EncodeToPNG());
            }
            finally
            {
                camera.targetTexture = null; RenderTexture.active = previous;
                Object.DestroyImmediate(texture); RenderTexture.ReleaseTemporary(target);
            }
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            var importer = (TextureImporter)AssetImporter.GetAtPath(path);
            importer.npotScale = TextureImporterNPOTScale.None; importer.mipmapEnabled = false;
            importer.wrapMode = TextureWrapMode.Clamp; importer.SaveAndReimport();
        }
    }
}
