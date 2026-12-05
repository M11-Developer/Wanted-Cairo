// WANTED: CAIRO — core services: assets, materials, arabic shaping, audio, events
using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Wesh
{
    // scene-less service host (added by Bootstrap)
    public class Core : MonoBehaviour
    {
        void Awake()
        {
            if (GetComponent<AudioDirector>() == null) gameObject.AddComponent<AudioDirector>();
        }
    }

    public static class Assets
    {
        static readonly Dictionary<string, GameObject> _prefabs = new Dictionary<string, GameObject>();
        static readonly Dictionary<string, AudioClip> _clips = new Dictionary<string, AudioClip>();
        static readonly Dictionary<string, Texture2D> _tex = new Dictionary<string, Texture2D>();

        public static GameObject Prefab(string path)
        {
            if (_prefabs.TryGetValue(path, out var p)) return p;
            p = Resources.Load<GameObject>(path);
            if (p == null) Debug.LogError("Missing prefab: " + path);
            _prefabs[path] = p;
            return p;
        }

        public static AudioClip Clip(string path)
        {
            if (_clips.TryGetValue(path, out var c)) return c;
            c = Resources.Load<AudioClip>(path);
            if (c == null) Debug.LogError("Missing audio: " + path);
            _clips[path] = c;
            return c;
        }

        public static Texture2D Tex(string path)
        {
            if (_tex.TryGetValue(path, out var t)) return t;
            t = Resources.Load<Texture2D>(path);
            if (t == null) Debug.LogError("Missing texture: " + path);
            _tex[path] = t;
            return t;
        }

        public static AnimationClip[] Clips(string path)
        {
            var all = Resources.LoadAll<AnimationClip>(path);
            if (all == null || all.Length == 0) Debug.LogError("No clips under: " + path);
            return all;
        }
    }

    // -------------------------------------------------- materials (URP Lit or Standard)
    public static class Mats
    {
        static Shader _lit, _std;
        static readonly Dictionary<string, Material> _cache = new Dictionary<string, Material>();

        static Shader Lit()
        {
            if (_lit == null) _lit = Shader.Find("Universal Render Pipeline/Lit");
            return _lit;
        }
        static Shader Std()
        {
            if (_std == null) _std = Shader.Find("Standard");
            return _std;
        }
        public static bool UrpActive => UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline != null;

        public static Material Get(string key, string texPath, Color tint, bool transparent = false,
            float smooth = 0.1f, float metallic = 0f, Color? emission = null)
        {
            var ck = key + texPath + tint + transparent + emission;
            if (_cache.TryGetValue(ck, out var m)) return m;
            var shader = UrpActive ? Lit() : Std();
            m = new Material(shader) { name = ck };
            var tex = texPath != null ? Assets.Tex(texPath) : null;
            if (UrpActive)
            {
                if (tex != null) m.SetTexture("_BaseMap", tex);
                m.SetColor("_BaseColor", tint);
                m.SetFloat("_Smoothness", smooth);
                m.SetFloat("_Metallic", metallic);
                if (emission.HasValue)
                {
                    m.EnableKeyword("_EMISSION");
                    m.SetColor("_EmissionColor", emission.Value);
                }
                if (transparent)
                {
                    m.SetFloat("_Surface", 1);
                    m.SetFloat("_Blend", 0);
                    m.SetOverrideTag("RenderType", "Transparent");
                    m.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
                    m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
                    m.SetInt("_ZWrite", 0);
                    m.DisableKeyword("_SURFACE_TYPE_TRANSPARENT");
                    m.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;
                }
            }
            else
            {
                if (tex != null) m.mainTexture = tex;
                m.color = tint;
                m.SetFloat("_Glossiness", smooth);
                m.SetFloat("_Metallic", metallic);
                if (emission.HasValue)
                {
                    m.EnableKeyword("_EMISSION");
                    m.SetColor("_EmissionColor", emission.Value);
                }
                if (transparent)
                {
                    m.SetFloat("_Mode", 3);
                    m.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
                    m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
                    m.SetInt("_ZWrite", 0);
                    m.DisableKeyword("_ALPHATEST_ON");
                    m.EnableKeyword("_ALPHABLEND_ON");
                    m.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;
                }
            }
            _cache[ck] = m;
            return m;
        }
    }

    // -------------------------------------------------- arabic shaping (presentation forms)
    // Self-contained reshaper: maps Arabic letters to their isolated/initial/medial/final
    // presentation forms and reorders RTL runs so legacy Unity Text renders connected script.
    public static class ArabicShaper
    {
        // index by unicode-0x0621
        static readonly int[,] F = new int[23, 4]
        {
            // iso, fin, ini, medi  (0 = unsupported -> base char)
            {0xFE80,0xFE80,0,0},           // hamza
            {0xFE8F,0xFE90,0xFE91,0xFE92}, // alef-wasla
            {0xFE93,0xFE94,0,0},           // teh marbuta
            {0xFE95,0xFE96,0xFE97,0xFE98}, // teh
            {0xFE99,0xFE9A,0xFE9B,0xFE9C}, // theh
            {0xFE8D,0xFE8E,0,0},           // alef
            {0xFE9D,0xFE9E,0xFE9F,0xFEA0}, // jeem
            {0xFEA1,0xFEA2,0xFEA3,0xFEA4}, // hah
            {0xFEA5,0xFEA6,0xFEA7,0xFEA8}, // khah
            {0xFEA9,0xFEAA,0,0},           // dal
            {0xFEAB,0xFEAC,0,0},           // thal
            {0xFEAD,0xFEAE,0,0},           // reh
            {0xFEB0,0xFEB1,0,0},           // zain
            {0xFEB2,0xFEB3,0xFEB4,0xFEB5}, // seen
            {0xFEB6,0xFEB7,0xFEB8,0xFEB9}, // sheen
            {0xFEBA,0xFEBB,0xFEBC,0xFEBD}, // sad
            {0xFEBE,0xFEBF,0xFEC0,0xFEC1}, // dad
            {0xFEC3,0xFEC4,0xFEC5,0xFEC6}, // tah
            {0xFEC7,0xFEC8,0xFEC9,0xFECA}, // zah
            {0xFECB,0xFECC,0xFECD,0xFECE}, // ain
            {0xFECF,0xFED0,0xFED1,0xFED2}, // ghain
            {0xFED3,0xFED4,0xFED5,0xFED6}, // feh
            {0xFED7,0xFED8,0xFED9,0xFEDA}, // qaf
        };
        // letters beyond the table range handled: kaf(0xFEE3..), lam(0xFEDD..), meem, noon, heh, waw, yeh
        static readonly int[,] G = new int[10, 4]
        {
            {0xFEDD,0xFEDE,0xFEDF,0xFEE0}, // lam   idx0 (0xFEDD-0xFEDD)
            {0xFEE3,0xFEE4,0xFEE5,0xFEE6}, // meem  (0xFEE3)
            {0xFEE7,0xFEE8,0xFEE9,0xFEEA}, // noon
            {0xFEEB,0xFEEC,0,0},           // heh
            {0xFEEE,0xFEEF,0,0},           // waw
            {0xFEF1,0xFEF2,0xFEF3,0xFEF4}, // yeh
            {0xFE83,0xFE84,0,0},           // alef madda? (0xFE83 = alef w/ madda iso) -> treat standalone
            {0xFE85,0xFE86,0,0},           // alef hamza above
            {0xFE87,0xFE88,0,0},           // alef hamza below
            {0xFBFC,0,0,0},                // placeholder
        };
        static readonly Dictionary<char, int> Extra = new Dictionary<char, int>
        {
            {'ك',0},{'ل',1},{'م',2},{'ن',3},{'ه',4},{'و',5},{'آ',6},{'أ',7},{'إ',8},
        };
        const char Lam = 'ل', Alef = 'آ'; // lam-alef ligature handled below

        public static bool NeedsShaping(string s)
        {
            foreach (char c in s) if (c >= '\u0621' && c <= '\u064A') return true;
            return false;
        }

        public static string Shape(string s)
        {
            if (string.IsNullOrEmpty(s) || !NeedsShaping(s)) return s;
            var chars = new List<char>(s);
            // 1) lam+alef ligatures
            for (int i = 0; i < chars.Count - 1; i++)
            {
                if (chars[i] == Lam)
                {
                    char a = chars[i + 1];
                    int lig = a == 'ا' ? 0xFEFB : a == 'آ' ? 0xFEF5 : a == 'أ' ? 0xFEF7 : a == 'إ' ? 0xFEF9 : 0;
                    if (lig != 0)
                    {
                        chars[i] = (char)lig;
                        chars.RemoveAt(i + 1);
                    }
                }
            }
            // 2) contextual forms
            var outp = new char[chars.Count];
            for (int i = 0; i < chars.Count; i++)
            {
                char c = chars[i];
                int[] f = Lookup(c);
                if (f == null) { outp[i] = c; continue; }
                bool prevConn = i > 0 && ConnectsForward(chars[i - 1]);
                bool nextConn = i < chars.Count - 1 && ConnectsBackward(chars[i + 1]);
                int form;
                if (f[2] == 0 && f[3] == 0) form = prevConn && f[1] != 0 ? f[1] : f[0]; // non-joining letters
                else if (prevConn && nextConn) form = f[3];
                else if (prevConn) form = f[1];
                else if (nextConn) form = f[2];
                else form = f[0];
                if (form == 0) form = f[0];
                outp[i] = (char)form;
            }
            // 3) reverse whole string for RTL, but keep embedded LTR runs (latin/numbers) in order
            var res = new System.Text.StringBuilder(outp.Length);
            int j = outp.Length - 1;
            while (j >= 0)
            {
                if (IsLatinish(outp[j]))
                {
                    int st = j;
                    while (st >= 0 && IsLatinish(outp[st])) st--;
                    for (int k = st + 1; k <= j; k++) res.Append(outp[k]);
                    j = st;
                }
                else { res.Append(outp[j]); j--; }
            }
            return res.ToString();
        }

        static bool IsLatinish(char c) => (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
                                          (c >= '0' && c <= '9') || c == '.' || c == ',' || c == '%' || c == ':';

        static int[] Lookup(char c)
        {
            if (c >= '\u0621' && c <= '\u0637')
            {
                int row = c - '\u0621';
                if (row < 23) return new[] { F[row, 0], F[row, 1], F[row, 2], F[row, 3] };
            }
            if (Extra.TryGetValue(c, out int g))
            {
                var r = g < 10 ? new[] { G[g, 0], G[g, 1], G[g, 2], G[g, 3] } : null;
                return r;
            }
            return null;
        }

        static bool ConnectsForward(char c)  // can letter before it connect INTO it (it accepts from right)
        {
            if (c == 'ا' || c == 'آ' || c == 'أ' || c == 'إ' || c == 'د' || c == 'ذ' || c == 'ر' || c == 'ز' || c == 'و' || c == 'ة') return false;
            if (c >= '\u0621' && c <= '\u064A') return true;
            return false;
        }
        static bool ConnectsBackward(char c) // letter can connect to the one after it (draws leftward line)
        {
            if (c == 'ا' || c == 'آ' || c == 'أ' || c == 'إ' || c == 'د' || c == 'ذ' || c == 'ر' || c == 'ز' || c == 'و' || c == 'ء') return false;
            if (c >= '\u0621' && c <= '\u064A') return true;
            return false;
        }
    }

    // -------------------------------------------------- audio director
    public class AudioDirector : MonoBehaviour
    {
        public static AudioDirector I;
        public AudioSource Amb, Music, Sfx;
        string _ambId;
        float _ambFade = 1f;

        void Awake()
        {
            I = this;
            Amb = gameObject.AddComponent<AudioSource>(); Amb.loop = true; Amb.playOnAwake = false; Amb.spatialBlend = 0;
            Music = gameObject.AddComponent<AudioSource>(); Music.loop = true; Music.playOnAwake = false; Music.spatialBlend = 0;
            Sfx = gameObject.AddComponent<AudioSource>(); Sfx.playOnAwake = false; Sfx.spatialBlend = 0;
        }

        public void SetAmbience(string id)
        {
            if (id == _ambId) return;
            _ambId = id;
            StopAllCoroutines();
            StartCoroutine(CrossAmb(id));
        }

        IEnumerator CrossAmb(string id)
        {
            float v0 = Amb.volume;
            for (float t = 0; t < 0.8f; t += Time.unscaledDeltaTime)
            { Amb.volume = Mathf.Lerp(v0, 0, t / 0.8f); yield return null; }
            Amb.clip = Assets.Clip("Audio/Ambience/" + id);
            Amb.volume = SaveSystem.Load().sfxVol * 0.7f;
            Amb.Play();
        }

        public void PlaySfx(string path, float vol = 1f)
        {
            var c = Assets.Clip(path);
            if (c != null) Sfx.PlayOneShot(c, vol * SaveSystem.Load().sfxVol);
        }

        public void MusicPlay(string path, bool loop = true)
        {
            var c = Assets.Clip(path);
            if (c == null) return;
            if (Music.clip == c && Music.isPlaying) return;
            Music.clip = c; Music.loop = loop;
            Music.volume = SaveSystem.Load().musicVol;
            Music.Play();
        }

        public void MusicStop() => Music.Stop();

        public void RefreshVolumes()
        {
            var s = SaveSystem.Load();
            Music.volume = s.musicVol;
            if (Amb.isPlaying) Amb.volume = s.sfxVol * 0.7f;
        }
    }

    // -------------------------------------------------- tiny event bus
    public static class Bus
    {
        public delegate void Ev(string name, object arg);
        public static event Ev On;
        public static void Fire(string name, object arg = null) => On?.Invoke(name, arg);
    }
}
