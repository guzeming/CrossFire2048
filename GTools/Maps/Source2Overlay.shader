Shader "Blacktide/Source2 Overlay"
{
    Properties
    {
        _BaseMap("Color", 2D) = "white" {}
        _BaseColor("Tint", Color) = (1,1,1,1)
        _Cutoff("Alpha cutoff", Range(0,1)) = 0
        _Multiply("Modulate 2x", Float) = 0
        _VertexTint("Vertex tint", Float) = 0
        _Lit("Lit", Float) = 1
        [HideInInspector] _SrcBlend("Source blend", Float) = 5
        [HideInInspector] _DstBlend("Destination blend", Float) = 10
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent-10" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend [_SrcBlend] [_DstBlend]
            ZWrite Off
            Cull Off
            Offset -1, -1
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST, _BaseColor;
                float _Cutoff, _Multiply, _VertexTint, _Lit;
            CBUFFER_END
            struct Attributes { float4 positionOS:POSITION; float3 normalOS:NORMAL; float2 uv:TEXCOORD0; float4 color:COLOR; };
            struct Varyings { float4 positionCS:SV_POSITION; float3 positionWS:TEXCOORD0; float3 normalWS:TEXCOORD1; float2 uv:TEXCOORD2; float4 color:COLOR; };
            Varyings Vert(Attributes v)
            {
                Varyings o;
                o.positionWS=TransformObjectToWorld(v.positionOS.xyz);
                o.positionCS=TransformWorldToHClip(o.positionWS);
                o.normalWS=TransformObjectToWorldNormal(v.normalOS);
                o.uv=TRANSFORM_TEX(v.uv,_BaseMap); o.color=lerp(1,v.color,_VertexTint);
                return o;
            }
            half4 Frag(Varyings i):SV_Target
            {
                half4 c=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,i.uv);
                if (_Multiply>0.5) c.rgb=LinearToSRGB(c.rgb);
                c*=_BaseColor*i.color;
                clip(c.a-_Cutoff);
                if (_Multiply>0.5) return half4(lerp(half3(.5,.5,.5),c.rgb,c.a),1);
                Light light=GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 illumination=SampleSH(normalize(i.normalWS))+light.color*saturate(dot(normalize(i.normalWS),light.direction))*light.shadowAttenuation;
                c.rgb*=lerp(half3(1,1,1),illumination,_Lit);
                return c;
            }
            ENDHLSL
        }
    }
}
