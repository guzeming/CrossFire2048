using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace OperationBlacktide.Client.UI
{
    /// <summary>Prism's instanced surface state, encoded in vertices to share one material across the canvas.</summary>
    [ExecuteAlways, DisallowMultipleComponent, RequireComponent(typeof(Graphic))]
    public sealed class UIGlassEffect : BaseMeshEffect, IPointerEnterHandler, IPointerExitHandler,
        IPointerDownHandler, IPointerUpHandler, ISelectHandler, IDeselectHandler, ISubmitHandler
    {
        // Serialized in existing prefabs. Values must match the shader.
        public enum Kind { Panel, Button, Primary, Input, Tab, Rail }
        [SerializeField] private Kind kind;
        [SerializeField] private bool selected;
        private Selectable control;
        private bool hovered, pressed, focused;
        private float emphasis, depression, disabled, selection, flash, submitTime;
        private static Material sharedMaterial;
        public Kind Style => kind;
        public bool Selected
        {
            get => selected;
            set
            {
                if (selected == value) return;
                selected = value;
                if (value && isActiveAndEnabled) flash = 1;
                Dirty();
            }
        }

        public void SetKind(Kind value)
        {
            kind = value;
            Configure();
            Dirty();
        }

        protected override void OnEnable()
        {
            base.OnEnable();
            Configure();
            selection = selected ? 1 : 0;
            disabled = control != null && !control.IsInteractable() ? 1 : 0;
        }
        protected override void OnDisable()
        {
            hovered = pressed = focused = false;
            emphasis = depression = flash = submitTime = 0;
            base.OnDisable();
        }
        protected override void OnCanvasHierarchyChanged()
        {
            base.OnCanvasHierarchyChanged();
            if (isActiveAndEnabled) Configure();
        }
        private void Configure()
        {
            if (graphic == null || !enabled) return;
            control = GetComponent<Selectable>();
            if (sharedMaterial == null) sharedMaterial = Resources.Load<Material>("UI/Theme/BlackGoldGlass");
            if (sharedMaterial != null && graphic.material != sharedMaterial) graphic.material = sharedMaterial;
            var canvas = graphic.canvas;
            const AdditionalCanvasShaderChannels channels =
                AdditionalCanvasShaderChannels.TexCoord1 | AdditionalCanvasShaderChannels.TexCoord2;
            if (canvas != null && (canvas.additionalShaderChannels & channels) != channels)
                canvas.additionalShaderChannels |= channels;
        }

        private void LateUpdate()
        {
            if (!Application.isPlaying || control == null) return;
            bool live = control.IsInteractable();
            float dt = Time.unscaledDeltaTime;
            submitTime = Mathf.Max(0, submitTime - dt);
            float next = Mathf.MoveTowards(emphasis, live && (hovered || focused) ? 1 : 0, dt / .12f);
            float down = Mathf.MoveTowards(depression, live && (pressed || submitTime > 0) ? 1 : 0, dt / .065f);
            float faded = Mathf.MoveTowards(disabled, live ? 0 : 1, dt / .15f);
            float mark = Mathf.MoveTowards(selection, selected ? 1 : 0, dt / .16f);
            float pulse = Mathf.MoveTowards(flash, 0, dt / .29f);
            if (next == emphasis && down == depression && faded == disabled && mark == selection && pulse == flash) return;
            emphasis = next;
            depression = down;
            disabled = faded;
            selection = mark;
            flash = pulse;
            Dirty();
        }

        private void Dirty() { if (graphic != null) graphic.SetVerticesDirty(); }
        public void OnPointerEnter(PointerEventData e) { hovered = true; }
        public void OnPointerExit(PointerEventData e) { hovered = false; pressed = false; }
        public void OnPointerDown(PointerEventData e)
        {
            if (e.button != PointerEventData.InputButton.Left || control == null || !control.IsInteractable()) return;
            pressed = true;
            flash = 1;
        }
        public void OnPointerUp(PointerEventData e) { pressed = false; }
        public void OnSelect(BaseEventData e)
        {
            // A mouse click leaves the EventSystem selection on the last button. Only keyboard focus
            // should persist after pointer exit, except while a text field is being edited.
            focused = control is InputField || !(e is PointerEventData);
        }
        public void OnDeselect(BaseEventData e) { focused = pressed = false; }
        public void OnSubmit(BaseEventData e)
        {
            if (control == null || !control.IsInteractable()) return;
            submitTime = .10f;
            flash = 1;
        }

        public override void ModifyMesh(VertexHelper mesh)
        {
            if (!IsActive() || graphic == null || sharedMaterial == null) return;
            Rect rect = graphic.GetPixelAdjustedRect();
            if (rect.width <= 0 || rect.height <= 0) return;
            mesh.Clear();
            float mark = Application.isPlaying && control != null ? selection : selected ? 1 : 0;
            float dim = Application.isPlaying ? disabled : control != null && !control.IsInteractable() ? 1 : 0;
            for (int i = 0; i < 4; i++)
            {
                float u = i == 0 || i == 3 ? 0 : 1;
                float v = i < 2 ? 0 : 1;
                var vertex = UIVertex.simpleVert;
                vertex.position = new Vector3(rect.xMin + u * rect.width, rect.yMin + v * rect.height);
                vertex.color = Color.white;
                vertex.uv0 = new Vector2(u, v);
                vertex.uv1 = new Vector4(rect.width, rect.height, (float)kind, emphasis);
                vertex.uv2 = new Vector4(depression, dim, mark, flash);
                mesh.AddVert(vertex);
            }
            mesh.AddTriangle(0, 1, 2);
            mesh.AddTriangle(2, 3, 0);
        }
    }
}
