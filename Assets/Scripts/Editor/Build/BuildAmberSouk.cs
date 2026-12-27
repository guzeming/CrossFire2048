using System;
using System.IO;
using System.Linq;
using OperationBlacktide.Client.Editor;
using OperationBlacktide.Client.Gameplay.Cameras;
using OperationBlacktide.Shared.Battle;
using OperationBlacktide.Simulation;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace OperationBlacktide.EditorTools
{
    public static class BuildAmberSouk
    {
        const string Art = "Assets/Art/Maps/AmberSouk";
        const string ModelPath = Art + "/AmberSouk.fbx";
        const string AtlasPath = Art + "/SoukAtlas.png";
        const string StreetsPath = Art + "/Streets.png";
        const string PreviewPath = "Assets/Resources/UI/MapPreviews/AmberSouk.png";

        [Serializable] sealed class Layout
        {
            public Block[] blocks;
            public GrassCover.Patch[] grass;
            public float radius, width, depth;
        }
        [Serializable] sealed class Block
        {
            public string name;
            public float x, z, w, d, h;
            public Vector3 Origin => new Vector3(x, 0, z);
            public Vector3 Size => new Vector3(w, h, d);
        }

        [MenuItem("OperationBlacktide/Maps/Generate Amber Souk gameplay scenes")]
        public static void Build()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Stop Play Mode before generating Amber Souk.");
            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            var map = MapCatalog.Get(MapCatalog.AmberSouk);
            var layout = JsonUtility.FromJson<Layout>(File.ReadAllText(Art + "/Blocks.json"));
            if (!Mathf.Approximately(layout.radius, DemolitionMap.SiteRadius))
                throw new InvalidOperationException("Re-export the site markings at the current plant radius.");
            var blocks = layout.blocks;
            if (blocks == null || blocks.Length == 0 || blocks.Select(b => b.name).Distinct().Count() != blocks.Length)
                throw new InvalidOperationException("Amber Souk needs a nonempty layout with unique block names.");
            Directory.CreateDirectory(Art + "/Materials");
            Directory.CreateDirectory(Art + "/Prefabs");
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            var atlas = SurfaceMaterial(AtlasPath, 2048);
            var streets = SurfaceMaterial(StreetsPath, 4096);
            ImportTexture(PreviewPath, false);
            var model = ImportModel();

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var root = new GameObject(map.AssetName);
            root.AddComponent<GrassCover>().Configure(layout.grass);
            var geometry = (GameObject)PrefabUtility.InstantiatePrefab(model);
            // Keep the imported mesh references and serialize our own colliders and material bindings.
            PrefabUtility.UnpackPrefabInstance(geometry, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            geometry.name = "Geometry";
            geometry.transform.SetParent(root.transform, false);
            var renderers = geometry.GetComponentsInChildren<MeshRenderer>().ToDictionary(r => r.name);
            foreach (var renderer in renderers.Values)
            {
                var mesh = renderer.GetComponent<MeshFilter>().sharedMesh;
                var material = renderer.name == "Streets" ? streets : atlas;
                renderer.sharedMaterials = Enumerable.Repeat(material, mesh.subMeshCount).ToArray();
                if (renderer.name.StartsWith("Site_") || renderer.name == "Pavement_routes")
                    renderer.shadowCastingMode = ShadowCastingMode.Off;
            }

            // Blender's FBX axis conversion may reverse both horizontal axes. Use all authored pivots
            // to resolve the heading independently of protruding ornaments and asymmetric roof details.
            float alignment = blocks.Sum(b => Vector3.Dot(b.Origin, renderers[b.name].transform.position));
            if (alignment < 0) geometry.transform.Rotate(0, 180, 0, Space.World);
            Physics.SyncTransforms();
            var sites = BuildDemolitionMap.FindSites(map.Id);
            for (int i = 0; i < 2; i++)
            {
                var mark = renderers[i == 0 ? "Site_A" : "Site_B"];
                var size = mark.bounds.size;
                if (Vector3.Distance(mark.transform.position, sites[i]) > .01f ||
                    Mathf.Abs(size.x - 2 * layout.radius) > .01f || Mathf.Abs(size.z - 2 * layout.radius) > .01f)
                    throw new InvalidOperationException("Plant zone and FBX marking disagree: " + mark.name);
            }
            AddBox(renderers["Ground"], new Vector3(0, -.125f, 0), new Vector3(layout.width, .25f, layout.depth));
            foreach (var block in blocks)
            {
                var renderer = renderers[block.name];
                var bounds = renderer.bounds;
                if (Vector3.Distance(renderer.transform.position, block.Origin) > .05f ||
                    bounds.size.x < block.w * .65f || bounds.size.z < block.d * .65f ||
                    bounds.size.y < block.h * .5f || bounds.size.x > block.w + 12 || bounds.size.z > block.d + 12 ||
                    !bounds.Contains(block.Origin + Vector3.up * (block.h * .5f)))
                    throw new InvalidOperationException($"FBX block mismatch {block.name}: expected {block.Origin} size {block.Size}, got {renderer.transform.position} bounds {bounds}");
                renderer.gameObject.AddComponent<OcclusionGroup>();
                AddBox(renderer, block.Origin + Vector3.up * (block.h * .5f), block.Size);
            }
            if (root.GetComponentsInChildren<Collider>().Length != blocks.Length + 1)
                throw new InvalidOperationException("Only the ground and authored blocks may have collision shapes.");
            PrefabUtility.SaveAsPrefabAssetAndConnect(root, map.PrefabPath, InteractionMode.AutomatedAction);
            var dependencies = AssetDatabase.GetDependencies(map.PrefabPath);
            foreach (var path in new[] { ModelPath, AtlasPath, StreetsPath, AssetDatabase.GetAssetPath(atlas), AssetDatabase.GetAssetPath(streets) })
                if (!dependencies.Contains(path))
                    throw new InvalidOperationException("Amber Souk prefab is missing a required asset: " + path);

            TrainingEnvironment();
            if (!EditorSceneManager.SaveScene(scene, map.TrainingScene))
                throw new InvalidOperationException("Could not save " + map.TrainingScene);
            BuildBattleArena.PrepareAmberSouk();
            BuildTrainingScene.BuildMap(map.Id);
            BuildMapSelectionUI.Build();
            AssetDatabase.SaveAssets();
            Debug.Log($"AMBER_SOUK_CONTENT_PASS blocks={blocks.Length} meshes={renderers.Count} grass={layout.grass.Length} maps=training,arena,demolition");
        }

        static void AddBox(MeshRenderer renderer, Vector3 center, Vector3 size)
        {
            // Mesh nodes can retain the FBX unit scale and a 90-degree axis conversion.
            var box = renderer.gameObject.AddComponent<BoxCollider>();
            box.center = renderer.transform.InverseTransformPoint(center);
            var local = renderer.transform.InverseTransformVector(size);
            box.size = new Vector3(Mathf.Abs(local.x), Mathf.Abs(local.y), Mathf.Abs(local.z));
            if (Vector3.Distance(box.bounds.center, center) > .01f || Vector3.Distance(box.bounds.size, size) > .01f)
                throw new InvalidOperationException("Unexpected collision transform on " + renderer.name);
        }

        static GameObject ImportModel()
        {
            var importer = AssetImporter.GetAtPath(ModelPath) as ModelImporter;
            if (importer == null) throw new FileNotFoundException(ModelPath);
            importer.materialImportMode = ModelImporterMaterialImportMode.None;
            importer.importAnimation = false;
            importer.importLights = false;
            importer.importCameras = false;
            importer.addCollider = false;
            importer.isReadable = false;
            importer.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath);
        }

        static void ImportTexture(string path, bool mipmaps, int maxSize = 2048)
        {
            var importer = AssetImporter.GetAtPath(path) as TextureImporter;
            if (importer == null) throw new FileNotFoundException(path);
            importer.textureType = TextureImporterType.Default;
            importer.sRGBTexture = true;
            importer.npotScale = TextureImporterNPOTScale.None;
            importer.maxTextureSize = maxSize;
            importer.mipmapEnabled = mipmaps;
            importer.wrapMode = TextureWrapMode.Clamp;
            importer.textureCompression = TextureImporterCompression.CompressedHQ;
            importer.compressionQuality = 100;
            importer.SaveAndReimport();
        }

        static Material SurfaceMaterial(string texturePath, int maxSize)
        {
            ImportTexture(texturePath, true, maxSize);
            var texture = AssetDatabase.LoadAssetAtPath<Texture2D>(texturePath);
            if (texture == null) throw new InvalidOperationException("Could not load " + texturePath);
            string name = Path.GetFileNameWithoutExtension(texturePath);
            string path = Art + "/Materials/" + name + ".mat";
            var shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) throw new InvalidOperationException("Amber Souk requires the URP Lit shader.");
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(shader) { name = name };
                AssetDatabase.CreateAsset(material, path);
            }
            material.shader = shader;
            material.SetTexture("_BaseMap", texture);
            material.SetColor("_BaseColor", Color.white);
            material.SetFloat("_Smoothness", .10f);
            material.SetFloat("_Metallic", 0);
            EditorUtility.SetDirty(material);
            AssetDatabase.SaveAssetIfDirty(material);
            return material;
        }

        static void TrainingEnvironment()
        {
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(.47f, .55f, .65f);
            RenderSettings.ambientEquatorColor = new Color(.32f, .33f, .34f);
            RenderSettings.ambientGroundColor = new Color(.2f, .18f, .15f);
            RenderSettings.fog = false;
            var light = new GameObject("Map Daylight").AddComponent<Light>();
            light.type = LightType.Directional;
            light.intensity = 1.3f;
            light.transform.rotation = Quaternion.Euler(55, -25, 0);
            light.shadows = LightShadows.Soft;
            RenderSettings.sun = light;
            var camera = new GameObject("Training Camera", typeof(Camera), typeof(AudioListener)).GetComponent<Camera>();
            camera.tag = "MainCamera";
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(.45f, .61f, .73f);
        }
    }
}
