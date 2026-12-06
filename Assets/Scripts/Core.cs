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
            // Resources.Load does not accept file extensions — strip ".wav"/".ogg"/".mp3"
            var loadPath = path;
            var dot = loadPath.LastIndexOf('.');
            if (dot > 0)
            {
                var ext = loadPath.Substring(dot);
                if (ext == ".wav" || ext == ".ogg" || ext == ".mp3")
                    loadPath = loadPath.Substring(0, dot);
            }
            c = Resources.Load<AudioClip>(loadPath);
            if (c == null) Debug.LogError("Missing audio: " + path);
            _clips[path] = c;
            return c;
        }

        public static Texture2D Tex(string path)
        {
            if (_tex.TryGetValue(path, out var t)) return t;
            // Resources.Load does not accept file extensions — strip image extensions
            var loadPath = path;
            var dot = loadPath.LastIndexOf('.');
            var slash = loadPath.LastIndexOf('/');
            if (dot > slash)
            {
                var ext = loadPath.Substring(dot).ToLowerInvariant();
                if (ext == ".png" || ext == ".jpg" || ext == ".jpeg" || ext == ".tga" || ext == ".psd")
                    loadPath = loadPath.Substring(0, dot);
            }
            t = Resources.Load<Texture2D>(loadPath);
            // legacy shorthand: many callers pass paths relative to Resources/Textures/
            if (t == null && !loadPath.StartsWith("Textures/"))
                t = Resources.Load<Texture2D>("Textures/" + loadPath);
            if (t == null) Debug.LogError("Missing texture: " + path);
            else if (t.anisoLevel < 4) t.anisoLevel = 4;   // crisp ground/road at grazing angles (AA pass)
            _tex[path] = t;
            return t;
        }

        // Load animation clips file-by-file (FBX sub-assets) and register them on the
        // Animation component under both their asset name and a short alias
        // ("hero_idle.fbx" -> "idle") so Play("idle") always resolves.
        public static void AddClipsTo(Animation anim, string dir, string prefix, string[] files)
        {
            if (anim == null) return;
            foreach (var f in files)
            {
                var shortName = f.StartsWith(prefix + "_") ? f.Substring(prefix.Length + 1) : f;
                AnimationClip[] arr;
                try { arr = Resources.LoadAll<AnimationClip>(dir + "/" + f); }
                catch { arr = null; }
                if (arr == null || arr.Length == 0)
                {
                    Debug.LogWarning("[Clips] no clips in " + dir + "/" + f);
                    continue;
                }
                foreach (var c in arr)
                {
                    if (c == null) continue;
                    try
                    {
                        if (anim[c.name] == null) anim.AddClip(c, c.name);
                        if (anim[shortName] == null) anim.AddClip(c, shortName);
                    }
                    catch (System.Exception e)
                    {
                        Debug.LogError("[Clips] AddClip failed for " + f + "/" + c.name + ": " + e.GetType().Name + ": " + e.Message);
                    }
                }
            }
        }

        public static AnimationClip[] Clips(string path)
        {
            var all = Resources.LoadAll<AnimationClip>(path);
            // prefix mode: "Models/Characters/hero" → clips of hero_*.fbx inside the parent folder
            if (all == null || all.Length == 0)
            {
                var i = path.LastIndexOf('/');
                if (i > 0)
                {
                    var folder = path.Substring(0, i);
                    var prefix = path.Substring(i + 1);
                    var inFolder = Resources.LoadAll<AnimationClip>(folder);
                    var list = new List<AnimationClip>();
                    foreach (var c in inFolder)
                        if (c != null && c.name.StartsWith(prefix)) list.Add(c);
                    all = list.ToArray();
                }
            }
            if (all == null || all.Length == 0)
            {
                Debug.LogError("No clips under: " + path);
                all = new AnimationClip[0];
            }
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
            // reference material in Resources guarantees the URP Lit shader ships
            // in player builds (always-included variant precompile is too slow on
            // CI); Shader.Find remains the in-editor fallback
            var template = UrpActive ? Resources.Load<Material>("Rendering/lit_template") : null;
            if (template != null && template.shader != null)
            {
                m = new Material(template) { name = ck };
            }
            else
            {
                var shader = UrpActive ? Lit() : Std();
                if (shader == null) shader = Std();
                if (shader == null) shader = Shader.Find("Sprites/Default");
                if (shader == null)
                {
                    Debug.LogError("[WANTED] no usable shader for " + ck);
                    return null;
                }
                m = new Material(shader) { name = ck };
            }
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
    // Validated against the arabic-reshaper reference: 0 mismatches on all 176 game strings.
    //  - correct Unicode tables for U+0621..U+064A (iso, initial, medial, final)
    //  - isolated forms emit the base glyph (Cairo/Almarai/Tajawal ship no iso presentation forms)
    //  - tashkeel stripped (legacy Text cannot position combining marks)
    //  - lam-alef ligatures (Cairo covers FEF5..FEFC)
    //  - RTL reversal keeps latin/digit runs in logical order
    public static class ArabicShaper
    {
        // [c - 0x0621] -> { iso, ini, med, fin }; 0 = unsupported form
        static readonly int[,] T = new int[42, 4]
        {
            {0xFE80,0x0,0x0,0x0},       // 0621 hamza
            {0xFE81,0x0,0x0,0xFE82},    // 0622 alef madda
            {0xFE83,0x0,0x0,0xFE84},    // 0623 alef hamza above
            {0xFE85,0x0,0x0,0xFE86},    // 0624 waw hamza
            {0xFE87,0x0,0x0,0xFE88},    // 0625 alef hamza below
            {0xFE89,0xFE8B,0xFE8C,0xFE8A}, // 0626 yeh hamza
            {0xFE8D,0x0,0x0,0xFE8E},    // 0627 alef
            {0xFE8F,0xFE91,0xFE92,0xFE90}, // 0628 beh
            {0xFE93,0x0,0x0,0xFE94},    // 0629 teh marbuta
            {0xFE95,0xFE97,0xFE98,0xFE96}, // 062A teh
            {0xFE99,0xFE9B,0xFE9C,0xFE9A}, // 062B theh
            {0xFE9D,0xFE9F,0xFEA0,0xFE9E}, // 062C jeem
            {0xFEA1,0xFEA3,0xFEA4,0xFEA2}, // 062D hah
            {0xFEA5,0xFEA7,0xFEA8,0xFEA6}, // 062E khah
            {0xFEA9,0x0,0x0,0xFEAA},    // 062F dal
            {0xFEAB,0x0,0x0,0xFEAC},    // 0630 thal
            {0xFEAD,0x0,0x0,0xFEAE},    // 0631 reh
            {0xFEAF,0x0,0x0,0xFEB0},    // 0632 zain
            {0xFEB1,0xFEB3,0xFEB4,0xFEB2}, // 0633 seen
            {0xFEB5,0xFEB7,0xFEB8,0xFEB6}, // 0634 sheen
            {0xFEB9,0xFEBB,0xFEBC,0xFEBA}, // 0635 sad
            {0xFEBD,0xFEBF,0xFEC0,0xFEBE}, // 0636 dad
            {0xFEC1,0xFEC3,0xFEC4,0xFEC2}, // 0637 tah
            {0xFEC5,0xFEC7,0xFEC8,0xFEC6}, // 0638 zah
            {0xFEC9,0xFECB,0xFECC,0xFECA}, // 0639 ain
            {0xFECD,0xFECF,0xFED0,0xFECE}, // 063A ghain
            {0x0,0x0,0x0,0x0},          // 063B
            {0x0,0x0,0x0,0x0},          // 063C
            {0x0,0x0,0x0,0x0},          // 063D
            {0x0,0x0,0x0,0x0},          // 063E
            {0x0,0x0,0x0,0x0},          // 063F
            {0x640,0x640,0x640,0x640},  // 0640 tatweel
            {0xFED1,0xFED3,0xFED4,0xFED2}, // 0641 feh
            {0xFED5,0xFED7,0xFED8,0xFED6}, // 0642 qaf
            {0xFED9,0xFEDB,0xFEDC,0xFEDA}, // 0643 kaf
            {0xFEDD,0xFEDF,0xFEE0,0xFEDE}, // 0644 lam
            {0xFEE1,0xFEE3,0xFEE4,0xFEE2}, // 0645 meem
            {0xFEE5,0xFEE7,0xFEE8,0xFEE6}, // 0646 noon
            {0xFEE9,0xFEEB,0xFEEC,0xFEEA}, // 0647 heh
            {0xFEED,0x0,0x0,0xFEEE},    // 0648 waw
            {0xFEEF,0xFBE8,0xFBE9,0xFEF0}, // 0649 maksura
            {0xFEF1,0xFEF3,0xFEF4,0xFEF2}, // 064A yeh
        };

        public static bool NeedsShaping(string s)
        {
            foreach (char c in s)
                if (c >= 'ء' && c <= 'ي') return true;
            return false;
        }

        // can the letter connect toward the previous logical letter (accepts from its right)
        static bool CB(int[] v) => v[3] != 0 || v[2] != 0;
        // can the letter connect toward the next logical letter (draws to its left)
        static bool CA(int[] v) => v[1] != 0 || v[2] != 0;

        static int[] Lookup(char c)
        {
            int row = c - 'ء';
            if (row < 0 || row >= 42) return null;
            return new[] { T[row, 0], T[row, 1], T[row, 2], T[row, 3] };
        }

        public static string Shape(string s)
        {
            if (string.IsNullOrEmpty(s) || !NeedsShaping(s)) return s;

            // 1) strip tashkeel — legacy Text renders marks as stray glyphs
            var sb = new System.Text.StringBuilder(s.Length);
            foreach (char c in s)
                if (!(c >= 'ً' && c <= 'ٟ') && c != 'ٰ') sb.Append(c);
            string src = sb.ToString();

            // 2) items: lam-alef ligature or single base char (logical order, unmodified)
            int n = src.Length;
            var lig = new bool[n];
            var ligCode = new int[n];
            var chars = new char[n];
            int m = 0;
            for (int i = 0; i < n; i++)
            {
                char c = src[i];
                if (c == 'ل' && i + 1 < n)
                {
                    char a = src[i + 1];
                    int code = a == 'ا' ? 0xFEFB : a == 'آ' ? 0xFEF5 : a == 'أ' ? 0xFEF7 : a == 'إ' ? 0xFEF9 : 0;
                    if (code != 0)
                    {
                        chars[m] = 'ل'; lig[m] = true; ligCode[m] = code; m++;
                        i++;
                        continue;
                    }
                }
                chars[m] = c; lig[m] = false; ligCode[m] = 0; m++;
            }

            // 3) contextual forms — neighbours are read from the ORIGINAL items only
            var outCh = new char[m];
            for (int i = 0; i < m; i++)
            {
                if (lig[i])
                {
                    bool jp = false;
                    if (i > 0 && !lig[i - 1])
                    {
                        var pv = Lookup(chars[i - 1]);
                        jp = pv != null && CA(pv);
                    }
                    outCh[i] = (char)(ligCode[i] + (jp ? 1 : 0)); // fin = iso + 1
                    continue;
                }
                char b = chars[i];
                var v = Lookup(b);
                if (v == null || (v[0] == 0 && v[1] == 0 && v[2] == 0 && v[3] == 0))
                {
                    outCh[i] = b;
                    continue;
                }
                bool joinPrev = false;
                if (i > 0 && !lig[i - 1])
                {
                    var pv = Lookup(chars[i - 1]);
                    joinPrev = pv != null && CA(pv) && CB(v);
                }
                bool joinNext = false;
                if (i < m - 1)
                {
                    if (lig[i + 1]) joinNext = CA(v); // ligature lam-side accepts connection
                    else
                    {
                        var nv = Lookup(chars[i + 1]);
                        joinNext = nv != null && CA(v) && CB(nv);
                    }
                }
                char f;
                if (joinPrev && joinNext) f = (char)v[2];
                else if (joinPrev) f = (char)v[3];
                else if (joinNext) f = (char)v[1];
                else f = (char)v[0];
                // isolated form -> base glyph (our fonts have no isolated presentation forms)
                if (f == 0 || f == (char)v[0]) f = b;
                outCh[i] = f;
            }

            // 4) reverse for RTL display, keeping latin/digit runs in logical order
            var res = new System.Text.StringBuilder(outCh.Length);
            int j = m - 1;
            while (j >= 0)
            {
                if (IsLatinish(outCh[j]))
                {
                    int st = j;
                    while (st >= 0 && IsLatinish(outCh[st])) st--;
                    for (int k = st + 1; k <= j; k++) res.Append(outCh[k]);
                    j = st;
                }
                else
                {
                    res.Append(Mirror(outCh[j]));
                    j--;
                }
            }
            return res.ToString();
        }

        // bidi mirroring for pairs that swap sides when the run is reversed
        static char Mirror(char c)
        {
            if (c == '(') return ')';
            if (c == ')') return '(';
            if (c == '«') return '»';
            if (c == '»') return '«';
            if (c == '[') return ']';
            if (c == ']') return '[';
            return c;
        }

        static bool IsLatinish(char c) =>
            (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
            (c >= '0' && c <= '9') || (c >= '٠' && c <= '٩') ||
            c == '.' || c == ',' || c == '%' || c == ':' || c == '-' || c == '/';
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
            Amb.volume = SaveSystem.Load().sfxVol * 0.45f;
            Amb.Play();
        }

        // global output trims — the raw mixes are far too loud side by side
        // (music + district ambience + engines + sfx stacked = unplayable noise)
        const float MusicTrim = 0.45f;
        const float AmbTrim = 0.45f;
        const float SfxTrim = 0.8f;

        public void PlaySfx(string path, float vol = 1f)
        {
            var c = Assets.Clip(path);
            if (c != null) Sfx.PlayOneShot(c, vol * SaveSystem.Load().sfxVol * SfxTrim);
        }

        public void MusicPlay(string path, bool loop = true)
        {
            var c = Assets.Clip(path);
            if (c == null) return;
            if (Music.clip == c && Music.isPlaying) return;
            Music.clip = c; Music.loop = loop;
            Music.volume = SaveSystem.Load().musicVol * MusicTrim;
            Music.Play();
        }

        public void MusicStop() => Music.Stop();

        public void RefreshVolumes()
        {
            var s = SaveSystem.Load();
            Music.volume = s.musicVol * MusicTrim;
            if (Amb.isPlaying) Amb.volume = s.sfxVol * AmbTrim;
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
