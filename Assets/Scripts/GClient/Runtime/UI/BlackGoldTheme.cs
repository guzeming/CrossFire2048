using System.Collections.Generic;
using OperationBlacktide.Client.Content;
using UnityEngine;
using UnityEngine.UI;

namespace OperationBlacktide.Client.UI
{
    /// <summary>Prism's shared UGUI palette. Legacy names are kept for existing prefabs and authoring tools.</summary>
    public static class BlackGoldTheme
    {
        public static readonly Color Coral = new Color32(255, 101, 78, 255);
        public static readonly Color Mint = new Color32(96, 255, 228, 255);
        public static readonly Color Violet = new Color32(196, 152, 255, 255);
        public static readonly Color Ink = new Color32(16, 21, 37, 255);
        public static readonly Color Surface = new Color32(23, 34, 58, 245);
        public static readonly Color Text = new Color32(255, 250, 239, 255);
        public static readonly Color Muted = new Color32(173, 189, 210, 255);
        public static readonly Color OnAccent = Ink;
        public static readonly Color Gold = Coral;
        public static readonly Color GoldLight = Text;

        // Atlas coordinates stay independent of catalog sorting and the player's active team.
        private static Dictionary<string, Sprite> portraits;
        public static Sprite Portrait(AgentModelDefinition agent)
        {
            if (agent == null || string.IsNullOrEmpty(agent.id)) return agent?.portrait;
            if (portraits == null)
            {
                portraits = new Dictionary<string, Sprite>(10);
                var atlas = Resources.Load<Texture2D>("UI/Prism/Roster");
                if (atlas != null)
                {
                    string[] ids = { "ctm_fbi", "ctm_gendarmerie_varianta", "ctm_sas", "ctm_st6_variante",
                        "ctm_swat_variante", "tm_balkan_variantf", "tm_jungle_raider_varianta", "tm_leet_varianta",
                        "tm_phoenix", "tm_professional_varf" };
                    // Inset from the painted dividers and frame the eyes in the upper third.
                    int size = Mathf.FloorToInt(atlas.width / 5f) - 4;
                    for (int i = 0; i < ids.Length; i++)
                    {
                        int x = Mathf.RoundToInt((i % 5) * atlas.width / 5f) + 2;
                        int y = atlas.height - (i / 5) * (atlas.height / 2) - size - 2;
                        var sprite = Sprite.Create(atlas, new Rect(x, y, size, size),
                            new Vector2(.5f, .5f), 100f, 0, SpriteMeshType.FullRect);
                        sprite.name = ids[i];
                        portraits.Add(ids[i], sprite);
                    }
                }
            }
            return portraits.TryGetValue(agent.id, out var portrait) && portrait != null ? portrait : agent.portrait;
        }

        public static RectTransform Crest(Transform parent, Vector2 anchor, Vector2 position, float size)
        {
            var crest = parent.Find("PrismCrest") as RectTransform;
            if (crest == null)
            {
                var go = new GameObject("PrismCrest", typeof(RectTransform), typeof(PrismCrest));
                go.layer = parent.gameObject.layer;
                go.GetComponent<PrismCrest>().raycastTarget = false;
                crest = (RectTransform)go.transform;
                crest.SetParent(parent, false);
            }
            crest.anchorMin = crest.anchorMax = anchor;
            crest.pivot = new Vector2(.5f, .5f);
            crest.sizeDelta = Vector2.one * size;
            crest.anchoredPosition = position;
            return crest;
        }

        public static void Apply(GameObject root)
        {
            foreach (var label in root.GetComponentsInChildren<Text>(true))
                label.color = Remap(label.color);
            foreach (var image in root.GetComponentsInChildren<Image>(true))
            {
                if (image.sprite == null) image.color = Remap(image.color);
                if (image.GetComponent<Selectable>() != null || image.GetComponent<UIGlassEffect>() != null) continue;
                // Leave artwork, masks, status fills, invisible dismiss areas and full-screen backdrops alone.
                var size = image.rectTransform.sizeDelta;
                if (image.sprite != null || image.type == Image.Type.Filled || image.color.a < .15f ||
                    size.x < 100 || size.y < 40 || image.GetComponent<Mask>() != null ||
                    image.GetComponent<RectMask2D>() != null || image.name.Contains("Background") ||
                    image.name.Contains("Veil") || image.name.Contains("Blocker") ||
                    (size.x >= 1400 && size.y >= 800)) continue;
                if (image.color.r < .23f && image.color.g < .28f && image.color.b < .32f)
                    SurfaceFor(image);
            }
            foreach (var angled in root.GetComponentsInChildren<UIAngledGraphic>(true))
                if (angled.GetComponent<Selectable>() == null && angled.GetComponent<UIGlassEffect>() == null) SurfaceFor(angled);
            foreach (var control in root.GetComponentsInChildren<Selectable>(true))
                Style(control);
        }

