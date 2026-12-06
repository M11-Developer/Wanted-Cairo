// WANTED: CAIRO — static game data: districts, missions, dialogue, strings, save model
using System.Collections.Generic;
using UnityEngine;

namespace Wesh
{
    // type: goto | drive | collect | talk | defeat | race | choice | escape
    [System.Serializable] public class Mission
    {
        public string id;
        public string titleAr, titleEn;
        public string[] briefAr, briefEn;      // objective lines
        public string type;
        public string district;
        public Vector3 target;
        public float range = 6f;
        public int count = 1;                  // collect/defeat/race checkpoints
        public float reward = 500f;
        public string requires;                // previous mission id
        public int choice = -1;
        public bool side;
        public string Title(Config.Lang lang) => lang == Config.Lang.AR ? titleAr : titleEn;
        public string[] Brief(Config.Lang lang) => lang == Config.Lang.AR ? briefAr : briefEn;
    }

    [System.Serializable] public class DistrictDef
    {
        public string id;            // shubra|hussen|downtown|nile|zamalek
        public string nameAr, nameEn;
        public Vector2 center;       // world XZ
        public float half = 55f;
        public string atlas;         // Facades/<x>_atlas.png
        public string ambience;      // Audio/Ambience/<x>.wav
        public int buildings;        // how many of the 6 district buildings to place
        public float buildingGap = 26f;
        public DistrictDef(string id, string ar, string en, Vector2 c, string atlas, string amb, int n)
        { this.id = id; nameAr = ar; nameEn = en; center = c; this.atlas = atlas; this.ambience = amb; buildings = n; }
    }

    public static class Config
    {
        public const string GameNameAr = "مطلوب في القاهرة";
        public const string GameNameEn = "WANTED: CAIRO";

        // world layout: a cross of avenues with the Nile on the east side
        public static readonly DistrictDef[] Districts =
        {
            new DistrictDef("shubra",   "شبرا",          "Shubra",     new Vector2(-140, 0),   "shubra",   "street_day", 6),
            new DistrictDef("downtown", "وسط البلد",      "Downtown",   new Vector2(0, 0),      "downtown", "street_day", 6),
            new DistrictDef("hussen",   "الحسين وخان الخليلي", "Hussen & Khan", new Vector2(140, 0), "hussen", "market", 6),
            new DistrictDef("nile",     "نهر النيل",      "The Nile",   new Vector2(0, 140),    "nile",     "nile",       5),
            new DistrictDef("zamalek",  "الزمالك",        "Zamalek",    new Vector2(0, -140),   "zamalek",  "night",      5),
        };

        public static DistrictDef ById(string id)
        {
            foreach (var d in Districts) if (d.id == id) return d;
            return Districts[0];
        }

        // main road lanes for traffic (straight avenues through the cross)
        public static readonly Vector3[] RoadNodes =
        {
            new Vector3(-190, 0, -8), new Vector3(-70, 0, -8), new Vector3(70, 0, -8), new Vector3(190, 0, -8),
            new Vector3(-190, 0, 8),  new Vector3(-70, 0, 8),  new Vector3(70, 0, 8),  new Vector3(190, 0, 8),
            new Vector3(-8, 0, -190), new Vector3(-8, 0, -70), new Vector3(-8, 0, 70),  new Vector3(-8, 0, 190),
            new Vector3(8, 0, -190),  new Vector3(8, 0, -70),  new Vector3(8, 0, 70),   new Vector3(8, 0, 190),
        };

        public const float PlayerStartHealth = 100f;
        public const float PunchDamage = 12f;
        public const float PunchRange = 1.6f;
        public const float VehicleBoost = 26f;   // m/s top speed (arcade)
        public const float DayLengthSeconds = 600f; // 10 min per full day

