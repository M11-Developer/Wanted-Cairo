// WANTED: CAIRO — world: static city, vehicles, traffic, NPCs, day/night, activities
using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Wesh
{
    public class World : MonoBehaviour
    {
        public static World I;
        public readonly List<Vehicle> Vehicles = new List<Vehicle>();
        public readonly List<NPC> Npcs = new List<NPC>();
        public readonly List<Transform> Checkpoints = new List<Transform>();
        public Light Sun;
        public float TimeOfDay = 0.32f;       // 0..1 (0.25 = morning)
        Transform _root;
        Material _roadMat, _sideMat, _waterMat;
        // secondary animation registry (laundry, awnings, trees — phase-offset sway)
        readonly List<Transform> _swayT = new List<Transform>();
        readonly List<Vector3> _swayE = new List<Vector3>();
        readonly List<float> _swayP = new List<float>();
        readonly List<float> _swayA = new List<float>();
        // stall spots (x,y,z,yaw) recorded by BuildStreetLife for pack dressing
        readonly List<Vector4> _stalls = new List<Vector4>();

        void Sway(Transform t, float amp, float phase)
        {
            if (t == null) return;
            _swayT.Add(t);
            _swayE.Add(t.localEulerAngles);
            _swayP.Add(phase);
            _swayA.Add(amp);
        }

        void Awake()
        {
            I = this;
            Debug.Log("[BOOT] World.Awake enter");
            _root = new GameObject("City").transform;
            TimeOfDay = SaveSystem.Load().timeOfDay;
            BuildGround();
            Debug.Log("[BOOT] stage: ground");
            BuildDistricts();
            Debug.Log("[BOOT] stage: districts");
            BuildProps();
            Debug.Log("[BOOT] stage: props");
            BuildStreetLife();
            Debug.Log("[BOOT] stage: streetlife");
            BuildPackProps();
            Debug.Log("[BOOT] stage: packs");
            BuildNile();
            Debug.Log("[BOOT] stage: nile");
            SpawnTraffic();
            Debug.Log("[BOOT] stage: traffic");
            SpawnNPCs();
            Debug.Log("[BOOT] stage: npcs");
            SpawnParked();
            Debug.Log("[BOOT] stage: parked");
            SetupSun();
            Debug.Log("[BOOT] stage: sun");
            Debug.Log("[BOOT] World city built, setting ambience");
            AudioDirector.I.SetAmbience(Config.ById(Game.I.District).ambience);
            Debug.Log("[BOOT] World.Awake done");
        }

        // ------------------------------------------------------------- construction
        void BuildGround()
        {
            _roadMat = Mats.Get("road", "Roads/road_asphalt.png", Color.white, false, 0.08f);
            _sideMat = Mats.Get("side", "Roads/road_sidewalk.png", Color.white, false, 0.1f);
            _waterMat = Mats.Get("water", "Nature/water_ripple.png", new Color(0.55f, 0.8f, 0.9f), false, 0.55f, 0.05f);

            // base dirt/asphalt plane
            var basep = GameObject.CreatePrimitive(PrimitiveType.Plane);
            basep.name = "BaseGround";
            basep.transform.SetParent(_root); basep.transform.localScale = new Vector3(60, 1, 60);
            basep.GetComponent<Renderer>().sharedMaterial = Mats.Get("base", "Nature/ground_sand.png", new Color(0.95f, 0.92f, 0.86f), false, 0.1f);

            // cross avenues: horizontal (E-W) + vertical (N-S)
            MakeRoad(new Vector3(0, 0.02f, 0), new Vector3(480, 1, 26), _roadMat);
            MakeRoad(new Vector3(0, 0.02f, 0), new Vector3(26, 1, 480), _roadMat);
            // sidewalks flanking
            MakeRoad(new Vector3(0, 0.05f, 16), new Vector3(480, 1, 7), _sideMat);
            MakeRoad(new Vector3(0, 0.05f, -16), new Vector3(480, 1, 7), _sideMat);
            MakeRoad(new Vector3(16, 0.05f, 0), new Vector3(7, 1, 480), _sideMat);
            MakeRoad(new Vector3(-16, 0.05f, 0), new Vector3(7, 1, 480), _sideMat);
            // lane dashes via small quads
            var dashMat = Mats.Get("dash", "Roads/road_crosswalk.png", Color.white, false, 0.1f);
            for (float x = -220; x < 220; x += 12)
                MakeRoad(new Vector3(x, 0.04f, 0), new Vector3(5, 1, 0.7f), dashMat);
            for (float z = -220; z < 220; z += 12)
                MakeRoad(new Vector3(0, 0.04f, z), new Vector3(0.7f, 1, 5), dashMat);
        }

        void MakeRoad(Vector3 pos, Vector3 scale, Material mat)
        {
            var p = GameObject.CreatePrimitive(PrimitiveType.Quad);
            p.name = "Road";
            p.transform.SetParent(_root);
            p.transform.position = pos;
            p.transform.rotation = Quaternion.Euler(90, 0, 0);
            p.transform.localScale = scale;
            Object.Destroy(p.GetComponent<Collider>());
            p.GetComponent<Renderer>().sharedMaterial = mat;
        }

        void BuildDistricts()
        {
            string[] kinds = { "taxi", "microbus", "sedan", "pickup", "van" };
            int vk = 0;
            foreach (var d in Config.Districts)
            {
                var fbx = Assets.Prefab("Models/Buildings/" + d.id);
                if (fbx == null) continue;
                var go = Object.Instantiate(fbx, new Vector3(d.center.x, 0, d.center.y), Quaternion.identity, _root);
                go.name = "District_" + d.id;
                var atlas = "Facades/" + d.atlas + "_atlas.png";
                var mats = new Material[3];
                mats[0] = Mats.Get("FACADE_" + d.id, atlas, Color.white, false, 0.15f);
                mats[1] = Mats.Get("PROP_atlas", "Props/props_atlas.png", Color.white, false, 0.2f);
                mats[2] = Mats.Get("SIGNS_atlas", "Signs/signs_atlas.png", Color.white, false, 0.3f);
                int bi = 0;
                foreach (Transform b in go.transform)
                {
                    if (b.GetComponent<Renderer>() == null) continue;
                    // ring layout facing the centre
                    float ang = (bi / 6f) * Mathf.PI * 2f + 0.4f;
                    float r = d.half * 0.8f;
                    b.position = new Vector3(d.center.x + Mathf.Cos(ang) * r, 0, d.center.y + Mathf.Sin(ang) * r);
                    var toC = d.center - new Vector2(b.position.x, b.position.z);
                    b.rotation = Quaternion.LookRotation(new Vector3(-toC.x, 0, -toC.y), Vector3.up);
                    ApplyMats(b.gameObject, mats);
                    bi++;
                    if (bi >= d.buildings) break;
                }
                // district fast-travel trigger pad
                var pad = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                pad.name = "Pad_" + d.id;
                pad.transform.SetParent(_root);
                pad.transform.position = new Vector3(d.center.x, 0.06f, d.center.y + d.half * 0.45f);
                pad.transform.localScale = new Vector3(3f, 0.03f, 3f);
                var pr = pad.GetComponent<Renderer>();
                pr.sharedMaterial = Mats.Get("pad", null, new Color(0.2f, 0.8f, 0.5f, 0.6f), true);
                Object.Destroy(pad.GetComponent<Collider>());
                _pads[d.id] = pad.transform;
                vk++;
            }
        }

        readonly Dictionary<string, Transform> _pads = new Dictionary<string, Transform>();
        public Transform Pad(string district) => _pads.TryGetValue(district, out var t) ? t : null;

        void ApplyMats(GameObject go, Material[] mats)
        {
            foreach (var r in go.GetComponentsInChildren<Renderer>())
            {
                var shared = r.sharedMaterials;
                for (int i = 0; i < shared.Length; i++)
                {
                    var n = shared[i] != null ? shared[i].name.Split('.')[0] : "";
                    if (n == "FACADE") shared[i] = mats[0];
                    else if (n == "PROP") shared[i] = mats[1];
                    else if (n == "SIGNS") shared[i] = mats[2];
                }
                r.sharedMaterials = shared;
            }
        }

        void BuildProps()
        {
            var fbx = Assets.Prefab("Models/Props/props");
            if (fbx == null) return;
            var go = Object.Instantiate(fbx, Vector3.zero, Quaternion.identity, _root);
            go.name = "Props";
            var sharedProp = Mats.Get("PROP_atlas", "Props/props_atlas.png", Color.white, false, 0.2f);
            var sharedSign = Mats.Get("SIGNS_atlas", "Signs/signs_atlas.png", Color.white, false, 0.3f);
            var sharedFacade = Mats.Get("FACADE_downtown", "Facades/downtown_atlas.png", Color.white, false, 0.15f);
            foreach (var r in go.GetComponentsInChildren<Renderer>())
            {
                var sm = r.sharedMaterials;
                for (int i = 0; i < sm.Length; i++)
                {
                    var n = sm[i] != null ? sm[i].name.Split('.')[0] : "";
                    if (n.StartsWith("PROP")) sm[i] = sharedProp;
                    else if (n.StartsWith("SIGNS")) sm[i] = sharedSign;
                    else if (n.StartsWith("FACADE")) sm[i] = sharedFacade;
                }
                r.sharedMaterials = sm;
            }
            // scatter helper: take named children copies
            Transform Find(string n)
            {
                foreach (Transform t in go.transform) if (t.name.Split('.')[0] == n) return t;
                return null;
            }
            void Place(string n, Vector3 pos, float yaw, bool hideOriginal = false)
            {
                var src = Find(n);
                if (src == null) return;
                // NB: library nodes carry authoring rotations (the cart is stored at
                // -90 X). Instantiate(..., rotation) would CLOBBER that tilt and show
                // the prop lying on its side — compose yaw ON TOP of the authored
                // rotation instead.
                var c = Object.Instantiate(src, _root);
                c.name = n;
                c.transform.position = pos;
                c.transform.rotation = Quaternion.Euler(0, yaw, 0) * src.rotation;
            }
            // lamps + life along both avenues and every district
            foreach (var d in Config.Districts)
            {
                for (int i = -2; i <= 2; i++)
                {
                    Place("lamp", new Vector3(d.center.x + i * 14f, 0, d.center.y + 17.5f), 0);
                    Place("lamp", new Vector3(d.center.x + 17.5f, 0, d.center.y + i * 14f), -90);
                }
                Place("stall", new Vector3(d.center.x - 14f, 0, d.center.y - 15f), 90);
                Place("cart", new Vector3(d.center.x + 12f, 0, d.center.y - 16f), 40);
                Place("bench", new Vector3(d.center.x - 10f, 0, d.center.y + 15.5f), 180);
                Place("trash", new Vector3(d.center.x + 6f, 0, d.center.y + 16.5f), 0);
            }
            Place("palm", new Vector3(-30, 0, 20), 20);
            Place("palm", new Vector3(30, 0, -22), 200);
            Place("palm", new Vector3(-30, 0, -22), 120);
            Place("palm", new Vector3(34, 0, 24), 300);
            Place("stall", new Vector3(146, 0, -16), -90);   // market row in hussen
            Place("stall", new Vector3(152, 0, -8), -90);
            Place("stall", new Vector3(146, 0, 4), -90);
            Place("crate", new Vector3(154, 0, -14), 15);
            Place("sack", new Vector3(155, 0, -11), 0);
            Place("awning", new Vector3(-146, 0, 6), 90);
            // hide the library copy far away
            go.transform.position = new Vector3(0, -400, 0);
        }

        // ------------------------------------------------------------- street life
        void BuildStreetLife()
        {
            var wood = Mats.Get("wood", "Extra/wood_planks.png", new Color(1f, 0.92f, 0.8f), false, 0.3f);
            var awnA = Mats.Get("awnA", "Extra/awning_fabric.png", Color.white, false, 0.35f);
            var awnB = Mats.Get("awnB", "Extra/awning_fabric.png", new Color(0.55f, 0.9f, 0.8f), false, 0.35f);
            var rust = Mats.Get("rust", "Extra/metal_rust.png", Color.white, false, 0.35f, 0.35f);
            var plaster = Mats.Get("plast", "Extra/wall_plaster.png", Color.white, false, 0.25f);
            var leaf = Mats.Get("leaf", null, new Color(0.26f, 0.5f, 0.22f));
            var leaf2 = Mats.Get("leaf2", null, new Color(0.4f, 0.58f, 0.25f));
            var trunkM = Mats.Get("trunkM", "Extra/wood_planks.png", new Color(0.62f, 0.48f, 0.34f), false, 0.25f);
            var lampHead = Mats.Get("lampHead", null, new Color(1f, 0.93f, 0.7f), false, 0.4f, 0f, new Color(1f, 0.88f, 0.55f));
            var white = Mats.Get("poleW", null, new Color(0.92f, 0.92f, 0.9f));
            var shutterM = Mats.Get("shutterM", "Extra/shutter.png", Color.white, false, 0.45f, 0.3f);
            var signM = Mats.Get("signM", "Extra/signboard.png", Color.white, false, 0.3f);
            var posterA = Mats.Get("posterA", "Extra/poster_pharmacy.png", Color.white, false, 0.3f);
            var posterB = Mats.Get("posterB", "Extra/poster_cinema.png", Color.white, false, 0.3f);
            var cloth = new[] {
                Mats.Get("cloth0", null, new Color(0.9f, 0.3f, 0.28f)),
                Mats.Get("cloth1", null, new Color(0.3f, 0.7f, 0.65f)),
                Mats.Get("cloth2", null, new Color(0.95f, 0.8f, 0.3f)),
                Mats.Get("cloth3", null, new Color(0.95f, 0.95f, 0.95f)),
                Mats.Get("cloth4", null, new Color(0.55f, 0.45f, 0.8f)),
            };

            GameObject Box(string n, Vector3 pos, Vector3 scale, Quaternion rot, Material m, bool col = true)
            {
                var b = GameObject.CreatePrimitive(PrimitiveType.Cube);
                b.name = n; b.transform.SetParent(_root);
                b.transform.position = pos; b.transform.rotation = rot;
                b.transform.localScale = scale;
                if (!col) Object.Destroy(b.GetComponent<Collider>());
                b.GetComponent<Renderer>().sharedMaterial = m;
                return b;
            }
            GameObject Cyl(string n, Vector3 pos, Vector3 scale, Quaternion rot, Material m, bool col = true)
            {
                var c = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                c.name = n; c.transform.SetParent(_root);
                c.transform.position = pos; c.transform.rotation = rot;
                c.transform.localScale = scale;
                if (!col) Object.Destroy(c.GetComponent<Collider>());
                c.GetComponent<Renderer>().sharedMaterial = m;
                return c;
            }
            GameObject Ball(string n, Vector3 pos, float r, Material m)
            {
                var s = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                s.name = n; s.transform.SetParent(_root);
                s.transform.position = pos; s.transform.localScale = Vector3.one * r;
                s.GetComponent<Renderer>().sharedMaterial = m;
                return s;
            }

            void Stall(Vector3 o, float yaw, Material awn)
            {
                _stalls.Add(new Vector4(o.x, o.y, o.z, yaw));
                var rot = Quaternion.Euler(0, yaw, 0);
                var fwd = rot * Vector3.forward;
                var right = rot * Vector3.right;
                // 4 posts + counter + back wall (some stalls are shuttered)
                for (int i = -1; i <= 1; i += 2)
                    for (int j = -1; j <= 1; j += 2)
                        Cyl("StallPost", o + right * (i * 1.3f) + fwd * (j * 0.7f) + Vector3.up * 1.1f,
                            new Vector3(0.09f, 2.2f, 0.09f), Quaternion.identity, wood, false);
                Box("StallCounter", o + Vector3.up * 0.5f, new Vector3(2.7f, 0.9f, 1.4f), rot, wood);
                Box("StallBack", o - fwd * 0.75f + Vector3.up * 1.1f, new Vector3(2.7f, 2.2f, 0.08f), rot,
                    Random.value < 0.35f ? shutterM : plaster, false);
                // striped canopy, slightly tilted toward the street — flutters in the wind
                var can = Box("StallCanopy", o + Vector3.up * 2.35f + fwd * 0.25f, new Vector3(3.1f, 0.06f, 2.1f),
                    Quaternion.Euler(6f, yaw, 0), awn, false);
                Sway(can.transform, 1.6f, Random.Range(0f, 6.28f));
                // painted sign board above the canopy (faces the street)
                Box("StallSign", o + fwd * 1.3f + Vector3.up * 2.9f, new Vector3(2.35f, 0.6f, 0.07f), rot, signM, false);
                // goods on the counter
                var goods = new[] { cloth[0], cloth[2], leaf2 };
                for (int g = 0; g < 3; g++)
                    Box("Goods", o + right * ((g - 1) * 0.75f) + fwd * 0.15f + Vector3.up * 1.05f,
                        new Vector3(0.5f, 0.35f, 0.5f), rot, goods[g], false);
                // crates + barrel beside the stall
                Box("Crate", o + right * 1.85f + Vector3.up * 0.3f, Vector3.one * 0.6f, rot, wood);
                Box("Crate", o + right * 1.85f + fwd * 0.65f + Vector3.up * 0.25f, Vector3.one * 0.5f,
                    Quaternion.Euler(0, yaw + 25f, 0), wood);
                Cyl("Barrel", o - right * 1.8f + Vector3.up * 0.45f, new Vector3(0.55f, 0.9f, 0.55f), Quaternion.identity, rust);
            }

            void Tree(Vector3 o, float r)
            {
                Cyl("TreeTrunk", o + Vector3.up * 1.6f, new Vector3(0.32f, 3.2f, 0.32f), Quaternion.identity, trunkM);
                Ball("TreeLeaf", o + Vector3.up * 3.7f, r, leaf);
                Ball("TreeLeaf", o + new Vector3(r * 0.55f, 3.3f, r * 0.3f), r * 0.7f, leaf2);
                Ball("TreeLeaf", o + new Vector3(-r * 0.5f, 3.35f, -r * 0.35f), r * 0.65f, leaf);
            }

            void Laundry(Vector3 o, float yaw)
            {
                var rot = Quaternion.Euler(0, yaw, 0);
                var right = rot * Vector3.right;
                Cyl("LaundryPole", o - right * 3f + Vector3.up * 1.6f, new Vector3(0.1f, 3.2f, 0.1f), Quaternion.identity, white, false);
                Cyl("LaundryPole", o + right * 3f + Vector3.up * 1.6f, new Vector3(0.1f, 3.2f, 0.1f), Quaternion.identity, white, false);
                Box("LaundryLine", o + Vector3.up * 3.05f, new Vector3(6f, 0.03f, 0.03f), rot, white, false);
                for (int i = 0; i < 5; i++)
                {
                    var p = o + right * ((i - 2) * 1.1f) + Vector3.up * 2.55f;
                    var clothGo = Box("LaundryCloth", p, new Vector3(0.75f, 0.95f, 0.03f),
                        Quaternion.Euler(0, yaw, (i % 2 == 0 ? 3f : -3f)), cloth[i % cloth.Length], false);
                    Sway(clothGo.transform, 4.5f, Random.Range(0f, 6.28f));
                }
            }

            // market stalls + trees + laundry inside every district
            foreach (var d in Config.Districts)
            {
                var c = new Vector3(d.center.x, 0, d.center.y);
                Stall(c + new Vector3(-d.half * 0.45f, 0, d.half * 0.35f), 90, awnA);
                Stall(c + new Vector3(-d.half * 0.45f, 0, d.half * 0.05f), 90, awnB);
                Stall(c + new Vector3(d.half * 0.35f, 0, -d.half * 0.45f), 0, awnA);
                Tree(c + new Vector3(d.half * 0.5f, 0, d.half * 0.5f), 1.7f);
                Tree(c + new Vector3(-d.half * 0.55f, 0, -d.half * 0.5f), 1.5f);
                Tree(c + new Vector3(d.half * 0.55f, 0, -d.half * 0.3f), 1.4f);
                Laundry(c + new Vector3(d.half * 0.2f, 0, d.half * 0.55f), Random.Range(0, 360));
                Laundry(c + new Vector3(-d.half * 0.3f, 0, -d.half * 0.55f), Random.Range(0, 360));
            }

            // leafy trees + lamps along both main avenues
            for (float t = -190; t <= 190; t += 38)
            {
                Tree(new Vector3(t, 0, 19f), 1.6f);
                Tree(new Vector3(t, 0, -19f), 1.5f);
                Tree(new Vector3(19f, 0, t), 1.6f);
                Tree(new Vector3(-19f, 0, t), 1.5f);

                foreach (var lz in new[] { 13f, -13f })
                {
                    Cyl("LampPole", new Vector3(t, 0, lz) + Vector3.up * 2.6f, new Vector3(0.14f, 5.2f, 0.14f), Quaternion.identity, white);
                    Box("LampHead", new Vector3(t, 0, lz) + Vector3.up * 5.3f, new Vector3(0.7f, 0.25f, 0.45f), Quaternion.identity, lampHead, false);
                    // street poster on every other pole
                    if (((int)(t / 38) + (lz > 0 ? 0 : 1)) % 2 == 0)
                        Box("Poster", new Vector3(t + 0.5f, 0, lz) + Vector3.up * 2.15f, new Vector3(0.62f, 0.92f, 0.05f),
                            Quaternion.identity, lz > 0 ? posterA : posterB, false);
                }
                foreach (var lx in new[] { 13f, -13f })
                {
                    Cyl("LampPole", new Vector3(lx, 0, t) + Vector3.up * 2.6f, new Vector3(0.14f, 5.2f, 0.14f), Quaternion.identity, white);
                    Box("LampHead", new Vector3(lx, 0, t) + Vector3.up * 5.3f, new Vector3(0.45f, 0.25f, 0.7f), Quaternion.identity, lampHead, false);
                    if (((int)(t / 38) + (lx > 0 ? 1 : 0)) % 2 == 0)
                        Box("Poster", new Vector3(lx, 0, t + 0.5f) + Vector3.up * 2.15f, new Vector3(0.05f, 0.92f, 0.62f),
                            Quaternion.identity, lx > 0 ? posterB : posterA, false);
                }
            }

            // riverside palms + benches (nile band is z > 210)
            for (int i = -4; i <= 4; i++)
            {
                Tree(new Vector3(i * 24f, 0, 206f), 1.8f);
                Box("Bench", new Vector3(i * 24f + 8f, 0, 208f), new Vector3(2.2f, 0.5f, 0.6f), Quaternion.identity, wood);
            }
        }

        // ------------------------------------------------------- Creative Trio pack props
        // Source: creativetrio.art (Katsukagi) free model packs, mirrored on github.com/gendosplace/3dviewer.
        // Free to use & modify (site terms: free downloads, Patreon = early access only).
        // Imported as-is, re-materialised with the pack palette, scattered & modified by M-Eleven.
        void BuildPackProps()
        {
            var ct = Mats.Get("packCT", "Models/Packs/CT_Pallete", Color.white, false, 0.35f);
            var ek = Mats.Get("packEK", "Models/Packs/EK_Pallete", Color.white, false, 0.35f);

            bool ClearOfDistricts(Vector3 p)
            {
                foreach (var d in Config.Districts)
                {
                    float dx = p.x - d.center.x, dz = p.z - d.center.y;
                    float r = d.half + 8f;
                    if (dx * dx + dz * dz < r * r) return false;
                }
                return true;
            }
            Vector3 DistrictSpot()
            {
                var d = Config.Districts[Random.Range(0, Config.Districts.Length)];
                float ang = Random.Range(0f, 6.283f);
                float rr = Random.Range(d.half * 0.55f, d.half * 0.78f);
                return new Vector3(d.center.x + Mathf.Cos(ang) * rr, 0, d.center.y + Mathf.Sin(ang) * rr);
            }
            Vector3 AvenueSpot()
            {
                for (int i = 0; i < 12; i++)
                {
                    bool horiz = Random.value < 0.5f;
                    float side = Random.value < 0.5f ? Random.Range(22f, 32f) : Random.Range(-32f, -22f);
                    float t = Random.Range(-205f, 205f);
                    var p = horiz ? new Vector3(t, 0, side) : new Vector3(side, 0, t);
                    if (ClearOfDistricts(p)) return p;
                }
                return DistrictSpot();
            }
            Vector3 NileSpot() => new Vector3(Random.Range(-210f, 210f), 0, Random.Range(194f, 216f));

            void Scatter(string path, Material mat, int count, float mul, float maxDim, System.Func<Vector3> next, bool sway)
            {
                var root = Assets.Prefab(path);
                if (root == null) return;
                var srcs = root.GetComponentsInChildren<MeshRenderer>(true);
                if (srcs.Length == 0)
                {
                    Debug.LogError("[WANTED] pack has no renderers: " + path);
                    return;
                }
                int placed = 0, guard = 0;
                while (placed < count && guard++ < count * 10)
                {
                    var src = srcs[Random.Range(0, srcs.Length)];
                    var bs = src.bounds.size;                       // raw asset bounds (axis-agnostic filter)
                    if (bs.x > maxDim || bs.y > maxDim || bs.z > maxDim) continue;
                    if (bs.x < 0.12f && bs.y < 0.12f && bs.z < 0.12f) continue;
                    var go = Object.Instantiate(src.gameObject, _root);
                    var pos = next();
                    go.transform.position = pos;
                    go.transform.rotation = Quaternion.Euler(0, Random.Range(0f, 360f), 0);
                    go.transform.localScale = Vector3.one * (mul * Random.Range(0.85f, 1.2f));
                    foreach (var r in go.GetComponentsInChildren<Renderer>()) r.sharedMaterial = mat;
                    // ground it: lift so the world-space bounds sit on pos.y
                    Bounds bb = default; bool first = true;
                    foreach (var r in go.GetComponentsInChildren<Renderer>())
                    {
                        if (first) { bb = r.bounds; first = false; }
                        else bb.Encapsulate(r.bounds);
                    }
                    if (!first) go.transform.position += Vector3.up * (pos.y - bb.min.y);
                    if (sway) Sway(go.transform, Random.Range(0.5f, 1.3f), Random.Range(0f, 6.28f));
                    placed++;
                }
            }

            // stylized trees (CT palette) — avenues, districts, riverbank
            Scatter("Models/Packs/trees_01", ct, 30, 1f, 14f, AvenueSpot, true);
            Scatter("Models/Packs/trees_01", ct, 14, 1f, 14f, NileSpot, true);
            Scatter("Models/Packs/trees_01", ct, 12, 1f, 14f, DistrictSpot, true);
            // normalized-to-1m small trees → scale up
            Scatter("Models/Packs/trees_02", ct, 26, 5.5f, 3f, AvenueSpot, true);
            Scatter("Models/Packs/trees_02", ct, 14, 5.5f, 3f, DistrictSpot, true);
            // street furniture: benches, bins, hydrants, signage (skip the giant wire object)
            Scatter("Models/Packs/urban_props", ct, 46, 1f, 30f, AvenueSpot, false);
            Scatter("Models/Packs/urban_props", ct, 34, 1f, 30f, DistrictSpot, false);
            // bushes / plants
            Scatter("Models/Packs/plants_01", ct, 26, 1f, 11f, DistrictSpot, true);
            Scatter("Models/Packs/plants_01", ct, 16, 1f, 11f, NileSpot, true);
            // café sets near stalls
            Scatter("Models/Packs/tables_chairs", ek, 16, 1f, 12f, DistrictSpot, false);
            Scatter("Models/Packs/tables_chairs", ek, 8, 1f, 12f, AvenueSpot, false);
            // food displays beside market stalls
            for (int i = 0; i < _stalls.Count; i++)
            {
                var s = _stalls[i];
                var rot = Quaternion.Euler(0, s.w, 0);
                var right = rot * Vector3.right;
                var o = new Vector3(s.x, s.y, s.z) + right * Random.Range(2.4f, 3.2f) * (i % 2 == 0 ? 1f : -1f);
                var root = Assets.Prefab("Models/Packs/food");
                if (root == null) break;
                var srcs = root.GetComponentsInChildren<MeshRenderer>(true);
                if (srcs.Length == 0) break;
                var src = srcs[Random.Range(0, srcs.Length)];
                var go = Object.Instantiate(src.gameObject, _root);
                go.transform.position = o;
                go.transform.rotation = Quaternion.Euler(0, Random.Range(0f, 360f), 0);
                go.transform.localScale = Vector3.one * Random.Range(0.55f, 0.85f);
                foreach (var r in go.GetComponentsInChildren<Renderer>()) r.sharedMaterial = ct;
                Bounds bb = default; bool first = true;
                foreach (var r in go.GetComponentsInChildren<Renderer>())
                {
                    if (first) { bb = r.bounds; first = false; }
                    else bb.Encapsulate(r.bounds);
                }
                if (!first) go.transform.position += Vector3.up * (o.y - bb.min.y);
            }
        }

        void BuildNile()
        {
            // north water band + bridge on the N-S avenue
            var water = GameObject.CreatePrimitive(PrimitiveType.Quad);
            water.name = "Nile";
            water.transform.SetParent(_root);
            water.transform.position = new Vector3(0, 0.01f, 225);
            water.transform.rotation = Quaternion.Euler(90, 0, 0);
            water.transform.localScale = new Vector3(520, 1, 70);
            Object.Destroy(water.GetComponent<Collider>());
            water.GetComponent<Renderer>().sharedMaterial = _waterMat;

            var bridge = Assets.Prefab("Models/World/bridge");
            if (bridge != null)
            {
                var b = Object.Instantiate(bridge, new Vector3(0, 0, 225), Quaternion.Euler(0, 90, 0), _root);
                b.name = "Bridge";
                var bm = Mats.Get("PROP_atlas", "Props/props_atlas.png", Color.white);
                var fm = Mats.Get("FACADE_nile", "Facades/nile_atlas.png", Color.white);
                foreach (var r in b.GetComponentsInChildren<Renderer>())
                {
                    var sm = r.sharedMaterials;
                    for (int i = 0; i < sm.Length; i++)
                    {
                        var n = sm[i] != null ? sm[i].name.Split('.')[0] : "";
                        if (n.StartsWith("PROP")) sm[i] = bm; else if (n.StartsWith("FACADE")) sm[i] = fm;
                    }
                    r.sharedMaterials = sm;
                }
            }
            var boat = Assets.Prefab("Models/World/boat");
            if (boat != null)
            {
                var bo = Object.Instantiate(boat, new Vector3(55, 0, 222), Quaternion.Euler(0, -30, 0), _root);
                bo.name = "Boat";
                foreach (var r in bo.GetComponentsInChildren<Renderer>())
                    r.sharedMaterial = Mats.Get("PROP_atlas", "Props/props_atlas.png", Color.white);
            }
        }

        // ------------------------------------------------------------- spawns
        public Vehicle SpawnVehicle(string kind, Vector3 pos, float yaw, bool traffic = false)
        {
            var fbx = Assets.Prefab("Models/Vehicles/" + kind);
            if (fbx == null) return null;
            var go = Object.Instantiate(fbx, pos, Quaternion.Euler(0, yaw, 0), _root);
            go.name = "V_" + kind;
            var v = go.AddComponent<Vehicle>();
            v.Kind = kind; v.Traffic = traffic;
            var tint = kind == "taxi" ? new Color(0.95f, 0.75f, 0.06f)
                     : kind == "sedan" ? new Color(0.75f, 0.16f, 0.14f)
                     : kind == "pickup" ? new Color(0.25f, 0.4f, 0.55f)
                     : kind == "van" ? new Color(0.86f, 0.86f, 0.83f)
                     : Color.white;
            v.SetupMaterials(tint);
            Vehicles.Add(v);
            return v;
        }

        void SpawnTraffic()
        {
            // loop traffic on the two avenues
            for (int i = 0; i < 14; i++)
            {
                bool horiz = i % 2 == 0;
                float lane = (i % 4 < 2) ? -6f : 6f;
                float t = -190f + (i * 31f) % 380f;
                Vector3 pos = horiz ? new Vector3(t, 0, lane) : new Vector3(lane, 0, t);
                float yaw = horiz ? (lane < 0 ? 90 : -90) : (lane < 0 ? 0 : 180);
                var kinds = new[] { "taxi", "microbus", "sedan", "van", "pickup" };
                var v = SpawnVehicle(kinds[i % kinds.Length], pos, yaw, true);
                if (v != null) v.InitTraffic(horiz, lane);
            }
        }

        void SpawnParked()
        {
            SpawnVehicle("taxi", new Vector3(24, 0, -30), 90);
            SpawnVehicle("microbus", new Vector3(-148, 0, -18), 0);
            SpawnVehicle("sedan", new Vector3(150, 0, 22), -90);
            SpawnVehicle("pickup", new Vector3(30, 0, 150), 180);
            SpawnVehicle("van", new Vector3(-24, 0, -150), 0);
            SpawnVehicle("taxi", new Vector3(-160, 0, 24), 90);
            // rows along the avenues (curbside, lane ±10.5)
            SpawnVehicle("sedan", new Vector3(-70, 0, -10.5f), 90);
            SpawnVehicle("taxi", new Vector3(-40, 0, 10.5f), -90);
            SpawnVehicle("van", new Vector3(60, 0, -10.5f), 90);
            SpawnVehicle("sedan", new Vector3(95, 0, 10.5f), -90);
            SpawnVehicle("pickup", new Vector3(-10.5f, 0, 70), 0);
            SpawnVehicle("taxi", new Vector3(10.5f, 0, -55), 180);
            SpawnVehicle("sedan", new Vector3(-10.5f, 0, -120), 0);
            SpawnVehicle("microbus", new Vector3(10.5f, 0, 130), 180);
        }

        public NPC SpawnNPC(Vector3 pos, bool thug = false, string kind = "ped")
        {
            // NB: there is no "ped.fbx" — the pedestrian mesh lives in ped_base.fbx
            string step = "prefab";
            try
            {
                var fbx = Assets.Prefab("Models/Characters/ped_base");
                if (fbx == null) return null;
                step = "instantiate";
                var go = Object.Instantiate(fbx, pos, Quaternion.Euler(0, Random.Range(0, 360), 0), _root);
                go.name = thug ? "Thug" : "Ped";
                step = "add-component";
                var n = go.AddComponent<NPC>();
                step = "setup";
                n.Thug = thug; n.Kind = kind;
                n.Setup();
                step = "register";
                Npcs.Add(n);
                return n;
            }
            catch (System.Exception e)
            {
                Debug.LogError("[BOOT] SpawnNPC failed at " + step + ": " + e.GetType().Name + ": " + e.Message + " | " + e.StackTrace);
                return null;
            }
        }

        void SpawnNPCs()
        {
            foreach (var d in Config.Districts)
            {
                int count = d.id == "hussen" || d.id == "downtown" ? 10 : 6;
                for (int i = 0; i < count; i++)
                {
                    var p = new Vector3(d.center.x + Random.Range(-d.half * .7f, d.half * .7f), 0,
                                        d.center.y + Random.Range(-d.half * .7f, d.half * .7f));
                    SpawnNPC(p);
                }
            }
            // walkers along the main avenues (outer sidewalk)
            for (int i = 0; i < 10; i++)
            {
                bool horiz = i % 2 == 0;
                float side = (i % 4 < 2) ? 16f : -16f;
                float t = -170f + i * 34f;
                var p = horiz ? new Vector3(t, 0, side) : new Vector3(side, 0, t);
                SpawnNPC(p);
            }
            // mission thugs (spawned again by Missions when needed)
        }

        // ------------------------------------------------------------- frame
        void Update()
        {
            if (Game.I.Paused) return;
            // secondary animation: phase-offset sway (laundry, awnings, trees)
            if (_swayT.Count > 0)
            {
                float st = Time.time;
                for (int i = 0; i < _swayT.Count; i++)
                {
                    var tr = _swayT[i];
                    if (tr == null) continue;
                    var e = _swayE[i];
                    tr.localEulerAngles = new Vector3(
                        e.x + Mathf.Sin(st * 0.9f + _swayP[i]) * _swayA[i],
                        e.y,
                        e.z + Mathf.Cos(st * 0.7f + _swayP[i]) * _swayA[i] * 0.6f);
                }
            }
            // day / night
            TimeOfDay += Time.deltaTime / Config.DayLengthSeconds;
            if (TimeOfDay > 1f) TimeOfDay -= 1f;
            if (Sun != null)
            {
                float a = (TimeOfDay - 0.25f) * 360f;   // 0.25 = sunrise
                Sun.transform.rotation = Quaternion.Euler(a, 35f, 0);
                float day = Mathf.Clamp01(Mathf.Sin((TimeOfDay - 0.25f) * Mathf.PI * 2f) * 1.4f + 0.25f);
                Sun.intensity = Mathf.Lerp(0.06f, 1.25f, day);
                Sun.color = Color.Lerp(new Color(0.45f, 0.5f, 0.7f), new Color(1f, 0.95f, 0.86f), day);
                RenderSettings.ambientLight = Color.Lerp(new Color(0.16f, 0.18f, 0.28f), new Color(0.55f, 0.55f, 0.55f), day);
                RenderSettings.fog = true;
                RenderSettings.fogMode = FogMode.ExponentialSquared;
                RenderSettings.fogColor = Color.Lerp(new Color(0.1f, 0.11f, 0.18f), new Color(0.78f, 0.72f, 0.62f), day);
                RenderSettings.fogDensity = Mathf.Lerp(0.0065f, 0.0016f, day);
            }
            // pad fast travel
            if (InputHub.I.InteractPressed && !Player.I.InVehicle)
            {
                foreach (var kv in _pads)
                {
                    if (Vector3.Distance(Player.I.transform.position, kv.Value.position) < 3f)
                    {
                        Game.I.TravelTo(kv.Key);
                        AudioDirector.I.PlaySfx("Audio/UI/whoosh.wav", 0.7f);
                        break;
                    }
                }
            }
        }

        void SetupSun()
        {
            var sunGo = new GameObject("Sun");
            Sun = sunGo.AddComponent<Light>();
            Sun.type = LightType.Directional;
            Sun.shadows = QualitySettings.shadows != ShadowQuality.Disable ? LightShadows.Soft : LightShadows.None;
        }

        // ------------------------------------------------------------- queries
        public Vehicle NearestVehicle(Vector3 pos, float range)
        {
            Vehicle best = null; float bd = range * range;
            foreach (var v in Vehicles)
            {
                if (v == null || v.Occupied) continue;
                float d = (v.transform.position - pos).sqrMagnitude;
                if (d < bd) { bd = d; best = v; }
            }
            return best;
        }

        public NPC NearestThreat(Vector3 pos, float range)
        {
            NPC best = null; float bd = range * range;
            foreach (var n in Npcs)
            {
                if (n == null || !n.Alive) continue;
                float d = (n.transform.position - pos).sqrMagnitude;
                if (d < bd) { bd = d; best = n; }
            }
            return best;
        }

        public void OnTravel(string district)
        {
            var d = Config.ById(district);
            var p = Player.I;
            if (p.InVehicle) p.ExitVehicle();
            p.transform.position = new Vector3(d.center.x + 4f, 1.2f, d.center.y - d.half * 0.55f);
            AudioDirector.I.SetAmbience(d.ambience);
            UIManager.I.Toast(d.nameAr + " — " + d.nameEn);
        }

        public void TryActivityInteract(Vector3 pos)
        {
            // side activities are mission-driven; nothing free-form here
        }

        public NPC SpawnThugAt(Vector3 pos) => SpawnNPC(pos, true);

        public void DespawnNPC(NPC n)
        {
            Npcs.Remove(n);
            if (n != null) Destroy(n.gameObject);
        }
    }

    // ------------------------------------------------------------------ vehicle
    public class Vehicle : MonoBehaviour
    {
        public string Kind;
        public bool Occupied, Traffic;
        public Player Driver;
        public float Speed;
        bool _horiz; float _lane;
        Transform[] _wheels;
        AudioSource _eng;
        AudioClip _engLow, _engMid, _engHigh;
        float _honkCd;

        public void SetupMaterials(Color bodyTint)
        {
            var body = Mats.Get("BODY_" + Kind, "Vehicles/vehicle_atlas.png", bodyTint, false, 0.35f, 0.15f);
            var glass = Mats.Get("GLASS_v", "Vehicles/vehicle_atlas.png", new Color(0.75f, 0.85f, 0.95f), true, 0.9f, 0.2f);
            var tire = Mats.Get("TIRE_v", "Vehicles/vehicle_atlas.png", new Color(0.55f, 0.55f, 0.55f), false, 0.1f);
            var chrome = Mats.Get("CHROME_v", "Vehicles/vehicle_atlas.png", Color.white, false, 0.85f, 0.85f);
            var light = Mats.Get("LIGHT_v", "Vehicles/vehicle_atlas.png", new Color(1f, 0.95f, 0.8f), false, 0.6f, 0f, new Color(0.9f, 0.85f, 0.6f));
            var tail = Mats.Get("TAIL_v", "Vehicles/vehicle_atlas.png", new Color(0.9f, 0.12f, 0.1f), false, 0.4f, 0f, new Color(0.6f, 0.05f, 0.03f));
            var livery = Mats.Get("LIVERY_" + Kind, "Vehicles/vehicle_atlas.png", Color.white, false, 0.3f);
            foreach (var r in GetComponentsInChildren<Renderer>())
            {
                var sm = r.sharedMaterials;
                for (int i = 0; i < sm.Length; i++)
                {
                    var n = sm[i] != null ? sm[i].name.Split('.')[0] : "";
                    switch (n)
                    {
                        case "BODY": sm[i] = body; break;
                        case "GLASS": sm[i] = glass; break;
                        case "TIRE": sm[i] = tire; break;
                        case "CHROME": sm[i] = chrome; break;
                        case "LIGHT": sm[i] = light; break;
                        case "TAIL": sm[i] = tail; break;
                        case "LIVERY": sm[i] = livery; break;
                    }
                }
                r.sharedMaterials = sm;
            }
            var wl = new List<Transform>();
            foreach (Transform t in transform) if (t.name.StartsWith("Wheel")) wl.Add(t);
            _wheels = wl.ToArray();

            _eng = gameObject.AddComponent<AudioSource>();
            _eng.loop = true; _eng.playOnAwake = false; _eng.spatialBlend = 0.55f; _eng.maxDistance = 45f;
            _engLow = Assets.Clip("Audio/Vehicles/engine_low.wav");
            _engMid = Assets.Clip("Audio/Vehicles/engine_mid.wav");
            _engHigh = Assets.Clip("Audio/Vehicles/engine_high.wav");
            // NB: do NOT auto-play here — every traffic + parked car would loop its
            // engine forever (the constant drone players found unbearable).
            if (_engLow != null) _eng.clip = _engLow;
        }

        public void Honk()
        {
            if (_honkCd > 0) return;
            _honkCd = 1.2f;
            AudioDirector.I.PlaySfx("Audio/Vehicles/horn.wav", 0.55f);
        }

        public void InitTraffic(bool horiz, float lane)
        {
            _horiz = horiz; _lane = lane;
            Speed = 9f;
        }

        void Update()
        {
            if (Game.I.Paused) return;
            if (Occupied && Driver != null) DrivePlayer();
            else if (Traffic) DriveTraffic();
            else { Speed = Mathf.MoveTowards(Speed, 0, 8f * Time.deltaTime); ApplyMotion(); }
            AnimateWheels();
            UpdateEngineSound();

            _honkCd -= Time.deltaTime;
            if (Occupied && InputHub.I.AttackPressed && _honkCd <= 0)
                Honk();
        }

        void DrivePlayer()
        {
            var inp = InputHub.I;
            float throttle = Mathf.Clamp(inp.Move.y, -1f, 1f);
            float steer = Mathf.Clamp(inp.Move.x, -1f, 1f);
            float top = Config.VehicleBoost * (Kind == "microbus" || Kind == "van" ? 0.8f : 1f);
            Speed += throttle * 22f * Time.deltaTime;
            Speed = Mathf.Clamp(Speed, -8f, top);
            if (Mathf.Abs(throttle) < 0.1f) Speed = Mathf.MoveTowards(Speed, 0, 7f * Time.deltaTime);
            // brake
            if (throttle < -0.05f && Speed > 0.5f) Speed = Mathf.MoveTowards(Speed, 0, 30f * Time.deltaTime);
            float turn = steer * Mathf.Lerp(0f, 55f, Mathf.Clamp01(Mathf.Abs(Speed) / 8f)) * Mathf.Sign(Speed == 0 ? 1 : Speed);
            transform.Rotate(0, turn * Time.deltaTime, 0, Space.World);
            ApplyMotion();
            // step sounds handled by player; engine load
        }

        void DriveTraffic()
        {
            if (Speed <= 0.1f) Speed = 9f;
            ApplyMotion();
            // wrap around the map
            var p = transform.position;
            if (_horiz)
            {
                if (p.x > 230) p.x = -230; if (p.x < -230) p.x = 230;
                transform.position = p;
            }
            else
            {
                if (p.z > 230) p.z = -230; if (p.z < -230) p.z = 230;
                transform.position = p;
            }
        }

        void ApplyMotion()
        {
            var p = transform.position;
            p += transform.forward * Speed * Time.deltaTime;
            p.y = 0.02f;
            transform.position = p;
        }

        void AnimateWheels()
        {
            if (_wheels == null) return;
            float rot = Speed * Time.deltaTime * 120f;
            foreach (var w in _wheels) w.Rotate(rot, 0, 0, Space.Self);
        }

        void UpdateEngineSound()
        {
            if (_eng == null) return;
            var pl = Player.I;
            bool near = pl != null &&
                (transform.position - pl.transform.position).sqrMagnitude < 40f * 40f;
            // engine audio only for the car you drive, or traffic cars nearby
            bool want = Occupied || (Traffic && near);
            if (!want)
            {
                if (_eng.isPlaying) _eng.Stop();
                return;
            }
            float sp = Mathf.Abs(Speed);
            AudioClip wantClip = sp < 4 ? _engLow : sp < 12 ? _engMid : _engHigh;
            if (wantClip != null && _eng.clip != wantClip) _eng.clip = wantClip;
            if (!_eng.isPlaying) _eng.Play();
            _eng.pitch = 0.85f + Mathf.Clamp01(sp / Config.VehicleBoost) * 0.6f;
            _eng.volume = (Occupied ? 0.5f : 0.16f) * SaveSystem.Load().sfxVol;
        }
    }

    // ------------------------------------------------------------------ NPC
    public class NPC : MonoBehaviour
    {
        public bool Thug, Alive = true;
        public string Kind = "ped";
        public string Arch = "m2";          // voice archetype: m1|m2|m3|f1|f2
        public float Health = 100f;
        Animation _anim;
        Vector3 _home, _wanderTarget;
        float _think, _attackCd, _voiceCd;
        bool _aggro;

        public void Setup()
        {
            string s = "start";
            try
            {
                s = "home";
                _home = transform.position;
                _wanderTarget = _home;
                // distinct voice per NPC (women ~35% of civilians)
                s = "arch";
                if (Thug) Arch = "m3";
                else
                {
                    float r = Random.value;
                    Arch = r < 0.18f ? "m1" : r < 0.48f ? "m2" : r < 0.62f ? "m3"
                         : r < 0.84f ? "f1" : "f2";
                }
                s = "anim-component";
                _anim = GetComponent<Animation>();
                if (_anim == null) _anim = gameObject.AddComponent<Animation>();
                s = "clips";
                Assets.AddClipsTo(_anim, "Models/Characters", "ped",
                    new[] { "ped_idle", "ped_walk", "ped_base" });
                _anim.playAutomatically = false;
                s = "play";
                Play("idle");
                s = "materials";
                ApplyNpcMats();
            }
            catch (System.Exception e)
            {
                throw new System.Exception("NPC.Setup:" + s + " -> " + e.GetType().Name + ": " + e.Message, e);
            }
        }

        void ApplyNpcMats()
        {
            var tint = Arch == "f1" ? new Color(1f, 0.72f, 0.8f)
                     : Arch == "f2" ? new Color(0.75f, 0.85f, 1f)
                     : Arch == "m3" ? new Color(0.6f, 0.6f, 0.62f)
                     : Arch == "m1" ? new Color(0.85f, 0.8f, 0.7f)
                     : Color.white;
            var skin = Mats.Get("CHAR_PED_" + Arch, "Chars/ped_diffuse.png", tint, false, 0.15f);
            if (skin == null) return;
            // peds carry a single material slot — assign unconditionally (FBX import
            // may leave the slot unnamed/null so name-matching never fires)
            foreach (var r in GetComponentsInChildren<Renderer>())
            {
                var sm = r.sharedMaterials;
                for (int i = 0; i < sm.Length; i++) sm[i] = skin;
                r.sharedMaterials = sm;
            }
        }

        void Play(string s)
        {
            if (_anim != null && _anim[s] != null) _anim.Play(s);
        }

        void Update()
        {
            if (Game.I.Paused || !Alive) return;
            var p = Player.I;
            if (p == null) return;
            float dp = Vector3.Distance(transform.position, p.transform.position);

            // thug AI
            if (Thug)
            {
                if (dp < 14f) _aggro = true;
                if (_aggro && !p.InVehicle && dp > 1.3f)
                {
                    var dir = (p.transform.position - transform.position); dir.y = 0;
                    transform.position += dir.normalized * 2.6f * Time.deltaTime;
                    transform.rotation = Quaternion.Slerp(transform.rotation,
                        Quaternion.LookRotation(dir), Time.deltaTime * 6f);
                    Play("walk");
                    _attackCd -= Time.deltaTime;
                    if (dp < 1.7f && _attackCd <= 0)
                    {
                        _attackCd = 1.2f;
                        p.Damage(8f, transform.position);
                        AudioDirector.I.PlaySfx("Audio/Player/land.wav", 0.7f);
                    }
                }
                else Play("idle");
                return;
            }

            // civilian wander
            _think -= Time.deltaTime;
            if (_think <= 0)
            {
                _think = Random.Range(3f, 7f);
                if (Random.value < 0.4f) _wanderTarget = transform.position;
                else _wanderTarget = _home + new Vector3(Random.Range(-12f, 12f), 0, Random.Range(-12f, 12f));
            }
            var d = _wanderTarget - transform.position; d.y = 0;
            if (d.magnitude > 0.8f)
            {
                transform.position += d.normalized * 1.4f * Time.deltaTime;
                transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(d), Time.deltaTime * 5f);
                Play("walk");
            }
            else Play("idle");

            // greeting voice when player passes by — this NPC's own voice
            _voiceCd -= Time.deltaTime;
            if (dp < 4.5f && _voiceCd <= 0)
            {
                _voiceCd = Random.Range(14f, 30f);
                var lines = new[] { "hello", "salam", "yalla", "hala" };
                AudioDirector.I.PlaySfx(
                    "Audio/Voices/greet_" + Arch + "_" + lines[Random.Range(0, lines.Length)] + ".wav", 0.75f);
            }
        }

        public void Damage(float amount, Vector3 from)
        {
            if (!Alive) return;
            Health -= amount;
            // knockback
            var push = (transform.position - from); push.y = 0;
            transform.position += push.normalized * 0.5f;
            if (Health <= 0) Die();
            else AudioDirector.I.PlaySfx("Audio/Voices/uh_" + Arch + ".wav", 0.9f);
        }

        void Die()
        {
            Alive = false;
            AudioDirector.I.PlaySfx("Audio/Voices/uh_" + Arch + ".wav", 1f);
            StartCoroutine(DeathRoutine());
        }

        IEnumerator DeathRoutine()
        {
            float t = 0;
            while (t < 1.2f)
            {
                t += Time.deltaTime;
                transform.rotation = Quaternion.Slerp(transform.rotation,
                    Quaternion.Euler(80, transform.eulerAngles.y, 0), Time.deltaTime * 5f);
                yield return null;
            }
            yield return new WaitForSeconds(6f);
            World.I.DespawnNPC(this);
        }
    }
}