        public static UIGlassEffect SurfaceFor(Graphic graphic, UIGlassEffect.Kind kind = UIGlassEffect.Kind.Panel)
        {
            if (graphic == null) return null;
            var effect = graphic.GetComponent<UIGlassEffect>();
            if (effect == null) effect = graphic.gameObject.AddComponent<UIGlassEffect>();
            effect.SetKind(kind);
            return effect;
        }

        public static void Style(Selectable control, bool? primary = null)
        {
            if (control == null) return;
            UISoundFeedback.Attach(control);
            var graphic = control.targetGraphic;
            if (graphic == null || control.name == "Dismiss" || control.name.Contains("Blocker")) return;
            var existing = graphic.GetComponent<UIGlassEffect>();
            // A toggle or scrollbar delegates its graphic to a child. A press handler on that child
            // would take pointer capture from the Selectable, breaking click, drag and keyboard parity.
            if (control is Toggle || control is Slider || control is Scrollbar || graphic.gameObject != control.gameObject)
            {
                if (existing != null)
                {
                    existing.enabled = false;
                    graphic.material = null;
                }
                return;
            }
            if (graphic is Text || graphic is RawImage) return;
            var kind = control is InputField ? UIGlassEffect.Kind.Input :
                !primary.HasValue && existing != null ? existing.Style :
                (primary ?? (IsGold(graphic.color) || IsGold(control.colors.normalColor))) ?
                UIGlassEffect.Kind.Primary : UIGlassEffect.Kind.Button;
            if (existing == null || existing.Style != kind) SurfaceFor(graphic, kind);
            control.transition = Selectable.Transition.None;
            graphic.canvasRenderer.SetColor(Color.white);
            if (control is InputField input)
            {
                input.customCaretColor = true;
                input.caretColor = Mint;
                input.selectionColor = new Color(Mint.r, Mint.g, Mint.b, .26f);
                if (input.textComponent != null) input.textComponent.color = Text;
                if (input.placeholder != null) input.placeholder.color = Muted;
            }
            else if (kind == UIGlassEffect.Kind.Primary || primary.HasValue || existing == null)
            {
                bool action = kind == UIGlassEffect.Kind.Primary;
                var label = control.GetComponentInChildren<Text>(true);
                if (label != null)
                {
                    label.color = action ? OnAccent : Text;
                    if (action) label.fontStyle = FontStyle.Bold;
                }
                foreach (var image in control.GetComponentsInChildren<Image>(true))
                    if (image.name == "Arrow1" || image.name == "Arrow2" ||
                        image.name == "ChevronTop" || image.name == "ChevronBottom")
                        image.color = action ? OnAccent : Text;
            }
        }

        public static void Select(Selectable control, bool selected)
        {
            if (control == null || control.targetGraphic == null) return;
            var effect = control.targetGraphic.GetComponent<UIGlassEffect>();
            if (effect == null)
            {
                Style(control);
                effect = control.targetGraphic.GetComponent<UIGlassEffect>();
            }
            if (effect != null) effect.Selected = selected;
        }

        // The editor still encounters authored amber accents in older panels.
        public static bool IsGold(Color c) =>
            (c.r > .6f && c.g > .48f && c.g < c.r * .95f && c.b < c.g * .82f) ||
            (c.r > .99f && Mathf.Abs(c.g - Coral.g) < .01f && Mathf.Abs(c.b - Coral.b) < .01f);

        public static Color Remap(Color color)
        {
            Color32 rgb = color;
            int value = (rgb.r << 16) | (rgb.g << 8) | rgb.b;
            Color target;
            switch (value)
            {
                case 0xFFCB5E: target = Coral; break;
                case 0xFFF5C8:
                case 0xEEEBE1: target = Text; break;
                case 0xA3A9AD: target = Muted; break;
                case 0x0A0C0F: target = Ink; break;
                case 0x16191D: target = Surface; break;
                default: return color;
            }
            target.a = color.a;
            return target;
        }
    }
}