        // ---------------------------------------------------------------- missions
        public static readonly Mission[] Missions = new Mission[]
        {
            new Mission{ id="m1", titleAr="العودة للحارة", titleEn="Back to the Alley",
                briefAr=new[]{"ارجع لحارة الصنايعة في شبرا", "اتمشى لحد العلامة على الخريطة"},
                briefEn=new[]{"Return to the craftsmen alley in Shubra","Walk to the marker on the map"},
                type="goto", district="shubra", target=new Vector3(-150,0,10), reward=200},
            new Mission{ id="m2", titleAr="ميكروباص الحارة", titleEn="The Alley Minibus",
                briefAr=new[]{"ركب الميكروباص واوصل سليم لوسط البلد — الطريق طويل والزحمة تشيل!"},
                briefEn=new[]{"Hop in the minibus and take Wesh downtown"},
                type="drive", district="shubra", target=new Vector3(0,0,-14), range=10f, requires="m1", reward=400},
            new Mission{ id="m3", titleAr="بيشمهندس عادل", titleEn="Engineer Adel",
                briefAr=new[]{"قابل البيشمهندس عادل عند القهوة", "اسأله عن أوراق الشقة"},
                briefEn=new[]{"Meet Engineer Adel at the café","Ask him about the apartment papers"},
                type="talk", district="downtown", target=new Vector3(14,0,16), requires="m2", reward=500},
            new Mission{ id="m4", titleAr="طرة الشنطة", titleEn="The Bag Drop",
                briefAr=new[]{"اقبل العرض: هات3 شنط من السوق", "خد الشنط وارجع بيها"},
                briefEn=new[]{"Take the deal: fetch 3 bags from the market","Carry them back"},
                type="collect", district="hussen", target=new Vector3(150,0,-12), count=3, requires="m3", reward=700},
            new Mission{ id="m5", titleAr="سباق شبرا", titleEn="Shubra Race",
                briefAr=new[]{"اعترض سباق في شبرا", "اعدي6 محطات بالعربيبة"},
                briefEn=new[]{"Jump into a street race in Shubra","Hit6 checkpoints in the car"},
                type="race", district="shubra", target=new Vector3(-140,0,-30), count=6, requires="m4", reward=1200},
            new Mission{ id="m6", titleAr="المزاد", titleEn="The Auction",
                briefAr=new[]{"اذهب للمزاد في خان الخليلي", "اختر: تقبل الصفقة ولا ترفضها"},
                briefEn=new[]{"Go to the auction in Khan Khalili","Choose: accept the deal or refuse it"},
                type="choice", district="hussen", target=new Vector3(152,0,14), requires="m5", reward=1000},
            new Mission{ id="m7", titleAr="موعد النيل", titleEn="Nile Rendezvous",
                briefAr=new[]{"قابل مينا على المركب في النيل", "اسمع الخطط الجديدة"},
                briefEn=new[]{"Meet Mina at the felucca on the Nile","Hear the new plans"},
                type="goto", district="nile", target=new Vector3(-6,0,132), requires="m6", reward=800},
            new Mission{ id="m8", titleAr="البلطجية", titleEn="The Thugs",
                briefAr=new[]{"اتخلص من3 بلطجية قدام المخزن", "اضربهم باللكمة"},
                briefEn=new[]{"Get rid of3 thugs by the warehouse","Take them down with your fists"},
                type="defeat", district="downtown", target=new Vector3(-18,0,-20), count=3, requires="m7", reward=900},
            new Mission{ id="m9", titleAr="الهروب الكبير", titleEn="The Getaway",
                briefAr=new[]{"اركب العربية واهرب قبل ما يقفلوا عليك", "30 ثانية!"},
                briefEn=new[]{"Get in the car and escape before they close in","30 seconds!"},
                type="escape", district="downtown", target=new Vector3(10,0,-30), range=14f, requires="m8", reward=1500},
            new Mission{ id="m10", titleAr="الميراث", titleEn="The Inheritance",
                briefAr=new[]{"قرر مصير الحارة", "اختيارك هيشكل نهايتها"},
                briefEn=new[]{"Decide the fate of the alley","Your choice shapes its ending"},
                type="choice", district="shubra", target=new Vector3(-152,0,-6), requires="m9", reward=3000},
        };

        // final-choice flags -> ending id: accept deal => ending "deal", refuse => "street"
        public static readonly string[] EndingAr =
        {
            "نهاية الصفقة: اسمك اتنشر في كل مكان… مطلوب في القاهرة. بس الحارة نامت.",      // deal
            "نهاية الشارع: الحارة صحيت على صوتك، والباقي تاريخ.",           // street
            "نهاية الوسط: حاجة في النص… زي كل حاجة في البلد.",               // neutral
        };
        public static readonly string[] EndingEn =
        {
            "Ending: The Deal — Wesh Cairo is now yours… but the alley went quiet.",
            "Ending: The Street — the alley woke up to your voice. The rest is history.",
            "Ending: Middle Ground — something in between… like everything here.",
        };

        // ---------------------------------------------------------------- localization
        public enum Lang { AR, EN }

