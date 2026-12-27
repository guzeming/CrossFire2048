Shader "OperationBlacktide/UI/Prism"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _StencilComp ("Stencil Comparison", Float) = 8
        _Stencil ("Stencil ID", Float) = 0
        _StencilOp ("Stencil Operation", Float) = 0
        _StencilWriteMask ("Stencil Write Mask", Float) = 255
        _StencilReadMask ("Stencil Read Mask", Float) = 255
        _ColorMask ("Color Mask", Float) = 15
        [Toggle(UNITY_UI_ALPHACLIP)] _UseUIAlphaClip ("Use Alpha Clip", Float) = 0
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "IgnoreProjector"="True" "RenderType"="Transparent" "PreviewType"="Plane" }
        Stencil { Ref [_Stencil] Comp [_StencilComp] Pass [_StencilOp] ReadMask [_StencilReadMask] WriteMask [_StencilWriteMask] }
        Cull Off Lighting Off ZWrite Off ZTest [unity_GUIZTestMode]
        Blend SrcAlpha OneMinusSrcAlpha
        ColorMask [_ColorMask]
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #pragma multi_compile_local _ UNITY_UI_CLIP_RECT
            #pragma multi_compile_local _ UNITY_UI_ALPHACLIP
            #include "UnityCG.cginc"
            #include "UnityUI.cginc"

            struct appdata
            {
                float4 vertex : POSITION;
                float4 color : COLOR;
                float2 uv : TEXCOORD0;
                float4 surface : TEXCOORD1;
                float4 state : TEXCOORD2;
            };
            struct v2f
            {
                float4 vertex : SV_POSITION;
                float4 color : COLOR;
                float2 uv : TEXCOORD0;
                float4 surface : TEXCOORD1;
                float4 state : TEXCOORD2;
                float2 local : TEXCOORD3;
            };
            float4 _ClipRect;
            v2f vert(appdata v)
            {
                v2f o;
                o.local = v.vertex.xy;
                o.vertex = UnityObjectToClipPos(v.vertex);
                o.color = v.color;
                o.uv = v.uv;
                o.surface = v.surface;
                o.state = v.state;
                return o;
            }

            // Positive distances are inside. All cuts and rules are in canvas units.
            float coverage(float distanceToEdge, float aa)
            {
                return saturate(.5 + distanceToEdge / aa);
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float2 size = i.surface.xy;
                float2 p = i.uv * size;
                float2 q = size - p;
                float kind = i.surface.z;
                float hover = smoothstep(0, 1, i.surface.w);
                float push = i.state.x, dim = i.state.y, chosen = smoothstep(0, 1, i.state.z);
                float pulse = i.state.w;
                float primary = 1 - step(.1, abs(kind - 2));
                float tab = 1 - step(.1, abs(kind - 4));
                float field = 1 - step(.1, abs(kind - 3));
                float panel = 1 - step(.1, kind);
                float rail = step(4.5, kind);
                float2 inset = min(p, q);
                float cut = min(min(size.x, size.y) * .19, 9 + 8 * primary + 6 * panel);
                float diagonal = min(p.x + q.y, q.x + p.y);
                float dist = min(min(inset.x, inset.y), (diagonal - cut) * .7071) - push * 1.8;
                float aa = max(.65, fwidth(dist));
                float edge = 1 - coverage(dist - 1.2, aa);
                float alpha = coverage(dist, aa);
                float3 coral = float3(1, .3961, .3059);
                float3 mint = float3(.3765, 1, .8941);
                float3 sand = float3(1, .9804, .9373);
                float3 ink = float3(.0627, .0824, .1451);
                float3 slate = float3(.099, .151, .248);

                // Raised planes, with a pair of oblique cuts parallel to the fold in the team crest.
                float skew = q.x + p.y * .48;
                float facet = coverage(size.y * .94 - skew, aa);
                float split = coverage(size.y * .55 - skew, aa);
                float3 col = lerp(slate, ink, .47 * panel + .8 * field + .48 * rail);
                col += (facet - split) * float3(.025,.026,.044) * (1 - field - rail);
                col += hover * float3(.052,.078,.11);
                col = lerp(col, float3(.079,.249,.29), chosen * .78);
                float opacity = .925 + hover * .065;
                opacity = lerp(opacity, .96, panel);
                opacity = lerp(opacity, .56 + hover * .31 + chosen * .13, tab);
                opacity = lerp(opacity, .975 * (1 - smoothstep(.64, 1.0, i.uv.x)), rail);

                // A separate high-contrast fill keeps dark action labels readable through the whole animation.
                float3 action = lerp(coral, float3(1,.554,.412), hover);
                action += (facet - split) * float3(0,.055,.063);
                action -= split * float3(.035,.042,.02);
                action = lerp(action, sand, push * .49);
                col = lerp(col, action, primary);
                opacity = lerp(opacity, 1, primary);
                float3 rim = lerp(float3(.265,.37,.473), mint, max(hover, chosen));
                col = lerp(col, rim, edge * (.44 + .5 * max(chosen,hover)) * (1 - primary - rail));
                col = lerp(col, sand, edge * primary * (.32 + hover * .43));

                // Tabs have a growing underline, inputs a travelling caret rule, rows a left seat marker.
                float fill = max(chosen, hover * .64);
                float under = coverage(3.5 - p.y, aa) * coverage(fill * size.x - p.x, aa);
                float caret = coverage(2.5 - p.y, aa) * coverage(hover * size.x - p.x, aa);
                float stripe = coverage(4.5 - p.x, aa) * coverage(inset.y - 6, aa);
                float rule = max(tab * under, max(field * caret, stripe * (1 - tab - field) * chosen));
                col = lerp(col, mint, rule);
                opacity = max(opacity, rule);

                float corner = coverage(4.0 - q.y, aa) * coverage(min(54.0, size.x * .18) - p.x, aa);
                col = lerp(col, coral, corner * max(panel,rail));
                // A single travelling slash on pointer down, submit or selection. No global clock or idle shimmer.
                float sweep = i.uv.x - (i.uv.y - .5) * .17 - lerp(1.18, -.18, pulse);
                float gleam = (1 - smoothstep(.044, .052, abs(sweep))) * saturate(pulse * 4);
                col = lerp(col, sand, gleam * (.13 + .1 * primary));
                col *= 1 - push * (1 - primary) * .16;
                col = lerp(col, lerp(float3(.145,.179,.246), float3(.535,.59,.676), primary), dim);
                alpha *= saturate(opacity) * i.color.a;
                #ifndef UNITY_COLORSPACE_GAMMA
                    col = GammaToLinearSpace(col);
                #endif
                #ifdef UNITY_UI_CLIP_RECT
                    alpha *= UnityGet2DClipping(i.local, _ClipRect);
                #endif
                #ifdef UNITY_UI_ALPHACLIP
                    clip(alpha - .001);
                #endif
                return fixed4(saturate(col), alpha);
            }
            ENDCG
        }
    }
}
