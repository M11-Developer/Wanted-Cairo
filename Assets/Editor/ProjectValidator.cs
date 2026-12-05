// WANTED: CAIRO — in-Unity project validator (menu: WANTED → Validate Project)
// Checks required runtime assets, voice files, URP wiring and reports a checklist.
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Wesh.EditorTools
{
    public static class ProjectValidator
    {
        [MenuItem("WANTED/Validate Project")]
        public static void Validate()
        {
            var errors = new List<string>();
            var warnings = new List<string>();
            var ok = new List<string>();

            void Need(string rel, string label)
            {
                string p = Path.Combine(Application.dataPath, rel);
                if (File.Exists(p)) ok.Add(label + "  ✓  " + rel);
                else errors.Add("MISSING " + label + ": " + rel);
            }

            // pipeline
            Need("Game/Resources/Rendering/URP_Pipeline.asset", "URP pipeline");
            Need("Game/Resources/Rendering/URP_Renderer.asset", "URP renderer");
            Need("Game/Scenes/Boot.unity", "Boot scene");

            // fonts
            foreach (var f in new[] { "Cairo-Regular", "Cairo-Bold", "Tajawal-Regular", "Almarai-Regular", "Almarai-Bold" })
                Need("Game/Resources/Fonts/" + f + ".ttf", "font " + f);

            // atlases + roads
            string texDir = Path.Combine(Application.dataPath, "Game/Resources/Textures");
            if (Directory.Exists(texDir))
            {
                int n = Directory.GetFiles(texDir, "*.png", SearchOption.AllDirectories).Length;
                if (n >= 10) ok.Add("textures: " + n + " PNG ✓");
                else warnings.Add("textures: only " + n + " PNG (expected ≥10)");
            }
            else errors.Add("MISSING Textures directory");

            // models
            string modelDir = Path.Combine(Application.dataPath, "Game/Resources/Models");
            if (Directory.Exists(modelDir))
            {
                int n = Directory.GetFiles(modelDir, "*.fbx", SearchOption.AllDirectories).Length;
                if (n >= 20) ok.Add("models: " + n + " FBX ✓");
                else warnings.Add("models: only " + n + " FBX (expected ≥20)");
            }
            else errors.Add("MISSING Models directory");

            // voices
            string voiceDir = Path.Combine(Application.dataPath, "Game/Resources/Audio/Voices");
            if (Directory.Exists(voiceDir))
            {
                int n = Directory.GetFiles(voiceDir, "*.wav", SearchOption.AllDirectories).Length;
                if (n >= 55) ok.Add("voices: " + n + " WAV ✓");
                else warnings.Add("voices: only " + n + " WAV (expected ≥55)");
            }
            else errors.Add("MISSING Voices directory");

            // sfx families
            foreach (var sub in new[] { "Player", "UI", "Radio", "Missions", "SFX", "Ambience" })
            {
                string d = Path.Combine(Application.dataPath, "Game/Resources/Audio/" + sub);
                if (Directory.Exists(d) && Directory.GetFiles(d, "*.wav", SearchOption.AllDirectories).Length > 0)
                    ok.Add("audio/" + sub + " ✓");
                else warnings.Add("audio/" + sub + " empty or missing");
            }

            // scripts
            string scr = Path.Combine(Application.dataPath, "Scripts");
            int cs = Directory.Exists(scr) ? Directory.GetFiles(scr, "*.cs", SearchOption.AllDirectories).Length : 0;
            if (cs >= 7) ok.Add("scripts: " + cs + " C# ✓");
            else errors.Add("scripts: only " + cs + " (expected ≥7)");

            // report
            Debug.Log("=== WANTED: CAIRO — validation report ===\n" +
                      "OK (" + ok.Count + "):\n  " + string.Join("\n  ", ok) +
                      (warnings.Count > 0 ? "\nWARNINGS (" + warnings.Count + "):\n  " + string.Join("\n  ", warnings) : "") +
                      (errors.Count > 0 ? "\nERRORS (" + errors.Count + "):\n  " + string.Join("\n  ", errors) : "\nNo errors."));
            if (errors.Count > 0)
                Debug.LogError("Validation FAILED with " + errors.Count + " error(s).");
            else
                Debug.Log("Validation PASSED" + (warnings.Count > 0 ? " with " + warnings.Count + " warning(s)." : " — all checks green."));
        }
    }
}
