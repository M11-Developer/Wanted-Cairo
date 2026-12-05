// WANTED: CAIRO — runtime URP post-processing (bloom, vignette, color grading, ACES tonemap)
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Wesh
{
    public static class PostFx
    {
        public static void Apply(Camera cam)
        {
            if (cam == null || !Core.UrpActive) return;
            var data = cam.GetUniversalAdditionalCameraData();
            data.renderPostProcessing = true;
            if (GameObject.Find("__PostFx") != null) return;

            var go = new GameObject("__PostFx");
            Object.DontDestroyOnLoad(go);
            var vol = go.AddComponent<Volume>();
            vol.isGlobal = true;
            vol.priority = 0f;
            var p = vol.profile; // runtime instance profile, no asset YAML needed

            var bloom = p.Add<Bloom>(true);
            bloom.threshold.value = 0.82f;
            bloom.intensity.value = 0.5f;
            bloom.scatter.value = 0.7f;

            var vig = p.Add<Vignette>(true);
            vig.intensity.value = 0.2f;
            vig.smoothness.value = 0.42f;

            var grade = p.Add<ColorAdjustments>(true);
            grade.postExposure.value = 0.1f;
            grade.saturation.value = 8f;
            grade.contrast.value = 14f;

            var tm = p.Add<Tonemapping>(true);
            tm.mode.value = TonemappingMode.ACES;
        }
    }
}
