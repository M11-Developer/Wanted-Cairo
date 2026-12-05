// WANTED: CAIRO — mission system: main story, choices, endings, side jobs (phone)
using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Wesh
{
    public class Missions : MonoBehaviour
    {
        public static Missions I;
        public bool CutsceneActive;
        public Mission Current;             // active main mission
        public string SideJob;              // active side job id (taxi|deliver|race|cafe)
        public int ObjectiveCount;          // progress inside current objective
        public float SideTimer;
        public bool ChoiceOpen;

        int _nextMain;                      // index of next main mission in Config.Missions
        Transform _marker, _marker2;
        readonly List<Transform> _points = new List<Transform>();
        readonly List<GameObject> _pickups = new List<GameObject>();
        readonly List<NPC> _thugs = new List<NPC>();
        Vehicle _jobVehicle;
        Vector3 _jobFrom, _jobTo;
        float _cafeHeal;
        bool _escapeRunning;
        string _district;
        bool _started;

        void Awake()
        {
            I = this;
            var save = SaveSystem.Load();
            for (int i = 0; i < Config.Missions.Length; i++)
                if (!Config.Missions[i].side && save.Done(Config.Missions[i].id)) _nextMain = i + 1;
        }

        void Start()
        {
            _district = Game.I.District;
            // resume first un-done mission silently; m1 begins when player is in shubra
            StartCoroutine(BeginWhenReady());
        }

        IEnumerator BeginWhenReady()
        {
            // wait until the player actually starts from the title screen
            while (UIManager.I == null || !UIManager.I.Started) yield return null;
            yield return new WaitForSeconds(1.5f);
            TryStartNext();
        }

        Mission NextMain()
        {
            while (_nextMain < Config.Missions.Length)
            {
                var m = Config.Missions[_nextMain];
                if (m.requires != null && !SaveSystem.Load().Done(m.requires)) { _nextMain++; continue; }
                return m;
            }
            return null;
        }

        public void OnDistrictChanged(string d)
        {
            _district = d;
            if (Current == null) TryStartNext();
        }

        void TryStartNext()
        {
            if (Current != null || SideJob != null || ChoiceOpen) return;
            var m = NextMain();
            if (m == null) return;
            if (m.district != _district && !_started) return; // wait until player is there
            StartMission(m);
        }

        public void StartMission(Mission m)
        {
            Current = m;
            ObjectiveCount = 0;
            _started = true;
            Bus.Fire("mission_started", m);
            UIManager.I.ShowBrief(m);
            AudioDirector.I.PlaySfx("Audio/UI/mission_start.wav", 0.9f);

            switch (m.type)
            {
                case "goto":
                case "talk":
                    SpawnMarker(m.target, m.range);
                    if (m.id == "m1") PlayLine("m1_zain");
                    break;
                case "drive":
                    SpawnMarker(m.target, m.range);
                    PlayLine("m2_driver");
                    break;
                case "collect":
                    SpawnMarker(m.target, m.range);
                    SpawnPickups(m);
                    PlayLine("m4_vendor");
                    break;
                case "race":
                    SpawnMarker(m.target, m.range);
                    PlayLine("m5_mina");
                    break;
                case "choice":
                    SpawnMarker(m.target, m.range);
                    PlayLine(m.id == "m6" ? "m6_adel" : "m10_elder");
                    break;
                case "defeat":
                    SpawnMarker(m.target, m.range);
                    SpawnThugs(m);
                    PlayLine("m8_thug");
                    break;
                case "escape":
                    SpawnMarker(m.target, m.range);
                    PlayLine("m9_mina");
                    break;
            }
        }

        void PlayLine(string voice)
        {
            // dialogue text from mission brief; voice from Voices/
            var txt = Current != null
                ? (SaveSystem.Load().lang == (int)Config.Lang.AR ? Current.briefAr[0] : Current.briefEn[0])
                : "";
            UIManager.I.ShowDialogue(txt, voice);
        }

        // --------------------------------------------------------- markers/points
        public void SpawnMarker(Vector3 pos, float range)
        {
            ClearMarker();
            _marker = MakeRing(pos, new Color(0.2f, 1f, 0.5f));
        }

        void ClearMarker()
        {
            if (_marker != null) { Destroy(_marker.gameObject); _marker = null; }
        }

        Transform MakeRing(Vector3 pos, Color c)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            go.name = "Marker";
            go.transform.position = pos + Vector3.up * 1.2f;
            go.transform.localScale = new Vector3(1.6f, 1.2f, 1.6f);
            Object.Destroy(go.GetComponent<Collider>());
            var r = go.GetComponent<Renderer>();
            r.sharedMaterial = Mats.Get("marker", null, c, true, 0.4f, 0f, c * 0.8f);
            return go.transform;
        }

        void SpawnPickups(Mission m)
        {
            for (int i = 0; i < m.count; i++)
            {
                var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
                go.name = "Pickup";
                go.transform.position = m.target + new Vector3(Random.Range(-8, 8), 1f, Random.Range(-8, 8));
                go.transform.localScale = Vector3.one * 0.7f;
                var r = go.GetComponent<Renderer>();
                r.sharedMaterial = Mats.Get("pickup", null, new Color(1f, 0.85f, 0.2f), false, 0.5f, 0f,
                    new Color(0.7f, 0.55f, 0.1f));
                _pickups.Add(go);
            }
        }

        void SpawnThugs(Mission m)
        {
            for (int i = 0; i < m.count; i++)
            {
                var t = World.I.SpawnThugAt(m.target + new Vector3(Random.Range(-6, 6), 0, Random.Range(-6, 6)));
                if (t != null) _thugs.Add(t);
            }
        }

        // --------------------------------------------------------- per-frame
        void Update()
        {
            if (Game.I.Paused) return;
            if (_marker != null) _marker.Rotate(0, 90f * Time.deltaTime, 0);

            if (Current != null) UpdateMain();
            if (SideJob != null) UpdateSide();
            if (ChoiceOpen) return;

            // side-job initiation from world markers is handled by UI (phone)
        }

        void UpdateMain()
        {
            var m = Current;
            var p = Player.I;
            float d = Vector3.Distance(p.transform.position, m.target);

            switch (m.type)
            {
                case "goto":
                    if (d < m.range) Complete(m);
                    break;

                case "talk":
                    if (d < m.range + 2f)
                    {
                        // show prompt; interact advances
                        UIManager.I.SetPrompt("E — " + Config.L("objective", LangOf()));
                        if (InputHub.I.InteractPressed)
                        {
                            PlayVoice(m.id == "m3" ? "m3_adel" : "m7_mina");
                            Complete(m);
                        }
                    }
                    else UIManager.I.SetPrompt("");
                    break;

                case "drive":
                    if (p.InVehicle && d < m.range + 6f) Complete(m);
                    break;

                case "collect":
                    // pick up nearby boxes
                    for (int i = _pickups.Count - 1; i >= 0; i--)
                    {
                        if (_pickups[i] == null) continue;
                        if (Vector3.Distance(p.transform.position, _pickups[i].transform.position) < 2f)
                        {
                            Destroy(_pickups[i]);
                            _pickups.RemoveAt(i);
                            ObjectiveCount++;
                            AudioDirector.I.PlaySfx("Audio/Player/pickup.wav");
                            UIManager.I.Toast(ObjectiveCount + " / " + m.count);
                            if (ObjectiveCount >= m.count) Complete(m);
                        }
                    }
                    break;

                case "race":
                    UpdateRace(m, d);
                    break;

                case "defeat":
                    int alive = 0;
                    foreach (var t in _thugs) if (t != null && t.Alive) alive++;
                    ObjectiveCount = m.count - alive;
                    UIManager.I.SetPrompt(ObjectiveCount + " / " + m.count);
                    if (alive == 0) Complete(m);
                    break;

                case "choice":
                    if (d < m.range && !ChoiceOpen)
                    {
                        ChoiceOpen = true;
                        UIManager.I.ShowChoice(m);
                    }
                    break;

                case "escape":
                    if (!_escapeRunning)
                    {
                        _escapeRunning = true;
                        SideTimer = 30f;
                        StartCoroutine(EscapeTick());
                    }
                    if (_escapeRunning && d > 45f && p.InVehicle) Complete(m);
                    break;
            }
        }

        IEnumerator EscapeTick()
        {
            while (SideTimer > 0 && Current != null && Current.type == "escape")
            {
                SideTimer -= Time.deltaTime;
                UIManager.I.SetPrompt(Mathf.CeilToInt(SideTimer) + "s");
                if (SideTimer <= 0)
                {
                    // fail -> retry mission
                    UIManager.I.Toast("فوات الوقت! جرّب تاني");
                    AudioDirector.I.PlaySfx("Audio/UI/fail.wav");
                    var m = Current;
                    Cleanup();
                    Current = null;
                    StartMission(m);
                    yield break;
                }
                yield return null;
            }
        }

        void UpdateRace(Mission m, float d)
        {
            if (_points.Count == 0)
            {
                // create checkpoint ring sequence around district
                var cd = Config.ById(m.district).center;
                var c = new Vector3(cd.x, 0, cd.y);
                for (int i = 0; i < m.count; i++)
                {
                    float a = i * Mathf.PI * 2 / m.count;
                    var pos = c + new Vector3(Mathf.Cos(a) * 34f, 1f, Mathf.Sin(a) * 34f);
                    var ring = MakeRing(pos, new Color(1f, 0.75f, 0.1f));
                    ring.name = "CP";
                    _points.Add(ring);
                }
                ClearMarker();
            }
            var p = Player.I;
            if (!p.InVehicle) { UIManager.I.SetPrompt("اركب عربية!"); return; }
            var cp = _points[0];
            if (cp == null) { _points.RemoveAt(0); return; }
            if (Vector3.Distance(p.transform.position, cp.position) < 6f)
            {
                Destroy(cp.gameObject);
                _points.RemoveAt(0);
                ObjectiveCount++;
                AudioDirector.I.PlaySfx("Audio/Player/checkpoint.wav");
                UIManager.I.Toast(ObjectiveCount + " / " + m.count);
                if (_points.Count == 0) Complete(m);
            }
            else UIManager.I.SetPrompt("CP " + ObjectiveCount + "/" + m.count);
        }

        // --------------------------------------------------------- completion
        void Complete(Mission m)
        {
            Cleanup();
            Player.I.AddMoney((int)m.reward);
            SaveSystem.Load().MarkDone(m.id);
            SaveSystem.SavePlayerState();
            AudioDirector.I.PlaySfx("Audio/UI/success.wav");
            UIManager.I.Toast("+ " + m.reward + " EGP");

            bool wasLast = m.id == "m10";
            if (wasLast)
            {
                int ending = EndingIndex();
                Current = null;
                UIManager.I.ShowEnding(ending);
                return;
            }

            Current = null;
            _nextMain++;
            // brief pause then next
            StartCoroutine(NextAfter(2f));
        }

        int EndingIndex()
        {
            var s = SaveSystem.Load();
            if ((s.choiceFlags & 1) != 0 && (s.choiceFlags & 2) != 0) return 2; // both deals -> neutral
            if ((s.choiceFlags & 1) != 0) return 0;                              // accepted deal
            if ((s.choiceFlags & 2) != 0) return 1;                              // street path
            return 2;
        }

        IEnumerator NextAfter(float s)
        {
            yield return new WaitForSeconds(s);
            TryStartNext();
        }

        public void OnChoice(bool accept)
        {
            ChoiceOpen = false;
            var m = Current;
            if (m == null) return;
            var s = SaveSystem.Load();
            if (m.id == "m6")
            {
                if (accept) { s.choiceFlags |= 1; PlayVoice("m6_yes"); }
                else { s.choiceFlags &= ~1; PlayVoice("m6_no"); }
            }
            else if (m.id == "m10")
            {
                if (accept) s.choiceFlags |= 2; // stand with the street
                else s.choiceFlags |= 1;        // take the deal again
            }
            SaveSystem.Save(s);
            UIManager.I.HideChoice();
            Complete(m);
        }

        void PlayVoice(string v)
        {
            AudioDirector.I.PlaySfx("Audio/Voices/" + v + ".wav", 1f);
        }

        public void OnPlayerEnteredVehicle(Vehicle v)
        {
            // escort/taxi jobs track this
            if (SideJob == "taxi" && _jobVehicle == null) { /* first car after fare start */ }
        }

        void Cleanup()
        {
            ClearMarker();
            foreach (var t in _points) if (t != null) Destroy(t.gameObject);
            _points.Clear();
            foreach (var p in _pickups) if (p != null) Destroy(p);
            _pickups.Clear();
            foreach (var t in _thugs) if (t != null && t.Alive) t.Damage(999, t.transform.position + Vector3.up);
            _thugs.Clear();
            _escapeRunning = false;
            UIManager.I.SetPrompt("");
        }

        // ==================================================== SIDE JOBS (phone)
        public void StartSideJob(string kind)
        {
            if (Current != null || SideJob != null)
            {
                UIManager.I.Toast("خلص الشغل اللي في إيدك الأول");
                return;
            }
            SideJob = kind;
            var d = Config.ById(Game.I.District);
            switch (kind)
            {
                case "taxi":
                    _jobFrom = new Vector3(d.center.x + Random.Range(-25, 25), 0, d.center.y + Random.Range(-25, 25));
                    var dstT = Config.Districts[Random.Range(0, Config.Districts.Length)].center;
                    _jobTo = new Vector3(dstT.x + Random.Range(-20, 20), 0, dstT.y + Random.Range(-20, 20));
                    SpawnMarker(_jobFrom, 5f);
                    PlayVoiceLine("contact_nadia");
                    UIManager.I.ShowBrief(new Mission
                    {
                        titleAr = "شغل تاكسي", titleEn = "Taxi Job",
                        briefAr = new[] { "روح للمكان وخد الراكب", "ودّيه للوجهة" },
                        briefEn = new[] { "Go to the pickup", "Drop the passenger off" },
                        reward = 600, type = "goto", target = _jobFrom, district = d.id
                    });
                    break;
                case "deliver":
                    _jobFrom = new Vector3(d.center.x + Random.Range(-20, 20), 0, d.center.y + Random.Range(-20, 20));
                    var zc = Config.ById("zamalek").center;
                    _jobTo = new Vector3(zc.x + Random.Range(-15, 15), 0, zc.y + Random.Range(-15, 15));
                    SpawnMarker(_jobFrom, 5f);
                    PlayVoiceLine("job_deliver");
                    UIManager.I.ShowBrief(new Mission
                    {
                        titleAr = "توصيل طرود", titleEn = "Delivery",
                        briefAr = new[] { "خد الطرد من النقطة", "ودّيه للزمالك" },
                        briefEn = new[] { "Pick up the package", "Take it to Zamalek" },
                        reward = 450, type = "goto", target = _jobFrom, district = d.id
                    });
                    break;
                case "race":
                    SideTimer = 60f;
                    var c = new Vector3(d.center.x, 0, d.center.y);
                    for (int i = 0; i < 6; i++)
                    {
                        float a = i * Mathf.PI * 2 / 6;
                        var ring = MakeRing(c + new Vector3(Mathf.Cos(a) * 30f, 1f, Mathf.Sin(a) * 30f),
                            new Color(1f, 0.5f, 0.1f));
                        _points.Add(ring);
                    }
                    PlayVoiceLine("m5_mina");
                    UIManager.I.Toast("سباق حر —6 محطات!");
                    break;
                case "cafe":
                    _cafeHeal = 12f;
                    UIManager.I.Toast("قاعد في القهوة… استمتع بالهواء");
                    AudioDirector.I.SetAmbience("cafe");
                    break;
            }
            AudioDirector.I.PlaySfx("Audio/UI/click.wav");
        }

        void PlayVoiceLine(string v) => AudioDirector.I.PlaySfx("Audio/Voices/" + v + ".wav", 1f);

        void UpdateSide()
        {
            var p = Player.I;
            switch (SideJob)
            {
                case "taxi":
                case "deliver":
                    float d1 = Vector3.Distance(p.transform.position, _jobFrom);
                    float d2 = Vector3.Distance(p.transform.position, _jobTo);
                    if (ObjectiveCount == 0)
                    {
                        UIManager.I.SetPrompt("النقطة: " + Mathf.RoundToInt(d1) + "m");
                        if (d1 < 5f && (SideJob == "deliver" || p.InVehicle || true))
                        {
                            ObjectiveCount = 1;
                            SpawnMarker(_jobTo, 6f);
                            AudioDirector.I.PlaySfx("Audio/Player/pickup.wav");
                            UIManager.I.Toast(SideJob == "taxi" ? "الراكب ركب… ودّيه!" : "الطرد معاك!");
                            PlayVoiceLine(SideJob == "taxi" ? "contact_nadia2" : "job_deliver_done");
                        }
                    }
                    else
                    {
                        UIManager.I.SetPrompt("الوجهة: " + Mathf.RoundToInt(d2) + "m");
                        if (d2 < 7f)
                        {
                            int reward = SideJob == "taxi" ? 600 : 450;
                            Player.I.AddMoney(reward);
                            AudioDirector.I.PlaySfx("Audio/UI/cash.wav");
                            UIManager.I.Toast("خلصت الشغل! +" + reward);
                            PlayVoiceLine(SideJob == "taxi" ? "job_taxi_done" : "job_deliver_done");
                            EndSide();
                        }
                    }
                    break;

                case "race":
                    SideTimer -= Time.deltaTime;
                    UIManager.I.SetPrompt(Mathf.CeilToInt(SideTimer) + "s  CP " + ObjectiveCount + "/6");
                    if (_points.Count == 0) { EndSide(); break; }
                    var cp = _points[0];
                    if (cp == null) { _points.RemoveAt(0); break; }
                    if (p.InVehicle && Vector3.Distance(p.transform.position, cp.position) < 6f)
                    {
                        Destroy(cp.gameObject);
                        _points.RemoveAt(0);
                        ObjectiveCount++;
                        AudioDirector.I.PlaySfx("Audio/Player/checkpoint.wav");
                        if (_points.Count == 0)
                        {
                            Player.I.AddMoney(900);
                            AudioDirector.I.PlaySfx("Audio/UI/cash.wav");
                            UIManager.I.Toast("كسبت السباق! +900");
                            EndSide();
                        }
                    }
                    else if (SideTimer <= 0)
                    {
                        UIManager.I.Toast("خلص الوقت!");
                        AudioDirector.I.PlaySfx("Audio/UI/fail.wav");
                        EndSide();
                    }
                    break;

                case "cafe":
                    _cafeHeal -= Time.deltaTime;
                    Player.I.Health = Mathf.Min(Config.PlayerStartHealth, Player.I.Health + 4f * Time.deltaTime);
                    UIManager.I.SetPrompt("قهوة… " + Mathf.CeilToInt(_cafeHeal) + "s");
                    if (_cafeHeal <= 0)
                    {
                        AudioDirector.I.SetAmbience(Config.ById(Game.I.District).ambience);
                        UIManager.I.Toast(" ريّحت! الصحة كاملة");
                        EndSide();
                    }
                    break;
            }
        }

        void EndSide()
        {
            Cleanup();
            SideJob = null;
            ObjectiveCount = 0;
            UIManager.I.SetPrompt("");
        }

        Config.Lang LangOf() => (Config.Lang)SaveSystem.Load().lang;

        // called by interact key while near mission target (Player.cs)
        public bool TryInteract()
        {
            if (Current != null && Current.type == "talk")
            {
                var d = Vector3.Distance(Player.I.transform.position, Current.target);
                if (d < Current.range + 3f) return true; // handled in UpdateMain
            }
            return false;
        }
    }
}
