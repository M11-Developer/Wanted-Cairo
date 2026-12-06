// WANTED: CAIRO — UI: HUD, menus (14 screens), joystick, dialogue, map, endings
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;

namespace Wesh
{
    // builds uGUI entirely from code (no prefabs, no scene refs)
    public static class B
    {
        public static Font Font, FontBlack;

        public static Font F()
        {
            if (Font == null) Font = Resources.Load<Font>("Fonts/Cairo-Bold");
            if (Font == null) Font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            return Font;
        }

        public static string S(string t) => ArabicShaper.NeedsShaping(t) ? ArabicShaper.Shape(t) : t;

        public static string[] SA(string[] a)
        {
            var r = new string[a.Length];
            for (int i = 0; i < a.Length; i++) r[i] = S(a[i]);
            return r;
        }

        public static RectTransform Panel(Transform parent, string name, Color c, Vector2 anchorMin, Vector2 anchorMax, Vector2 offsetMin, Vector2 offsetMax)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Image));
            var rt = (RectTransform)go.transform;
            rt.SetParent(parent, false);
            rt.anchorMin = anchorMin; rt.anchorMax = anchorMax;
            rt.offsetMin = offsetMin; rt.offsetMax = offsetMax;
            rt.GetComponent<Image>().color = c;
            return rt;
        }

        public static Text Label(Transform parent, string text, int size, TextAnchor anchor, Color color,
            Vector2 anchorMin, Vector2 anchorMax, Vector2 offsetMin, Vector2 offsetMax, bool bold = true)
        {
            var go = new GameObject("L", typeof(RectTransform), typeof(Text));
            var rt = (RectTransform)go.transform;
            rt.SetParent(parent, false);
            rt.anchorMin = anchorMin; rt.anchorMax = anchorMax;
            rt.offsetMin = offsetMin; rt.offsetMax = offsetMax;
            var t = go.GetComponent<Text>();
            t.font = F();
            t.text = S(text);
            t.fontSize = size;
            t.alignment = anchor;
            t.color = color;
            t.fontStyle = bold ? FontStyle.Bold : FontStyle.Normal;
            t.horizontalOverflow = HorizontalWrapMode.Wrap;
            t.verticalOverflow = VerticalWrapMode.Overflow;
            t.raycastTarget = false;
            return t;
        }

        public static Button Btn(Transform parent, string text, Vector2 anchorMin, Vector2 anchorMax,
            Vector2 offsetMin, Vector2 offsetMax, UnityEngine.Events.UnityAction onClick,
            Color? bg = null, int size = 30)
        {
            var rt = Panel(parent, "Btn_" + text, bg ?? new Color(0.13f, 0.15f, 0.19f, 0.96f),
                anchorMin, anchorMax, offsetMin, offsetMax);
            var img = rt.GetComponent<Image>();
            var b = rt.gameObject.AddComponent<Button>();
            b.targetGraphic = img;
            var colors = b.colors;
            colors.highlightedColor = new Color(1.2f, 1.15f, 0.9f, 1f);
            colors.pressedColor = new Color(0.7f, 0.65f, 0.5f, 1f);
            b.colors = colors;
            Label(rt, text, size, TextAnchor.MiddleCenter, Color.white,
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            if (onClick != null) b.onClick.AddListener(onClick);
            return b;
        }

        public static RawImage Tex(Transform parent, Texture tex, Vector2 aMin, Vector2 aMax, Vector2 oMin, Vector2 oMax)
        {
            var go = new GameObject("Tex", typeof(RectTransform), typeof(RawImage));
            var rt = (RectTransform)go.transform;
            rt.SetParent(parent, false);
            rt.anchorMin = aMin; rt.anchorMax = aMax; rt.offsetMin = oMin; rt.offsetMax = oMax;
            var ri = go.GetComponent<RawImage>();
            ri.texture = tex;
            ri.raycastTarget = false;
            return ri;
        }
    }

    // on-screen joystick -> InputHub.Move
    public class Joystick : MonoBehaviour, IPointerDownHandler, IDragHandler, IPointerUpHandler
    {
        RectTransform _base, _knob;
        Vector2 _origin;
        public void Init(RectTransform b, RectTransform k) { _base = b; _knob = k; _origin = b.position; }

        public void OnPointerDown(PointerEventData e) { _origin = e.position; }
        public void OnDrag(PointerEventData e)
        {
            var d = (e.position - _origin) / 90f;
            d = Vector2.ClampMagnitude(d, 1f);
            _knob.anchoredPosition = d * 60f;
            InputHub.I.Move = d;
            InputHub.I.UsingStick = true;
        }
        public void OnPointerUp(PointerEventData e)
        {
            _knob.anchoredPosition = Vector2.zero;
            InputHub.I.Move = Vector2.zero;
            InputHub.I.UsingStick = false;
        }
    }

    public class UIManager : MonoBehaviour
    {
        public static UIManager I;
        public string ScreenOpen = "none";   // none|hud|<screen>
        public Canvas Canvas;
        RectTransform _hud, _screens, _overlays;
        Text _money, _healthTxt, _district, _clock, _prompt, _briefTxt, _dlgTxt, _toast;
        Image _healthBar, _toastBg;
        RawImage _mini, _mapImg;
        RectTransform _mapMarker, _missionMarker;
        Texture2D _mapTex;
        Camera _miniCam;
        RenderTexture _miniRT;
        float _toastT, _briefT, _dlgT;
        RectTransform _loadFill;
        GameObject _choicePanel;
        Text _dlgVoicePending; // unused holder

        readonly Dictionary<string, RectTransform> _panels = new Dictionary<string, RectTransform>();

        void Awake()
        {
            I = this;
            Debug.Log("[BOOT] UI.Awake enter");
            BuildCanvas();
            BuildHud();
            BuildScreens();
            AudioDirector.I.MusicPlay("Audio/Radio/menu_theme.wav");
            Debug.Log("[BOOT] UI.Awake done");
        }

        void Start()
        {
            // first screen the player sees
            ShowScreen("title");
        }

        public bool Started => _started;

        // ------------------------------------------------------------ skeleton
        void BuildCanvas()
        {
            var cgo = new GameObject("UICanvas", typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            Canvas = cgo.GetComponent<Canvas>();
            Canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            Canvas.sortingOrder = 10;
            var sc = cgo.GetComponent<CanvasScaler>();
            sc.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            sc.referenceResolution = new Vector2(1600, 900);
            sc.matchWidthOrHeight = 0.5f;
            // EventSystem: guarantee exactly one ENABLED input module on device.
            // InputSystemUIInputModule lives in Unity.InputSystem.ForUI since 1.11
            // (older builds looked it up in Unity.InputSystem and silently kept a
            // module that never received default actions -> dead touch input).
            var es = FindObjectOfType<EventSystem>();
            if (es == null) es = new GameObject("EventSystem", typeof(EventSystem)).GetComponent<EventSystem>();
            foreach (var m in es.GetComponents<BaseInputModule>()) m.enabled = false;
            var t = System.Type.GetType("UnityEngine.InputSystem.UI.InputSystemUIInputModule, Unity.InputSystem.ForUI")
                 ?? System.Type.GetType("UnityEngine.InputSystem.UI.InputSystemUIInputModule, Unity.InputSystem");
            BaseInputModule inputModule = null;
            if (t != null)
            {
                inputModule = es.GetComponent(t) as BaseInputModule ?? es.gameObject.AddComponent(t) as BaseInputModule;
                // older module versions need an explicit default-actions hookup
                var assign = t.GetMethod("AssignDefaultActions", System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance);
                if (assign != null)
                {
                    var assetProp = t.GetProperty("actionsAsset");
                    if (assetProp != null && assetProp.GetValue(inputModule) == null)
                        assign.Invoke(inputModule, null);
                }
            }
            if (inputModule == null || !inputModule.enabled)
                inputModule = es.GetComponent<StandaloneInputModule>() ?? es.gameObject.AddComponent<StandaloneInputModule>();
            inputModule.enabled = true;
            _inputModuleName = inputModule.GetType().Name;
            // NB: these full-screen base panels must NEVER raycast — a clear Image on
            // top of the hierarchy swallows every click/tap (dead menu buttons bug).
            _screens = B.Panel(cgo.transform, "Screens", Color.clear, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            _hud = B.Panel(cgo.transform, "Hud", Color.clear, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            _overlays = B.Panel(cgo.transform, "Overlays", Color.clear, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            _screens.GetComponent<Image>().raycastTarget = false;
            _hud.GetComponent<Image>().raycastTarget = false;
            _overlays.GetComponent<Image>().raycastTarget = false;
            _hud.gameObject.SetActive(false);
        }

        public void ShowScreen(string name)
        {
            if (InputHub.I != null) InputHub.I.SprintToggled = false;
            if (name == "title" || name == "loading")
            {
                if (_briefTxt != null) _briefTxt.transform.parent.gameObject.SetActive(false);
                if (_dlgTxt != null) _dlgTxt.transform.parent.gameObject.SetActive(false);
                if (_choicePanel != null) _choicePanel.SetActive(false);
            }
            foreach (var kv in _panels) kv.Value.gameObject.SetActive(kv.Key == name);
            ScreenOpen = name;
            if (name == "hud")
            {
                foreach (var kv in _panels) kv.Value.gameObject.SetActive(false);
                _hud.gameObject.SetActive(true);
                ScreenOpen = "hud";
            }
            else if (name == "none")
            {
                foreach (var kv in _panels) kv.Value.gameObject.SetActive(false);
                _hud.gameObject.SetActive(true);
                ScreenOpen = "hud";
            }
            else
            {
                _hud.gameObject.SetActive(false);
                AudioDirector.I.PlaySfx("Audio/UI/click.wav", 0.8f);
            }
        }

        public void ShowHud()
        {
            foreach (var kv in _panels) kv.Value.gameObject.SetActive(false);
            _hud.gameObject.SetActive(true);
            ScreenOpen = "hud";
            Debug.Log("[BOOT] hud");
        }

        // ------------------------------------------------------------ HUD
        void BuildHud()
        {
            // top-left: money + district + clock
            var tl = B.Panel(_hud, "TL", new Color(0, 0, 0, 0.35f),
                new Vector2(0, 1), new Vector2(0, 1), new Vector2(16, -96), new Vector2(330, -16));
            _money = B.Label(tl, "0 EGP", 30, TextAnchor.MiddleLeft, new Color(1f, 0.85f, 0.35f),
                Vector2.zero, Vector2.one, new Vector2(14, 0), new Vector2(-10, 0));
            _district = B.Label(tl, "", 20, TextAnchor.MiddleLeft, Color.white,
                Vector2.zero, Vector2.one, new Vector2(14, -34), new Vector2(-10, -6));
            // health bar
            var hb = B.Panel(_hud, "HB", new Color(0, 0, 0, 0.45f),
                new Vector2(0, 1), new Vector2(0, 1), new Vector2(16, -134), new Vector2(330, -104));
            _healthBar = B.Panel(hb, "Fill", new Color(0.35f, 0.85f, 0.4f),
                Vector2.zero, new Vector2(1, 1), new Vector2(4, 4), new Vector2(-4, -4)).GetComponent<Image>();
            _healthTxt = B.Label(hb, "100", 18, TextAnchor.MiddleCenter, Color.white,
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            // top-right clock + minimap
            _clock = B.Label(_hud, "08:00", 26, TextAnchor.UpperRight, Color.white,
                new Vector2(1, 1), new Vector2(1, 1), new Vector2(-220, -60), new Vector2(-16, -16));

            // minimap (camera -> RT)
            var mm = B.Panel(_hud, "Minimap", new Color(0, 0, 0, 0.6f),
                new Vector2(1, 1), new Vector2(1, 1), new Vector2(-216, -216), new Vector2(-16, -16));
            _mapTex = BuildMapTexture();
            _miniRT = new RenderTexture(256, 256, 16);
            _mini = B.Tex(mm, _miniRT, Vector2.zero, Vector2.one, new Vector2(6, 6), new Vector2(-6, -6));
            var mgo = new GameObject("MiniCam", typeof(Camera));
            mgo.transform.SetParent(transform);
            _miniCam = mgo.GetComponent<Camera>();
            _miniCam.orthographic = true;
            _miniCam.orthographicSize = 90;
            _miniCam.targetTexture = _miniRT;
            _miniCam.clearFlags = CameraClearFlags.SolidColor;
            _miniCam.backgroundColor = new Color(0.07f, 0.09f, 0.12f);
            _miniCam.cullingMask = 1 << 0; // default layer only (city)
            _miniCam.transform.rotation = Quaternion.Euler(90, 0, 0);
            // player dot on minimap
            _mapMarker = B.Panel(mm, "PDot", new Color(1f, 0.85f, 0.2f, 0.95f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-5, -5), new Vector2(5, 5));
            _missionMarker = B.Panel(mm, "MDot", new Color(0.3f, 1f, 0.5f, 0.95f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-4, -4), new Vector2(4, 4));
            _missionMarker.gameObject.SetActive(false);

            // bottom-left joystick
            var stick = B.Panel(_hud, "Stick", new Color(1, 1, 1, 0.10f),
                new Vector2(0, 0), new Vector2(0, 0), new Vector2(40, 40), new Vector2(260, 260));
            var knob = B.Panel(stick, "Knob", new Color(1, 1, 1, 0.35f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-34, -34), new Vector2(34, 34));
            var js = stick.gameObject.AddComponent<Joystick>();
            js.Init((RectTransform)stick, knob);
            stick.GetComponent<Image>().raycastTarget = true;

            // bottom-right action buttons
            ActionBtn("لكم", new Vector2(1, 0), new Vector2(1, 0), new Vector2(-250, 40), new Vector2(-150, 140),
                () => { if (Player.I != null) Player.I.PunchNow(); }, 24);
            ActionBtn("تفاعل", new Vector2(1, 0), new Vector2(1, 0), new Vector2(-140, 130), new Vector2(-40, 230),
                () => { if (Player.I != null) Player.I.InteractNow(); }, 24);
            ActionBtn("اقفز", new Vector2(1, 0), new Vector2(1, 0), new Vector2(-370, 40), new Vector2(-260, 150),
                () => { if (Player.I != null) Player.I.JumpNow(); }, 22);
            ActionBtn("هاتف", new Vector2(1, 0), new Vector2(1, 0), new Vector2(-370, 160), new Vector2(-270, 260),
                () => ShowScreen("phone"), 22);
            // sprint toggle (touch players have no Shift key)
            Image sprImg = null;
            var sprBtn = B.Btn(_hud, "جري", new Vector2(1, 0), new Vector2(1, 0),
                new Vector2(-370, 270), new Vector2(-270, 360), () =>
                {
                    InputHub.I.SprintToggled = !InputHub.I.SprintToggled;
                    if (sprImg != null)
                        sprImg.color = InputHub.I.SprintToggled
                            ? new Color(0.45f, 0.38f, 0.12f, 0.92f)
                            : new Color(0.12f, 0.14f, 0.18f, 0.75f);
                }, new Color(0.12f, 0.14f, 0.18f, 0.75f), 22);
            sprImg = sprBtn.GetComponent<Image>();
            ActionBtn("خريطة", new Vector2(1, 0), new Vector2(1, 0), new Vector2(-140, 240), new Vector2(-40, 330),
                () => ShowScreen("map"), 20);
            ActionBtn("||", new Vector2(1, 0), new Vector2(1, 0), new Vector2(-60, 340), new Vector2(0, 400),
                () => ShowScreen("pause"), 24);

            _prompt = B.Label(_hud, "", 26, TextAnchor.MiddleCenter, Color.white,
                new Vector2(0.5f, 0), new Vector2(0.5f, 0), new Vector2(-300, 300), new Vector2(300, 350));
            _prompt.gameObject.AddComponent<Shadow>();

            // toast (top-center)
            var tp = B.Panel(_overlays, "Toast", new Color(0, 0, 0, 0.7f),
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-330, -110), new Vector2(330, -56));
            _toastBg = tp.GetComponent<Image>();
            _toastBg.raycastTarget = false;   // never swallow taps under the toast
            _toast = B.Label(tp, "", 26, TextAnchor.MiddleCenter, Color.white,
                Vector2.zero, Vector2.one, new Vector2(10, 0), new Vector2(-10, 0));
            tp.gameObject.SetActive(false);

            // dialogue box (bottom-center) — sized to clear the action buttons
            var dp = B.Panel(_overlays, "Dlg", new Color(0.05f, 0.06f, 0.08f, 0.92f),
                new Vector2(0.5f, 0), new Vector2(0.5f, 0), new Vector2(-420, 40), new Vector2(420, 170));
            dp.GetComponent<Image>().raycastTarget = false;
            B.Panel(dp, "Bar", new Color(1f, 0.75f, 0.2f),
                Vector2.zero, new Vector2(0, 1), new Vector2(0, 0), new Vector2(8, 0));
            _dlgTxt = B.Label(dp, "", 27, TextAnchor.MiddleLeft, Color.white,
                Vector2.zero, Vector2.one, new Vector2(24, 8), new Vector2(-20, -8));
            dp.gameObject.SetActive(false);

            // brief panel (mission objectives, top-center)
            var bp = B.Panel(_overlays, "Brief", new Color(0.05f, 0.06f, 0.08f, 0.9f),
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-360, -230), new Vector2(360, -70));
            bp.GetComponent<Image>().raycastTarget = false;
            _briefTxt = B.Label(bp, "", 25, TextAnchor.UpperLeft, Color.white,
                Vector2.zero, Vector2.one, new Vector2(20, -14), new Vector2(-20, -14));
            bp.gameObject.SetActive(false);
        }

        void ActionBtn(string label, Vector2 aMin, Vector2 aMax, Vector2 oMin, Vector2 oMax,
            UnityEngine.Events.UnityAction fn, int size = 34)
        {
            B.Btn(_hud, label, aMin, aMax, oMin, oMax, fn, new Color(0.12f, 0.14f, 0.18f, 0.75f), size);
        }

        // ------------------------------------------------------------ screens
        void BuildScreens()
        {
            ScreenTitle();
            ScreenLoading();
            ScreenPause();
            ScreenSettings();
            ScreenCredits();
            ScreenSaves();
            ScreenControls();
            ScreenMap();
            PhoneUI.Build(this, _screens, Register);
            ScreenBriefChoiceEnding();
            ScreenDeath();
            ScreenActivities();
        }

        void Register(string name, RectTransform rt) => _panels[name] = rt;

        RectTransform Full(string name, Color bg)
        {
            var rt = B.Panel(_screens, name, bg, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            rt.gameObject.SetActive(false);
            Register(name, rt);
            return rt;
        }

        void Logo(Transform p, float yFromTop)
        {
            B.Label(p, Config.GameNameAr, 96, TextAnchor.MiddleCenter, new Color(1f, 0.83f, 0.32f),
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-500, yFromTop - 40), new Vector2(500, yFromTop + 90));
            B.Label(p, Config.GameNameEn + " — OPEN WORLD CAIRO", 34, TextAnchor.MiddleCenter, Color.white,
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-500, yFromTop - 95), new Vector2(500, yFromTop - 45));
        }

        void ScreenTitle()
        {
            var p = Full("title", new Color(0.05f, 0.07f, 0.1f));
            // keyart backdrop (fallback: solid color if texture missing)
            var art = Resources.Load<Texture2D>("Textures/Title/keyart");
            if (art != null)
            {
                var img = B.Tex(p, art, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
                img.gameObject.transform.SetAsFirstSibling();
                // dark scrim for readability
                var scrim = B.Panel(p, "Scrim", new Color(0.02f, 0.03f, 0.05f, 0.55f),
                    Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
                scrim.GetComponent<Image>().raycastTarget = false;
                scrim.SetAsFirstSibling();
                scrim.gameObject.transform.SetSiblingIndex(1);
            }
            Logo(p, -60);
            float x = -190;
            B.Btn(p, Config.L("new_game", Lang()), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(x - 200, -20), new Vector2(x + 200, 50), NewGame);
            B.Btn(p, Config.L("continue", Lang()), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(x - 200, -100), new Vector2(x + 200, -30), () =>
                {
                    if (SaveSystem.Load().hasData) BeginGame(true);
                    else Toast("مفيش لعبة محفوظة");
                });
            x = 190;
            B.Btn(p, Config.L("settings", Lang()), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(x - 200, -20), new Vector2(x + 200, 50), () => ShowScreen("settings"));
            B.Btn(p, Config.L("credits", Lang()), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(x - 200, -100), new Vector2(x + 200, -30), () => ShowScreen("credits"));
            B.Btn(p, Config.L("controls", Lang()), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-200, -180), new Vector2(200, -110), () => ShowScreen("controls"));
            B.Btn(p, Config.L("quit", Lang()), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-200, -260), new Vector2(200, -190), () =>
                {
#if UNITY_EDITOR
                    UnityEditor.EditorApplication.isPlaying = false;
#else
                    Application.Quit();
#endif
                });
            B.Label(p, "M-Eleven © 2026  ·  v1.1.0", 20, TextAnchor.LowerCenter, new Color(1, 1, 1, 0.6f),
                Vector2.zero, Vector2.one, new Vector2(0, 40), new Vector2(0, 10));
        }
        string _inputModuleName;

        void NewGame()
        {
            Toast("جاري التحميل…");
            SaveSystem.ResetCache();
            var d = new SaveData { qualityTier = SaveSystem.Load().qualityTier, lang = SaveSystem.Load().lang };
            SaveSystem.Save(d);
            BeginGame(false);
        }

        void BeginGame(bool cont)
        {
            Debug.Log("[BOOT] loading");
            ShowScreen("loading");
            StartCoroutine(LoadRoutine(cont));
        }

        IEnumerator LoadRoutine(bool cont)
        {
            SetLoad(0.15f);
            yield return new WaitForSeconds(0.4f);
            SetLoad(0.35f);
            var s = SaveSystem.Load();
            if (!cont)
            {
                Game.I.District = "shubra";
                World.I.OnTravel("shubra");
            }
            else
            {
                Game.I.District = s.district;
                World.I.OnTravel(s.district);
                Player.I.transform.position = new Vector3(s.px, s.py + 1f, s.pz);
                Player.I.Health = s.health;
                Player.I.Money = s.money;
            }
            SetLoad(0.65f);
            AudioDirector.I.MusicStop();
            AudioDirector.I.MusicPlay("Audio/Radio/radio_shaabi.wav");
            yield return new WaitForSeconds(1.6f);
            SetLoad(1f);
            MarkStarted();
            ShowHud();
        }

        void SetLoad(float t)
        {
            if (_loadFill == null) return;
            _loadFill.anchorMax = new Vector2(Mathf.Clamp01(t), 1f);
            _loadFill.offsetMax = Vector2.zero;
        }

        void ScreenLoading()
        {
            var p = Full("loading", new Color(0.04f, 0.05f, 0.08f));
            var artL = Resources.Load<Texture2D>("Textures/Title/loading");
            if (artL != null)
            {
                var img = B.Tex(p, artL, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
                img.raycastTarget = false;
                var sc = B.Panel(p, "Scrim", new Color(0.02f, 0.03f, 0.05f, 0.5f),
                    Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
                sc.GetComponent<Image>().raycastTarget = false;
            }
            Logo(p, -80);
            B.Label(p, Lang() == Config.Lang.AR ? "جاري التحميل…" : "Loading…", 30, TextAnchor.MiddleCenter,
                Color.white, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-300, -190), new Vector2(300, -130));
            var bar = B.Panel(p, "Bar", new Color(1, 1, 1, 0.15f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-300, -240), new Vector2(300, -210));
            var fill = B.Panel(bar, "Fill", new Color(1f, 0.8f, 0.3f),
                Vector2.zero, new Vector2(1, 1), Vector2.zero, Vector2.zero);
            _loadFill = fill;
        }

        void ScreenPause()
        {
            var p = Full("pause", new Color(0.03f, 0.04f, 0.06f, 0.88f));
            B.Label(p, Config.L("paused", Lang()), 64, TextAnchor.MiddleCenter, Color.white,
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-400, -190), new Vector2(400, -90));
            float y = -60;
            void Row(string key, System.Action fn)
            {
                B.Btn(p, Config.L(key, Lang()), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                    new Vector2(-210, y - 70), new Vector2(210, y), () => fn());
                y -= 86;
            }
            Row("resume", () => ShowHud());
            Row("map", () => ShowScreen("map"));
            Row("phone", () => ShowScreen("phone"));
            Row("settings", () => ShowScreen("settings"));
            Row("save", () => { SaveSystem.SavePlayerState(); Toast("اتحفظ!"); });
            Row("to_title", () =>
            {
                SaveSystem.SavePlayerState();
                AudioDirector.I.MusicPlay("Audio/Radio/menu_theme.wav");
                ShowScreen("title");
            });
        }

        public Config.Lang Lang() => (Config.Lang)SaveSystem.Load().lang;

        void ScreenSettings()
        {
            var p = Full("settings", new Color(0.05f, 0.06f, 0.09f, 0.97f));
            B.Label(p, Config.L("settings", Lang()), 54, TextAnchor.MiddleCenter, Color.white,
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-400, -170), new Vector2(400, -80));
            var s = SaveSystem.Load();

            B.Label(p, Config.L("quality", Lang()), 30, TextAnchor.MiddleLeft, Color.white,
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-460, -290), new Vector2(-140, -230));
            string[] qk = { "low", "medium", "high" };
            for (int i = 0; i < 3; i++)
            {
                int tier = i;
                float x0 = -130 + i * 160;
                var b = B.Btn(p, Config.L(qk[i], Lang()),
                    new Vector2(0.5f, 1), new Vector2(0.5f, 1),
                    new Vector2(x0, -290), new Vector2(x0 + 150, -230),
                    () =>
                    {
                        s.qualityTier = tier; SaveSystem.Save(s);
                        QualityController.Apply(tier);
                        RebuildSettings();
                        Toast(Config.L(qk[tier], Lang()));
                    },
                    tier == s.qualityTier ? new Color(0.35f, 0.3f, 0.1f) : (Color?)null, 24);
            }

            B.Label(p, Config.L("language", Lang()), 30, TextAnchor.MiddleLeft, Color.white,
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-460, -380), new Vector2(-140, -320));
            B.Btn(p, "عربي", new Vector2(0.5f, 1), new Vector2(0.5f, 1),
                new Vector2(-130, -380), new Vector2(10, -320), () => SetLang(Config.Lang.AR), size: 24);
            B.Btn(p, "English", new Vector2(0.5f, 1), new Vector2(0.5f, 1),
                new Vector2(30, -380), new Vector2(170, -320), () => SetLang(Config.Lang.EN), size: 24);

            // sliders (buttons stepping)
            SliderRow(p, Config.L("audio", Lang()), -470, s.musicVol, v =>
            { s.musicVol = v; SaveSystem.Save(s); AudioDirector.I.RefreshVolumes(); });
            SliderRow(p, Config.L("sensitivity", Lang()), -560, s.camSens, v =>
            { s.camSens = v; SaveSystem.Save(s); });

            B.Btn(p, Config.L("back", Lang()), new Vector2(0.5f, 0), new Vector2(0.5f, 0),
                new Vector2(-160, 40), new Vector2(160, 110),
                () => ShowScreen(Game.I.District != null && ScreenOpenAfterGame() ? "pause" : "title"));
        }

        bool ScreenOpenAfterGame() => _started;

        bool _started;
        public void MarkStarted() => _started = true;

        void SetLang(Config.Lang l)
        {
            var s = SaveSystem.Load();
            s.lang = (int)l;
            SaveSystem.Save(s);
            // full rebuild: screens, hud AND overlays (no duplicate toast/dialogue copies)
            foreach (var kv in _panels) if (kv.Value != null) Destroy(kv.Value.gameObject);
            _panels.Clear();
            Destroy(_hud.gameObject);
            for (int i = _overlays.childCount - 1; i >= 0; i--)
                Destroy(_overlays.GetChild(i).gameObject);
            BuildHud();
            BuildScreens();
            ShowScreen("settings");
            Toast(l == Config.Lang.AR ? "اللغة: عربي" : "Language: English");
        }

        void RebuildSettings()
        {
            if (_panels.TryGetValue("settings", out var rt) && rt != null)
            {
                Destroy(rt.gameObject);
                _panels.Remove("settings");
            }
            ScreenSettings();
            ShowScreen("settings");
        }

        void SliderRow(Transform p, string label, float y, float val, System.Action<float> set)
        {
            B.Label(p, label, 28, TextAnchor.MiddleLeft, Color.white,
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-460, y), new Vector2(-140, y + 55));
            int pct = Mathf.RoundToInt(val * 100);
            B.Btn(p, "−", new Vector2(0.5f, 1), new Vector2(0.5f, 1),
                new Vector2(-130, y), new Vector2(-70, y + 55),
                () => { set(Mathf.Clamp01(val - 0.1f)); RebuildSettings(); }, size: 30);
            B.Label(p, pct + "%", 28, TextAnchor.MiddleCenter, Color.white,
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-60, y), new Vector2(60, y + 55));
            B.Btn(p, "+", new Vector2(0.5f, 1), new Vector2(0.5f, 1),
                new Vector2(70, y), new Vector2(130, y + 55),
                () => { set(Mathf.Clamp01(val + 0.1f)); RebuildSettings(); }, size: 30);
        }

        void ScreenCredits()
        {
            var p = Full("credits", new Color(0.05f, 0.06f, 0.09f));
            B.Label(p, Config.L("credits", Lang()), 60, TextAnchor.MiddleCenter, new Color(1f, 0.83f, 0.32f),
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-400, -180), new Vector2(400, -90));
            string[] lines =
            {
                "M-Eleven",
                "Mohamed El-Sayed Abdelfatah",
                "YouTube: M11-Dev",
                "GitHub: M11-Developer",
                "",
                Lang() == Config.Lang.AR ? "تصميم وبرمجة وأصوات ومحتوى" : "Design, code, audio & content",
                "Unity 6 · C# · URP · Blender (procedural assets)",
                "Arabic voices: eSpeak-NG (GPL-3.0)",
                "",
                Lang() == Config.Lang.AR ? "كل الحقوق محفوظة © 2026" : "All rights reserved © 2026",
            };
            float y = -240;
            foreach (var ln in lines)
            {
                B.Label(p, ln, ln.StartsWith("M-") || ln.StartsWith("Mohamed") ? 42 : 30,
                    TextAnchor.MiddleCenter,
                    ln.StartsWith("M-") || ln.StartsWith("Mohamed") ? Color.white : new Color(1, 1, 1, 0.85f),
                    new Vector2(0.5f, 1), new Vector2(0.5f, 1),
                    new Vector2(-500, y - 46), new Vector2(500, y));
                y -= 58;
            }
            B.Btn(p, Config.L("back", Lang()), new Vector2(0.5f, 0), new Vector2(0.5f, 0),
                new Vector2(-150, 40), new Vector2(150, 110), () => ShowScreen("title"));
        }

        void ScreenSaves()
        {
            var p = Full("saves", new Color(0.05f, 0.06f, 0.09f, 0.97f));
            B.Label(p, Config.L("load", Lang()), 54, TextAnchor.MiddleCenter, Color.white,
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-400, -170), new Vector2(400, -80));
            var s = SaveSystem.Load();
            string info = s.hasData
                ? (Lang() == Config.Lang.AR
                    ? "متابعة اللعب — " + s.money + " EGP"
                    : "Continue — " + s.money + " EGP")
                : Config.L("empty", Lang());
            B.Btn(p, info, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-300, -40), new Vector2(300, 40), () => BeginGame(s.hasData), size: 26);
            B.Btn(p, Config.L("back", Lang()), new Vector2(0.5f, 0), new Vector2(0.5f, 0),
                new Vector2(-150, 40), new Vector2(150, 110), () => ShowScreen("title"));
        }

        void ScreenControls()
        {
            var p = Full("controls", new Color(0.05f, 0.06f, 0.09f, 0.97f));
            B.Label(p, Config.L("controls", Lang()), 54, TextAnchor.MiddleCenter, Color.white,
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-400, -170), new Vector2(400, -80));
            string[] ar =
            {
                "الحركة: WASD أو العصا",
                "الفأرة — الكاميرا",
                "قفز — Space   ·   جري — Shift",
                "لكم — F   ·   تفاعل/ركوب — E",
                "التليفون — Tab   ·   الخريطة — M",
                "إيقاف — Esc   ·   وضع التصوير — P",
                "على الموبايل: أزرار الشاشة",
            };
            string[] en =
            {
                "WASD / stick — move",
                "Mouse — camera",
                "Space — jump · Shift — sprint",
                "F — punch · E — interact / enter car",
                "Tab — phone · M — map",
                "Esc — pause · P — photo mode",
                "On mobile: use on-screen buttons",
            };
            var rows = Lang() == Config.Lang.AR ? ar : en;
            float y = -240;
            foreach (var r in rows)
            {
                B.Label(p, r, 30, TextAnchor.MiddleCenter, Color.white,
                    new Vector2(0.5f, 1), new Vector2(0.5f, 1),
                    new Vector2(-500, y - 44), new Vector2(500, y));
                y -= 56;
            }
            B.Btn(p, Config.L("back", Lang()), new Vector2(0.5f, 0), new Vector2(0.5f, 0),
                new Vector2(-150, 40), new Vector2(150, 110), () => ShowScreen("title"));
        }

        // ------------------------------------------------------------ map
        Texture2D BuildMapTexture()
        {
            var tex = new Texture2D(256, 256);
            var px = new Color[256 * 256];
            for (int i = 0; i < px.Length; i++) px[i] = new Color(0.10f, 0.12f, 0.14f);
            // water north band
            for (int x = 0; x < 256; x++)
                for (int y = 0; y < 256; y++)
                {
                    float wy = WorldToMap(new Vector3(0, 0, 225)).y;
                    if (y > wy * 256) px[y * 256 + x] = new Color(0.13f, 0.28f, 0.36f);
                }
            // roads (cross)
            for (int i = 0; i < 256; i++)
            {
                int c = Mathf.RoundToInt(WorldToMap(Vector3.zero).x * 256);
                for (int w = -4; w <= 4; w++)
                {
                    int xx = Mathf.Clamp(c + w, 0, 255);
                    px[128 * 256 + xx] = new Color(0.32f, 0.33f, 0.35f);
                    px[xx * 256 + 128] = new Color(0.32f, 0.33f, 0.35f);
                }
            }
            // district blocks
            var cols = new[]
            {
                new Color(0.55f, 0.45f, 0.35f), new Color(0.45f, 0.5f, 0.55f),
                new Color(0.6f, 0.5f, 0.4f), new Color(0.35f, 0.5f, 0.45f), new Color(0.5f, 0.45f, 0.6f)
            };
            for (int di = 0; di < Config.Districts.Length; di++)
            {
                var d = Config.Districts[di];
                var c = WorldToMap(new Vector3(d.center.x, 0, d.center.y));
                int cx = Mathf.RoundToInt(c.x * 256), cy = Mathf.RoundToInt(c.y * 256);
                int r = Mathf.RoundToInt(d.half / 440f * 256 * 0.55f);
                for (int x = -r; x <= r; x++)
                    for (int y = -r; y <= r; y++)
                    {
                        int xx = cx + x, yy = cy + y;
                        if (xx >= 0 && xx < 256 && yy >= 0 && yy < 256)
                            px[yy * 256 + xx] = cols[di];
                    }
            }
            tex.SetPixels(px);
            tex.Apply();
            return tex;
        }

        // world XZ [-220..220] -> map uv [0..1]
        public Vector2 WorldToMap(Vector3 w)
        {
            return new Vector2(Mathf.Clamp01(w.x / 440f + 0.5f), Mathf.Clamp01(w.z / 440f + 0.5f));
        }

        void ScreenMap()
        {
            var p = Full("map", new Color(0.03f, 0.04f, 0.06f, 0.97f));
            var frame = B.Panel(p, "MapFrame", new Color(0, 0, 0, 0.5f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-330, -330), new Vector2(330, 330));
            // title AFTER the frame so the frame can't cover it
            B.Label(p, Config.L("map", Lang()), 54, TextAnchor.MiddleCenter, new Color(1f, 0.83f, 0.32f),
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-400, -118), new Vector2(400, -58));
            // aged paper backdrop behind the procedural map (GetPixels needs read/write — RawImage doesn't)
            var paperBg = new GameObject("MapPaper", typeof(RectTransform)).GetComponent<RectTransform>();
            paperBg.SetParent(frame, false);
            paperBg.anchorMin = Vector2.zero; paperBg.anchorMax = Vector2.one;
            paperBg.offsetMin = Vector2.zero; paperBg.offsetMax = Vector2.zero;
            var paperImg = new GameObject("paper", typeof(RectTransform)).GetComponent<RectTransform>();
            paperImg.SetParent(paperBg, false);
            paperImg.anchorMin = Vector2.zero; paperImg.anchorMax = Vector2.one;
            paperImg.offsetMin = Vector2.zero; paperImg.offsetMax = Vector2.zero;
            var pr = paperImg.gameObject.AddComponent<RawImage>();
            pr.texture = Assets.Tex("Textures/Extra/map_paper.png");
            pr.raycastTarget = false; pr.color = new Color(1f, 1f, 1f, 0.9f);
            _mapImg = B.Tex(frame, _mapTex, Vector2.zero, Vector2.one, new Vector2(8, 8), new Vector2(-8, -8));
            // district labels
            foreach (var d in Config.Districts)
            {
                var uv = WorldToMap(new Vector3(d.center.x, 0, d.center.y));
                B.Label(frame, Lang() == Config.Lang.AR ? d.nameAr : d.nameEn, 22, TextAnchor.MiddleCenter,
                    Color.white,
                    uv, uv, new Vector2(-70, -16), new Vector2(70, 16));
            }
            _mapImgRect = (RectTransform)frame;
            B.Label(p, Lang() == Config.Lang.AR ? "الصفر أصفر = أنت · الأخضر = الهدف" : "Yellow = you · Green = objective",
                24, TextAnchor.MiddleCenter, new Color(1, 1, 1, 0.8f),
                new Vector2(0.5f, 0), new Vector2(0.5f, 0), new Vector2(-400, 150), new Vector2(400, 200));
            B.Btn(p, Config.L("back", Lang()), new Vector2(0.5f, 0), new Vector2(0.5f, 0),
                new Vector2(-150, 40), new Vector2(150, 110), () => ShowHud());
        }
        RectTransform _mapImgRect;

        // brief / choice / ending / death / activities
        void ScreenBriefChoiceEnding()
        {
            // choice panel
            _choicePanel = B.Panel(_overlays, "Choice", new Color(0.04f, 0.05f, 0.08f, 0.95f),
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-380, -160), new Vector2(380, 160)).gameObject;
            B.Label(_choicePanel.transform, "", 32, TextAnchor.UpperCenter, Color.white,
                new Vector2(0, 1), new Vector2(1, 1), new Vector2(20, -20), new Vector2(-20, -110));
            _choiceTxt = _choicePanel.GetComponentInChildren<Text>();
            B.Btn(_choicePanel.transform, Config.L("choice_yes", Lang()),
                new Vector2(0, 0), new Vector2(0.5f, 0), new Vector2(30, 30), new Vector2(-15, 110),
                () => Missions.I.OnChoice(true), new Color(0.15f, 0.4f, 0.2f));
            B.Btn(_choicePanel.transform, Config.L("choice_no", Lang()),
                new Vector2(0.5f, 0), new Vector2(1, 0), new Vector2(15, 30), new Vector2(-30, 110),
                () => Missions.I.OnChoice(false), new Color(0.5f, 0.18f, 0.15f));
            _choicePanel.SetActive(false);

            // ending screen (per-ending art swapped in ShowEnding)
            var e = Full("ending", new Color(0.02f, 0.03f, 0.05f));
            _endingImg = B.Tex(e, null, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            _endingImg.raycastTarget = false;
            _endingImg.color = Color.clear;
            var esc = B.Panel(e, "EndingScrim", new Color(0.02f, 0.03f, 0.05f, 0.55f),
                Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            esc.GetComponent<Image>().raycastTarget = false;
            _endingTxt = B.Label(e, "", 40, TextAnchor.MiddleCenter, Color.white,
                new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-500, -100), new Vector2(500, 100));
            B.Label(e, Config.L("ending_ar", Lang()), 64, TextAnchor.MiddleCenter, new Color(1f, 0.83f, 0.32f),
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-400, -220), new Vector2(400, -120));
            B.Btn(e, Config.L("to_title", Lang()), new Vector2(0.5f, 0), new Vector2(0.5f, 0),
                new Vector2(-180, 50), new Vector2(180, 130), () =>
                {
                    SaveSystem.SavePlayerState();
                    AudioDirector.I.MusicPlay("Audio/Radio/menu_theme.wav");
                    ShowScreen("title");
                });
        }
        Text _choiceTxt, _endingTxt;
        RawImage _endingImg;

        void ScreenDeath()
        {
            var p = Full("death", new Color(0.35f, 0.03f, 0.03f, 0.9f));
            B.Label(p, Config.L("dead", Lang()), 80, TextAnchor.MiddleCenter, Color.white,
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-400, -260), new Vector2(400, -140));
            B.Btn(p, Config.L("respawn", Lang()), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-200, -60), new Vector2(200, 10), () => Player.I.Respawn());
            B.Btn(p, Config.L("to_title", Lang()), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-200, -150), new Vector2(200, -80), () =>
                {
                    SaveSystem.SavePlayerState();
                    AudioDirector.I.MusicPlay("Audio/Radio/menu_theme.wav");
                    ShowScreen("title");
                });
        }

        void ScreenActivities()
        {
            // side activities launcher (also reachable from phone)
            var p = Full("activities", new Color(0.05f, 0.06f, 0.09f, 0.96f));
            B.Label(p, Config.L("activities", Lang()), 54, TextAnchor.MiddleCenter, Color.white,
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-400, -170), new Vector2(400, -80));
            string[][] jobs =
            {
                new[] { "taxi_side", "taxi" },
                new[] { "delivery", "deliver" },
                new[] { "race_side", "race" },
                new[] { "sit_cafe", "cafe" },
            };
            float y = -80;
            foreach (var j in jobs)
            {
                string kind = j[1];
                B.Btn(p, Config.L(j[0], Lang()), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                    new Vector2(-220, y - 70), new Vector2(220, y), () =>
                    {
                        Missions.I.StartSideJob(kind);
                        ShowHud();
                    }, null, 28);
                y -= 90;
            }
            B.Btn(p, Config.L("back", Lang()), new Vector2(0.5f, 0), new Vector2(0.5f, 0),
                new Vector2(-150, 40), new Vector2(150, 110), () => ShowHud());
        }

        // ------------------------------------------------------------ runtime API
        public void Toast(string msg)
        {
            _toast.text = B.S(msg);
            _toastBg.gameObject.SetActive(true);
            _toastT = 2.6f;
        }

        public void SetPrompt(string msg)
        {
            _prompt.text = B.S(msg);
        }

        public void ShowDialogue(string text, string voiceFile)
        {
            _dlgTxt.text = B.S(text);
            _dlgTxt.transform.parent.gameObject.SetActive(true);
            _dlgT = 4.5f;
            if (!string.IsNullOrEmpty(voiceFile))
                AudioDirector.I.PlaySfx("Audio/Voices/" + voiceFile + ".wav", 1f);
        }

        public void ShowBrief(Mission m)
        {
            var lang = Lang();
            var lines = m.Brief(lang);
            _briefTxt.text = "▸ " + B.S(m.Title(lang)) + "\n" + string.Join("\n", B.SA(lines));
            _briefTxt.transform.parent.gameObject.SetActive(true);
            _briefT = 6f;
        }

        public void ShowChoice(Mission m)
        {
            var lang = Lang();
            var lines = m.Brief(lang);
            _choiceTxt.text = B.S(m.Title(lang)) + "\n" + B.S(lines.Length > 1 ? lines[1] : lines[0]);
            _choicePanel.SetActive(true);
        }

        public void HideChoice() => _choicePanel.SetActive(false);

        public void ShowEnding(int idx)
        {
            var lang = Lang();
            if (_endingImg != null)
            {
                var keys = new[] { "deal", "street", "neutral" };
                var tex = Resources.Load<Texture2D>("Textures/Endings/ending_" + keys[Mathf.Clamp(idx, 0, keys.Length - 1)]);
                if (tex != null) { _endingImg.texture = tex; _endingImg.color = Color.white; }
            }
            _endingTxt.text = B.S(lang == Config.Lang.AR ? Config.EndingAr[idx] : Config.EndingEn[idx]);
            AudioDirector.I.PlaySfx("Audio/Missions/sting_dramatic.wav");
            AudioDirector.I.MusicPlay("Audio/Radio/menu_theme.wav");
            ShowScreen("ending");
            MarkStarted();
        }

        // ------------------------------------------------------------ frame
        void Update()
        {
            var inp = InputHub.I;
            if (inp.PausePressed)
            {
                if (ScreenOpen == "hud") ShowScreen("pause");
                else if (ScreenOpen == "pause") ShowHud();
                else if (ScreenOpen == "settings" || ScreenOpen == "map" || ScreenOpen == "phone" ||
                         ScreenOpen == "activities" || ScreenOpen == "controls")
                    ShowScreen("pause");
            }
            if (ScreenOpen == "hud" || ScreenOpen == "none")
            {
                if (inp.PhonePressed) ShowScreen("phone");
                if (inp.MapPressed) ShowScreen("map");
                if (inp.PhotoPressed) TogglePhoto();
            }

            // timers
            if (_toastT > 0) { _toastT -= Time.unscaledDeltaTime; if (_toastT <= 0) _toastBg.gameObject.SetActive(false); }
            if (_briefT > 0) { _briefT -= Time.unscaledDeltaTime; if (_briefT <= 0) _briefTxt.transform.parent.gameObject.SetActive(false); }
            if (_dlgT > 0) { _dlgT -= Time.unscaledDeltaTime; if (_dlgT <= 0) _dlgTxt.transform.parent.gameObject.SetActive(false); }

            if (ScreenOpen == "hud") RefreshHud();
        }

        public void TogglePhotoMode() => TogglePhoto();

        void TogglePhoto()
        {
            Game.I.PhotoMode = !Game.I.PhotoMode;
            _hud.gameObject.SetActive(!Game.I.PhotoMode);
            Toast(Game.I.PhotoMode ? "وضع التصوير — اضغط P أو زر الكاميرا للخروج" : "");
            AudioDirector.I.PlaySfx("Audio/UI/shutter.wav");
        }

        void RefreshHud()
        {
            var p = Player.I;
            if (p == null) return;
            _money.text = p.Money + " EGP";
            float hp = Mathf.Clamp01(p.Health / Config.PlayerStartHealth);
            _healthBar.rectTransform.anchorMax = new Vector2(Mathf.Max(0.02f, hp), 1);
            _healthBar.color = hp > 0.5f ? new Color(0.35f, 0.85f, 0.4f)
                            : hp > 0.25f ? new Color(0.95f, 0.75f, 0.2f) : new Color(0.9f, 0.25f, 0.2f);
            _healthTxt.text = Mathf.CeilToInt(p.Health) + " / " + (int)Config.PlayerStartHealth;
            var d = Config.ById(Game.I.District);
                _district.text = Lang() == Config.Lang.AR ? B.S(d.nameAr) : d.nameEn;

            // clock from World time
            var w = World.I;
            if (w != null)
            {
                float h = w.TimeOfDay * 24f;
                _clock.text = string.Format("{0:00}:{1:00}", Mathf.FloorToInt(h), Mathf.FloorToInt((h % 1) * 60));
            }

            // minimap camera follows player
            if (_miniCam != null && p != null)
            {
                _miniCam.transform.position = p.transform.position + Vector3.up * 160f;
                var mp = WorldToMap(p.transform.position);
                _mapMarker.anchoredPosition = new Vector2(
                    (mp.x - 0.5f) * 204f * 2f, (mp.y - 0.5f) * 204f * 2f);
                // mission dot
                var m = Missions.I.Current;
                bool hasM = m != null || Missions.I.SideJob != null;
                _missionMarker.gameObject.SetActive(hasM);
                if (hasM)
                {
                    var tgt = m != null ? m.target : Vector3.zero;
                    var mu = WorldToMap(tgt);
                    _missionMarker.anchoredPosition = new Vector2(
                        (mu.x - 0.5f) * 204f * 2f, (mu.y - 0.5f) * 204f * 2f);
                }
            }
        }
    }
}
