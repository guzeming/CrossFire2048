using OperationBlacktide.Client.Features.Lobby;
using OperationBlacktide.Client.UI;
using OperationBlacktide.Shared.Battle;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace OperationBlacktide.EditorTools
{
    public static class BuildMapSelectionUI
    {
        public static string DefaultPreviewPath => "Assets/Resources/UI/MapPreviews/" + MapCatalog.Get(MapCatalog.Default).AssetName + ".png";

        [MenuItem("OperationBlacktide/UI/Build map selection")]
        public static void Build()
        {
            const string path = "Assets/Resources/UI/Panels/LobbyPanel.prefab";
            var root = PrefabUtility.LoadPrefabContents(path);
            try { Ensure(root.transform); PrefabUtility.SaveAsPrefabAsset(root, path); }
            finally { PrefabUtility.UnloadPrefabContents(root); }
            Debug.Log("MAP_SELECTION_UI_PASS");
        }
        public static void Ensure(Transform root)
        {
            var menu = root.Find("ModePicker/Menu");
            if (menu == null) return;
            float extra = Mathf.Max(0, MapCatalog.All.Count - 2) * 56;
            Place(menu, -246, 504 + extra / 2, 396, 464 + extra, new Vector2(1, 0));
            var title = menu.Find("Title").GetComponent<Text>();
            title.text = "选择模式与地图";
            Place(title.transform, 0, 195 + extra / 2, 350, 32);
            for (int i = 0; i < 3; i++) Place(menu.Find("ModeOption" + i), 0, 143 + extra / 2 - i * 56, 364, 48);
            Label(menu, "MapHeading", title, "地图（可多选）", -34 + extra / 2, 20);
            Label(menu, "MapHint", title, "单选固定地图 · 多选随机", -197 - extra / 2, 17);
            for (int i = menu.childCount - 1; i >= 0; i--)
            {
                var child = menu.GetChild(i);
                const string prefix = "MapOption";
                if (child.name.StartsWith(prefix) && int.TryParse(child.name.Substring(prefix.Length), out var index) &&
                    index >= MapCatalog.All.Count)
                    Object.DestroyImmediate(child.gameObject);
            }
            var preview = root.Find("PlayControls/MapPreview")?.GetComponent<RawImage>();
            if (preview != null) preview.texture = AssetDatabase.LoadAssetAtPath<Texture2D>(DefaultPreviewPath);
            var bindings = new SerializedObject(root.GetComponent<LobbyPanel>());
            var options = bindings.FindProperty("mapOptions"); options.arraySize = MapCatalog.All.Count;
            for (int i = 0; i < MapCatalog.All.Count; i++)
            {
                string name = "MapOption" + i;
                var option = menu.Find(name);
                if (option == null) { option = Object.Instantiate(menu.Find("ModeOption0").gameObject, menu).transform; option.name = name; }
                foreach (var indicator in option.GetComponentsInChildren<Image>(true))
                    if (indicator != option.GetComponent<Button>().targetGraphic) indicator.gameObject.SetActive(false);
                Place(option, 0, -86 + extra / 2 - i * 56, 364, 48);
                option.GetComponentInChildren<Text>(true).text = (MapCatalog.All[i].Id == MapCatalog.Default ? "[√]  " : "[  ]  ") + MapCatalog.All[i].Name;
                BlackGoldTheme.Style(option.GetComponent<Button>(), false);
                options.GetArrayElementAtIndex(i).objectReferenceValue = option.GetComponent<Button>();
            }
            var button = root.Find("PlayControls/ModeButton");
            var summary = Label(button, "MapSummary", title, MapCatalog.Get(MapCatalog.Default).Name, 24, 19);
            summary.alignment = TextAnchor.MiddleLeft;
            Place(summary.transform, -10, 25, 336, 34);
            bindings.FindProperty("mapSummary").objectReferenceValue = summary;
            bindings.ApplyModifiedPropertiesWithoutUndo();
            root.Find("ModePicker").gameObject.SetActive(false);
        }
        static Text Label(Transform parent, string name, Text template, string text, float y, int size)
        {
            var existing = parent.Find(name);
            var label = existing != null ? existing.GetComponent<Text>() : Object.Instantiate(template, parent);
            label.name = name; label.text = text; label.fontSize = size; label.raycastTarget = false;
            label.color = BlackGoldTheme.Muted; Place(label.transform, 0, y, 350, 32); return label;
        }
        static void Place(Transform target, float x, float y, float w, float h, Vector2? anchor = null)
        {
            var rect = (RectTransform)target; rect.anchorMin = rect.anchorMax = anchor ?? new Vector2(.5f, .5f);
            rect.pivot = new Vector2(.5f, .5f); rect.anchoredPosition = new Vector2(x, y); rect.sizeDelta = new Vector2(w, h);
        }
    }
}
