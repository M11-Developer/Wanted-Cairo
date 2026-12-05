// WANTED: CAIRO — in-game phone: messages, jobs (employment), bank, radio, contacts, news…
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Wesh
{
    public static class PhoneUI
    {
        static UIManager _ui;
        static RectTransform _phone, _screen;
        static Text _title, _body;
        static bool _rang;
        static int _msgRead;

        public static void Build(UIManager ui, RectTransform screens, System.Action<string, RectTransform> register)
        {
            _ui = ui;
            // phone body (right side, portrait)
            _phone = B.Panel(screens, "phone", new Color(0.04f, 0.05f, 0.07f, 0.98f),
                new Vector2(1, 0.5f), new Vector2(1, 0.5f),
                new Vector2(-430, -400), new Vector2(-30, 400));
            _phone.gameObject.SetActive(false);
            register("phone", _phone);

            // status bar
            var status = B.Panel(_phone, "Status", new Color(0.1f, 0.12f, 0.16f),
                new Vector2(0, 1), new Vector2(1, 1), new Vector2(0, -44), new Vector2(0, 0));
            B.Label(status, "طلوب فون · 4G · 87%", 20, TextAnchor.MiddleRight, new Color(0.7f, 0.9f, 0.7f),
                Vector2.zero, Vector2.one, new Vector2(14, 0), new Vector2(-14, 0));

            _title = B.Label(_phone, "التطبيقات", 30, TextAnchor.MiddleCenter, new Color(1f, 0.83f, 0.32f),
                new Vector2(0, 1), new Vector2(1, 1), new Vector2(0, -96), new Vector2(0, -48));

            // app grid container
            _screen = B.Panel(_phone, "AppScreen", Color.clear,
                new Vector2(0, 0), new Vector2(1, 1), new Vector2(10, 60), new Vector2(-10, -100));
            _body = null;

            BuildHome();

            // home + back
            B.Btn(_phone, _ui.Lang() == Config.Lang.AR ? "الرئيسية" : "Home", new Vector2(0, 0), new Vector2(1, 0),
                new Vector2(14, 8), new Vector2(-14, 50), () => BuildHome(), new Color(0.15f, 0.17f, 0.22f), 26);
        }

        static void ClearScreen()
        {
            foreach (Transform c in _screen) UnityEngine.Object.Destroy(c.gameObject);
        }

        static void App(string name, string emoji, Color col, System.Action open)
        {
            // grid layout by index
            int idx = _screen.childCount;
            int col_i = idx % 3, row = idx / 3;
            float x0 = 14 + col_i * 128, y0 = -14 - row * 128;
            var cell = B.Panel(_screen, "app_" + name, col,
                new Vector2(0, 1), new Vector2(0, 1),
                new Vector2(x0, y0 - 112), new Vector2(x0 + 112, y0));
            B.Label(cell, emoji, 44, TextAnchor.MiddleCenter, Color.white,
                new Vector2(0, 0.45f), new Vector2(1, 1), Vector2.zero, Vector2.zero);
            B.Label(cell, name, 19, TextAnchor.MiddleCenter, Color.white,
                new Vector2(0, 0), new Vector2(1, 0.42f), new Vector2(2, 0), new Vector2(-2, 6));
            var b = cell.gameObject.AddComponent<Button>();
            b.targetGraphic = cell.GetComponent<Image>();
            b.onClick.AddListener(() => { AudioDirector.I.PlaySfx("Audio/UI/click.wav"); open(); });
        }

        static void Head(string t)
        {
            _title.text = B.S(t);
        }

        static void BuildHome()
        {
            Head("طلوب فون");
            ClearScreen();
            _msgRead = Mathf.Max(_msgRead, UnreadCount());
            App("الرسائل", "ر", new Color(0.16f, 0.35f, 0.55f), OpenMessages);
            App("الوظائف", "و", new Color(0.2f, 0.45f, 0.25f), OpenJobs);
            App("الخريطة", "خ", new Color(0.35f, 0.3f, 0.5f), () => _ui.ShowScreen("map"));
            App("الإذاعة", "ذ", new Color(0.55f, 0.25f, 0.2f), OpenRadio);
            App("البنك", "ب", new Color(0.15f, 0.4f, 0.45f), OpenBank);
            App("الكاميرا", "ك", new Color(0.3f, 0.3f, 0.33f), () =>
            {
                _ui.ShowHud();
                _ui.TogglePhotoMode();
            });
            App("جهات الاتصال", "ج", new Color(0.4f, 0.3f, 0.5f), OpenContacts);
            App("الأخبار", "ن", new Color(0.5f, 0.4f, 0.2f), OpenNews);
            App("الإعدادات", "س", new Color(0.3f, 0.32f, 0.36f), () => _ui.ShowScreen("settings"));

            if (!_rang)
            {
                _rang = true;
                AudioDirector.I.PlaySfx("Audio/UI/ring.wav", 0.8f);
                StartCoroutine();
            }
        }

        static void StartCoroutine()
        {
            // play message tone shortly after first ring
            _ui.StartCoroutine(RingSeq());
        }

        static IEnumerator RingSeq()
        {
            yield return new WaitForSeconds(1.2f);
            AudioDirector.I.PlaySfx("Audio/UI/msg_tone.wav", 0.9f);
            _ui.Toast("رسالة جديدة!");
        }

        // ------------------------------------------------------------ messages
        static int UnreadCount()
        {
            var s = SaveSystem.Load();
            int n = 0;
            if (s.Done("m1")) n++;
            if (s.Done("m3")) n++;
            if (s.Done("m6")) n++;
            if (s.Done("m9")) n++;
            return n;
        }

        static void OpenMessages()
        {
            Head("الرسائل");
            ClearScreen();
            var s = SaveSystem.Load();
            var items = new List<(string from, string key, string requires)>();
            if (s.Done("m1")) items.Add(("زين", "msg1", null));
            if (s.Done("m3")) items.Add(("بيشمهندس عادل", "msg2", null));
            if (s.Done("m6")) items.Add(("mina", "msg3", null));
            items.Add(("الحارة", "msg1", "locked"));
            float y = -10;
            int shown = 0;
            foreach (var it in items)
            {
                if (it.requires == "locked" && !s.hasData) continue;
                string from = it.from == "mina" ? "مينا" : it.from;
                string preview = Config.L(it.key, _ui.Lang());
                string label = from + " — " + preview;
                var b = B.Btn(_screen, label,
                    new Vector2(0, 1), new Vector2(1, 1),
                    new Vector2(8, y - 74), new Vector2(-8, y),
                    () => OpenMessage(it.key, from), new Color(0.1f, 0.13f, 0.18f), 20);
                y -= 84;
                shown++;
                if (shown > 5) break;
            }
            if (shown == 0)
                B.Label(_screen, "مفيش رسائل لحد الآن…", 24, TextAnchor.MiddleCenter,
                    new Color(1, 1, 1, 0.7f), new Vector2(0.5f, 0.7f), new Vector2(0.5f, 0.7f),
                    new Vector2(-250, -30), new Vector2(250, 30));
            BackHome();
        }

        static void OpenMessage(string key, string from)
        {
            Head("رسالة من " + from);
            ClearScreen();
            var txt = Config.L(key, _ui.Lang());
            B.Label(_screen, txt, 26, TextAnchor.UpperLeft, Color.white,
                Vector2.zero, Vector2.one, new Vector2(16, -16), new Vector2(-16, -16));
            // voice-note button
            B.Btn(_screen, _ui.Lang() == Config.Lang.AR ? "استمع للملاحظة الصوتية" : "Play voice note",
                new Vector2(0, 0), new Vector2(1, 0), new Vector2(20, 70), new Vector2(-20, 130),
                () => AudioDirector.I.PlaySfx("Audio/Voices/contact_nadia.wav", 1f),
                new Color(0.18f, 0.3f, 0.45f), 22);
            BackHome();
        }

        // ------------------------------------------------------------ jobs (employment)
        static void OpenJobs()
        {
            Head("الوظائف");
            ClearScreen();
            var s = SaveSystem.Load();
            // job cards: apply (توظيف) then start work
            JobCard("سائق تاكسي", "Taxi Driver", "taxi", 0, s, 500);
            JobCard("مندوب توصيل", "Delivery Courier", "deliver", 1, s, 400);
            JobCard("سبّاح سباقات", "Street Racer", "race", 2, s, 800);
            JobCard("كافيه الحارة", "Café Attendant", "cafe", 3, s, 300);
            BackHome();
        }

        static void JobCard(string ar, string en, string kind, int bit, SaveData s, int salary)
        {
            int idx = _screen.childCount;
            float y = -10 - idx * 96;
            bool employed = (s.jobsMask & (1 << bit)) != 0;
            string label = (_ui.Lang() == Config.Lang.AR ? ar : en) + "  ·  " + salary + " EGP";
            var row = B.Panel(_screen, "job_" + kind, new Color(0.1f, 0.14f, 0.12f),
                new Vector2(0, 1), new Vector2(1, 1),
                new Vector2(8, y - 86), new Vector2(-8, y));
            B.Label(row, label, 22, TextAnchor.UpperLeft, Color.white,
                Vector2.zero, Vector2.one, new Vector2(14, -10), new Vector2(-150, -40));
            B.Label(row, employed ? "موظف — متسجّل" : "مش متسجّل",
                19, TextAnchor.LowerLeft, employed ? new Color(0.5f, 1f, 0.6f) : new Color(1f, 0.7f, 0.5f),
                Vector2.zero, Vector2.one, new Vector2(14, 10), new Vector2(-150, 40));
            if (!employed)
            {
                B.Btn(row, "وظّفني", new Vector2(1, 0), new Vector2(1, 1),
                    new Vector2(-140, 8), new Vector2(-10, -8), () =>
                    {
                        s.jobsMask |= 1 << bit;
                        SaveSystem.Save(s);
                        Player.I.AddMoney(salary);
                        AudioDirector.I.PlaySfx("Audio/UI/cash.wav");
                        _ui.Toast("اتوظفت! +" + salary + " EGP");
                        OpenJobs();
                    }, new Color(0.2f, 0.5f, 0.3f), 22);
            }
            else
            {
                B.Btn(row, "اشتغل", new Vector2(1, 0), new Vector2(1, 1),
                    new Vector2(-140, 8), new Vector2(-10, -8), () =>
                    {
                        Missions.I.StartSideJob(kind);
                        _ui.ShowHud();
                    }, new Color(0.25f, 0.35f, 0.55f), 22);
            }
        }

        // ------------------------------------------------------------ radio
        static void OpenRadio()
        {
            Head("الإذاعة");
            ClearScreen();
            Station("إذاعة شعبية — شعبية/طرش", "Radio Shaabi", "Audio/Radio/radio_shaabi.wav");
            Station("إذاعة النيل — بوب مصري", "Nile FM — Pop", "Audio/Radio/radio_pop.wav");
            Station("إذاعة الطرب — مقامات", "Radio Maqam", "Audio/Radio/radio_maqam.wav");
            Station("ثيم القائمة", "Menu Theme", "Audio/Radio/menu_theme.wav");
            B.Btn(_screen, _ui.Lang() == Config.Lang.AR ? "إيقاف الموسيقى" : "Stop music",
                new Vector2(0, 0), new Vector2(1, 0), new Vector2(20, 70), new Vector2(-20, 130),
                () => AudioDirector.I.MusicStop(), new Color(0.3f, 0.15f, 0.15f), 24);
            BackHome();
        }

        static void Station(string ar, string en, string path)
        {
            int idx = _screen.childCount;
            float y = -10 - idx * 84;
            B.Btn(_screen, (_ui.Lang() == Config.Lang.AR ? ar : en),
                new Vector2(0, 1), new Vector2(1, 1),
                new Vector2(8, y - 74), new Vector2(-8, y), () =>
                {
                    AudioDirector.I.MusicPlay(path);
                    _ui.Toast("الآن بيعزّف: " + ar);
                }, new Color(0.16f, 0.14f, 0.2f), 21);
        }

        // ------------------------------------------------------------ bank
        static bool _salaryToday;
        static void OpenBank()
        {
            Head("بنك الحارة");
            ClearScreen();
            var s = SaveSystem.Load();
            B.Label(_screen, "الرصيد", 24, TextAnchor.MiddleCenter, new Color(1, 1, 1, 0.8f),
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-250, -40), new Vector2(250, 0));
            B.Label(_screen, Player.I.Money + " EGP", 48, TextAnchor.MiddleCenter, new Color(1f, 0.83f, 0.32f),
                new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(-300, -130), new Vector2(300, -50));
            if (s.jobsMask != 0)
            {
                B.Btn(_screen, _salaryToday ? "المرتب اتاخد النهارده" : "استلم مرتب اليوم (وظيفة)",
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                    new Vector2(-230, -60), new Vector2(230, 0), () =>
                    {
                        if (_salaryToday) return;
                        _salaryToday = true;
                        int salary = 300 + CountBits(s.jobsMask) * 250;
                        Player.I.AddMoney(salary);
                        AudioDirector.I.PlaySfx("Audio/UI/cash.wav");
                        _ui.Toast("مرتب +" + salary);
                        OpenBank();
                    }, _salaryToday ? new Color(0.2f, 0.2f, 0.2f) : new Color(0.15f, 0.4f, 0.3f), 24);
            }
            else
            {
                B.Label(_screen, "سجّل وظيفة من تطبيق الوظائف\nعشان تستلم مرتب يومي",
                    24, TextAnchor.MiddleCenter, new Color(1, 1, 1, 0.7f),
                    new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                    new Vector2(-260, -80), new Vector2(260, 40));
            }
            B.Label(_screen, "تحويل لـ «الحارة»: 100 EGP (تبرع)",
                22, TextAnchor.MiddleCenter, new Color(0.8f, 0.85f, 1f),
                new Vector2(0.5f, 0.35f), new Vector2(0.5f, 0.35f),
                new Vector2(-260, -20), new Vector2(260, 30));
            B.Btn(_screen, "تبرّع 100", new Vector2(0.5f, 0.35f), new Vector2(0.5f, 0.35f),
                new Vector2(-110, -90), new Vector2(110, -30), () =>
                {
                    if (Player.I.Spend(100))
                    {
                        AudioDirector.I.PlaySfx("Audio/UI/success.wav");
                        _ui.Toast("الحارة شاكرة ليك");
                    }
                    else _ui.Toast("رصيدك مش كفاية");
                }, new Color(0.3f, 0.25f, 0.4f), 22);
            BackHome();
        }

        static int CountBits(int m) { int n = 0; while (m != 0) { n += m & 1; m >>= 1; } return n; }

        // ------------------------------------------------------------ contacts
        static void OpenContacts()
        {
            Head("جهات الاتصال");
            ClearScreen();
            Contact("بيشمهندس عادل", "adel", "m3_adel");
            Contact("مينا", "mina", "m7_mina");
            Contact("نادية", "nadia", "contact_nadia");
            Contact("شغّال التاكسي", "taxi boss", "job_taxi_boss");
            BackHome();
        }

        static void Contact(string name, string unused, string voice)
        {
            int idx = _screen.childCount;
            float y = -10 - idx * 84;
            B.Btn(_screen, "اتصال: " + name, new Vector2(0, 1), new Vector2(1, 1),
                new Vector2(8, y - 74), new Vector2(-8, y), () =>
                {
                    AudioDirector.I.PlaySfx("Audio/UI/ring.wav", 0.7f);
                    _ui.StartCoroutine(CallVoice(voice));
                }, new Color(0.12f, 0.16f, 0.22f), 24);
        }

        static IEnumerator CallVoice(string voice)
        {
            yield return new WaitForSeconds(1.0f);
            AudioDirector.I.PlaySfx("Audio/Voices/" + voice + ".wav", 1f);
            _ui.Toast("…متصل");
        }

        // ------------------------------------------------------------ news
        static void OpenNews()
        {
            Head("أخبار القاهرة");
            ClearScreen();
            string[] ar =
            {
                "زحمة جديدة على الجسر… والكباري بتدب!",
                "افتتاح معرض صنايعة في خان الخليلي",
                "فريق شبرا يفوز بسباق الحارة",
                "النيل يرتفع مياهه والقوارب في انتظار الزوار",
                "أسعار التاكسي: النصر بينا والزباين كثار",
            };
            string[] en =
            {
                "New traffic jam on the bridge… the bridges are alive!",
                "Craftsmen exhibition opens in Khan Khalili",
                "Shubra team wins the alley race",
                "Nile rises — boats ready for visitors",
                "Taxi prices: victory is ours, plenty of customers",
            };
            var rows = _ui.Lang() == Config.Lang.AR ? ar : en;
            float y = -10;
            foreach (var h in rows)
            {
                B.Label(_screen, "• " + h, 21, TextAnchor.UpperLeft, Color.white,
                    new Vector2(0, 1), new Vector2(1, 1),
                    new Vector2(14, y - 78), new Vector2(-14, y));
                y -= 88;
            }
            BackHome();
        }

        static void BackHome()
        {
            B.Btn(_screen, _ui.Lang() == Config.Lang.AR ? "الرئيسية" : "Home",
                new Vector2(0, 0), new Vector2(1, 0),
                new Vector2(20, 8), new Vector2(-20, 60), BuildHome,
                new Color(0.15f, 0.17f, 0.22f), 22);
        }
    }
}
