// WANTED: CAIRO — مطلوب في القاهرة · runtime bootstrap (zero scene references)
using UnityEngine;
using UnityEngine.Rendering;

namespace Wesh
{
    public static class Bootstrap
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Init()
        {
            if (GameObject.Find("GameRoot") != null) return;
            var root = new GameObject("GameRoot");
            Object.DontDestroyOnLoad(root);

            ApplyQualityFromSave();
            ApplyRenderPipeline();
            Screen.orientation = ScreenOrientation.LandscapeLeft;
            Application.targetFrameRate = 60;
            QualitySettings.vSyncCount = 0;

            root.AddComponent<Game>();
            root.AddComponent<Core>();
            root.AddComponent<InputHub>();
            root.AddComponent<World>();
            root.AddComponent<Missions>();
            root.AddComponent<UIManager>();

            // player + clean up any scene cameras (Boot.unity is intentionally empty of refs)
            foreach (var cam in Object.FindObjectsByType<Camera>(FindObjectsSortMode.None))
                if (cam.gameObject.name != "MiniCam") Object.Destroy(cam.gameObject);
            foreach (var l in Object.FindObjectsByType<AudioListener>(FindObjectsSortMode.None))
                Object.Destroy(l);
            var p = new GameObject("Player");
            p.AddComponent<Player>();
        }

        static void ApplyRenderPipeline()
        {
            // Hand-authored URP asset lives in Resources/Rendering. If it fails to
            // load, the project falls back to the built-in pipeline and MaterialFactory
            // switches to the Standard shader automatically.
            var urp = Resources.Load<RenderPipelineAsset>("Rendering/URP_Pipeline");
            if (urp != null)
            {
                GraphicsSettings.defaultRenderPipeline = urp;
                QualitySettings.renderPipeline = urp;
                Debug.Log("[WANTED] URP pipeline assigned");
            }
            else
            {
                Debug.LogWarning("[WANTED] URP asset missing — built-in pipeline");
            }
        }

        static void ApplyQualityFromSave()
        {
            var save = SaveSystem.Load();
            QualityController.Apply(save.qualityTier);
        }
    }

    // ---------------------------------------------------------------- one-up game flow
    public class Game : MonoBehaviour
    {
        public static Game I;
        public string District = "shubra";
        public bool Paused;
        public bool PhotoMode;

        void Awake() => I = this;

        void Update()
        {
            // "loading" must NOT pause the game: timeScale=0 freezes the WaitForSeconds
            // inside LoadRoutine and the loading screen hangs forever.
            var so = UIManager.I != null ? UIManager.I.ScreenOpen : "none";
            if (so != "none" && so != "hud" && so != "loading")
                Paused = true;
            else if (Missions.I == null || !Missions.I.CutsceneActive)
                Paused = false;
            Time.timeScale = (Paused || PhotoMode) ? 0f : 1f;
        }

        public void TravelTo(string district)
        {
            District = district;
            World.I.OnTravel(district);
            Missions.I.OnDistrictChanged(district);
            UIManager.I.ShowHud();
        }
    }

    // ---------------------------------------------------------------- quality tiers
    public static class QualityController
    {
        public static void Apply(int tier) // 0 low, 1 medium, 2 high
        {
            tier = Mathf.Clamp(tier, 0, 2);
            QualitySettings.SetQualityLevel(tier == 0 ? 0 : tier == 1 ? 2 : 5, true);
            QualitySettings.shadows = tier == 0 ? ShadowQuality.Disable
                : tier == 1 ? ShadowQuality.HardOnly : ShadowQuality.All;
            QualitySettings.shadowDistance = tier == 0 ? 0f : tier == 1 ? 40f : 70f;
            QualitySettings.pixelLightCount = tier == 0 ? 0 : tier == 1 ? 1 : 2;
            QualitySettings.antiAliasing = tier == 0 ? 0 : tier == 1 ? 2 : 4;
            QualitySettings.anisotropicFiltering = tier == 0 ? AnisotropicFiltering.Disable : AnisotropicFiltering.Enable;
            QualitySettings.lodBias = tier == 0 ? 0.7f : 1f;
            QualitySettings.masterTextureLimit = tier == 0 ? 1 : 0;
            if (tier == 0) Screen.SetResolution(Mathf.Max(640, Screen.width * 2 / 3),
                Mathf.Max(360, Screen.height * 2 / 3), true);
            else Screen.SetResolution(Screen.currentResolution.width, Screen.currentResolution.height, true);
        }

        public static int AutoTier()
        {
            int mem = SystemInfo.systemMemorySize;
            if (mem >= 6000 && SystemInfo.graphicsMemorySize >= 1500) return 2;
            if (mem >= 3500) return 1;
            return 0;
        }
    }
}