        static readonly Dictionary<string, string[]> T = new Dictionary<string, string[]>
        {
            {"new_game",     new[]{"لعب جديد","New Game"}},
            {"continue",     new[]{"كمّل","Continue"}},
            {"settings",     new[]{"الإعدادات","Settings"}},
            {"credits",      new[]{"الكريديت","Credits"}},
            {"quit",         new[]{"خروج","Quit"}},
            {"quality",      new[]{"الجودة","Quality"}},
            {"language",     new[]{"اللغة","Language"}},
            {"audio",        new[]{"الصوت","Audio"}},
            {"back",         new[]{"رجوع","Back"}},
            {"save",         new[]{"حفظ","Save"}},
            {"load",         new[]{"تحميل","Load"}},
            {"empty",        new[]{"خانة فاضية","Empty slot"}},
            {"paused",       new[]{"إيقاف مؤقت","Paused"}},
            {"resume",       new[]{"كمّل لعب","Resume"}},
            {"map",          new[]{"الخريطة","Map"}},
            {"phone",        new[]{"التليفون","Phone"}},
            {"photo",        new[]{"وضع التصوير","Photo Mode"}},
            {"to_title",     new[]{"القائمة الرئيسية","Main Menu"}},
            {"controls",     new[]{"التحكم","Controls"}},
            {"dead",         new[]{"اتوفيت","You Died"}},
            {"respawn",      new[]{"ارجع للحارة","Respawn"}},
            {"money",        new[]{"الفلوس","Money"}},
            {"objective",    new[]{"الهدف","Objective"}},
            {"choice_yes",   new[]{"أوافق","Accept"}},
            {"choice_no",    new[]{"أرفض","Refuse"}},
            {"low",          new[]{"واطي","Low"}},
            {"medium",       new[]{"نص","Medium"}},
            {"high",         new[]{"عالي","High"}},
            {"ar",           new[]{"عربي","Arabic"}},
            {"en",           new[]{"إنجليزي","English"}},
            {"taxi_side",    new[]{"شغل تاكسي","Taxi Job"}},
            {"delivery",     new[]{"توصيل طرود","Deliveries"}},
            {"race_side",    new[]{"سباق حر","Street Race"}},
            {"sit_cafe",     new[]{"اقعد في القهوة","Sit at Café"}},
            {"activities",   new[]{"الأنشطة","Activities"}},
            {"msg1",         new[]{"يا زين… البلد اتغيرت من ساعة ما مشيت.","Zeen… the city changed since you left."}},
            {"msg2",         new[]{"الورق جاهز بس محتاج ظهرك.","The papers are ready but they need you there."}},
            {"msg3",         new[]{"متتأخرش على المزاد.","Don't be late for the auction."}},
            {"ending_ar",    new[]{"النهاية","The End"}},
            {"sensitivity",  new[]{"حساسية الكاميرا","Camera Sensitivity"}},
        };

        public static string L(string key, Lang lang)
        {
            if (T.TryGetValue(key, out var arr)) return arr[(int)lang];
            return key;
        }
    }

    // ---------------------------------------------------------------- save model
    [System.Serializable] public class SaveData
    {
        public int version = 1;
        public int qualityTier = -1;      // -1 = auto
        public int lang = 0;              // Config.Lang
        public float musicVol = 0.5f, sfxVol = 0.85f;
        public float camSens = 1f;
        public string district = "shubra";
        public float px, py, pz;
        public float health = 100f;
        public int money = 1500;
        public int completedMask;         // bit i = mission i done
        public int choiceFlags;           // bit0 = m6 accepted deal, bit1 = m10 street ending
        public float timeOfDay = 0.3f;
        public int playSeconds;
        public bool hasData;
        public int jobsMask;             // bit i = employed in phone job i

        public bool Done(string id)
        {
            for (int i = 0; i < Config.Missions.Length; i++)
                if (Config.Missions[i].id == id) return (completedMask & (1 << i)) != 0;
            return false;
        }
        public void MarkDone(string id)
        {
            for (int i = 0; i < Config.Missions.Length; i++)
                if (Config.Missions[i].id == id) { completedMask |= (1 << i); return; }
        }
    }

    public static class SaveSystem
    {
        static SaveData _cache;
        static string Path => System.IO.Path.Combine(Application.persistentDataPath, "wesh_save.json");

        public static SaveData Load()
        {
            if (_cache != null) return _cache;
            try
            {
                if (System.IO.File.Exists(Path))
                {
                    _cache = JsonUtility.FromJson<SaveData>(System.IO.File.ReadAllText(Path));
                    if (_cache != null) return _cache;
                }
            }
            catch (System.Exception e) { Debug.LogWarning("save load: " + e.Message); }
            _cache = new SaveData();
            return _cache;
        }

        public static void Save(SaveData d)
        {
            d.hasData = true;
            _cache = d;
            try { System.IO.File.WriteAllText(Path, JsonUtility.ToJson(d, true)); }
            catch (System.Exception e) { Debug.LogWarning("save write: " + e.Message); }
        }

        public static void SavePlayerState()
        {
            var d = Load();
            var p = Player.I;
            if (p != null)
            {
                d.px = p.transform.position.x; d.py = p.transform.position.y; d.pz = p.transform.position.z;
                d.health = p.Health;
            }
            d.district = Game.I != null ? Game.I.District : d.district;
            Save(d);
        }

        public static void ResetCache() => _cache = null;
    }
}
