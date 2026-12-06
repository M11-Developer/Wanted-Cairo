// WANTED: CAIRO — input (Input System, code-created map), player, camera, combat
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.EventSystems;
using TouchPhase = UnityEngine.InputSystem.TouchPhase;

namespace Wesh
{
    // ------------------------------------------------------------- input hub
    public class InputHub : MonoBehaviour
    {
        public static InputHub I;
        public Vector2 Move;          // -1..1 (joystick or keyboard)
        public Vector2 Look;          // camera delta
        public bool JumpPressed, SprintHeld, AttackPressed, InteractPressed;
        public bool PhonePressed, MapPressed, PausePressed, PhotoPressed;
        public bool UsingStick;
        public bool SprintToggled;      // touch sprint button (toggle)

        InputAction _move, _look, _jump, _sprint, _attack, _interact, _phone, _map, _pause, _photo;

        void Awake()
        {
            I = this;
            var map = new InputActionMap("game");
            _move = map.AddAction("Move", InputActionType.Value);
            _move.AddCompositeBinding("2DVector")
                .With("Up", "<Keyboard>/w").With("Down", "<Keyboard>/s")
                .With("Left", "<Keyboard>/a").With("Right", "<Keyboard>/d");
            _move.AddBinding("<Gamepad>/leftStick");
            _look = map.AddAction("Look", InputActionType.Value);
            _look.AddBinding("<Mouse>/delta");
            _look.AddBinding("<Gamepad>/rightStick");
            _jump = map.AddAction("Jump", InputActionType.Button, "<Keyboard>/space", "<Gamepad>/buttonSouth");
            _sprint = map.AddAction("Sprint", InputActionType.Button, "<Keyboard>/leftShift", "<Gamepad>/leftStickPress");
            _attack = map.AddAction("Attack", InputActionType.Button, "<Keyboard>/f", "<Gamepad>/buttonWest");
            _interact = map.AddAction("Interact", InputActionType.Button, "<Keyboard>/e", "<Gamepad>/buttonNorth");
            _phone = map.AddAction("Phone", InputActionType.Button, "<Keyboard>/tab", "<Gamepad>/dpadUp");
            _map = map.AddAction("Map", InputActionType.Button, "<Keyboard>/m", "<Gamepad>/dpadDown");
            _pause = map.AddAction("Pause", InputActionType.Button, "<Keyboard>/escape", "<Gamepad>/start");
            _photo = map.AddAction("Photo", InputActionType.Button, "<Keyboard>/p");
            map.Enable();

            _jump.performed += _ => JumpPressed = true;
            _attack.performed += _ => AttackPressed = true;
            _interact.performed += _ => InteractPressed = true;
            _phone.performed += _ => PhonePressed = true;
            _map.performed += _ => MapPressed = true;
            _pause.performed += _ => PausePressed = true;
            _photo.performed += _ => PhotoPressed = true;
        }

        void Update()
        {
            if (!UsingStick) // keyboard/gamepad drives Move; UI joystick sets UsingStick
                Move = _move.ReadValue<Vector2>();
            SprintHeld = _sprint.IsPressed() || SprintToggled;
            var lk = _look.ReadValue<Vector2>();

            // touch camera-look: touches starting on the right side of the screen
            // (and not over a UI element such as the action buttons) rotate the camera
            var ts = Touchscreen.current;
            if (ts != null)
            {
                for (int i = 0; i < ts.touches.Count; i++)
                {
                    var t = ts.touches[i];
                    int id = t.touchId.ReadValue();
                    var ph = t.phase.ReadValue();
                    if (ph == TouchPhase.Ended || ph == TouchPhase.Canceled)
                    {
                        _touchLook.Remove(id);
                        continue;
                    }
                    if (!t.isInProgress) continue;
                    var pos = t.position.ReadValue();
                    if (ph == TouchPhase.Began)
                        _touchLook[id] = pos.x > Screen.width * 0.42f && !OverUI(pos);
                    if (_touchLook.TryGetValue(id, out bool look) && look)
                        lk += t.delta.ReadValue();
                }
            }

            Look = lk.sqrMagnitude > 0.001f ? lk : Vector2.zero;
            // consume one-frame buttons after systems read them (UI reads in LateUpdate)
        }

        static bool OverUI(Vector2 screenPos)
        {
            var es = EventSystem.current;
            if (es == null || UIManager.I == null || UIManager.I.Canvas == null) return false;
            var results = new List<RaycastResult>();
            es.RaycastAll(new PointerEventData(es) { position = screenPos }, results);
            return results.Count > 0;
        }
        readonly Dictionary<int, bool> _touchLook = new Dictionary<int, bool>();

        public void LateConsume()
        {
            JumpPressed = AttackPressed = InteractPressed = false;
            PhonePressed = MapPressed = PausePressed = PhotoPressed = false;
        }
    }

    // ------------------------------------------------------------- player
    public class Player : MonoBehaviour
    {
        public static Player I;
        public float Health = Config.PlayerStartHealth;
        public int Money = 1500;
        public bool InVehicle;
        public Vehicle CurrentVehicle;
        public Animator Anim;          // legacy Animation actually
        public string State = "idle";

        CharacterController _cc;
        Vector3 _vel;
        float _camYaw = 180f, _camPitch = 12f;
        float _attackCd;
        float _stepCd;
        float _punchLock;
        float _shake;
        Transform _cam;
        Camera _camCam;
        Animation _anim;
        bool _dead;

        public void SetState(string s)
        {
            if (State == s) return;
            State = s;
            if (_anim != null && _anim[s] != null) _anim.CrossFade(s, 0.15f);
        }

        void Awake()
        {
            I = this;
            _cc = gameObject.AddComponent<CharacterController>();
            _cc.height = 1.75f; _cc.radius = 0.32f; _cc.center = new Vector3(0, 0.9f, 0);
            _anim = gameObject.AddComponent<Animation>();
            Assets.AddClipsTo(_anim, "Models/Characters", "hero",
                new[] { "hero_idle", "hero_walk", "hero_run", "hero_jump", "hero_enter", "hero_sit", "hero_talk" });
            _anim.playAutomatically = false;
            ApplyHeroMats();
            var camGo = new GameObject("FollowCam");
            _cam = camGo.transform;
            _camCam = _cam.gameObject.AddComponent<Camera>();
            _camCam.tag = "MainCamera";
            _camCam.fieldOfView = 68f;
            _cam.gameObject.AddComponent<AudioListener>();
            PostFx.Apply(_camCam);
            SetState("idle");
        }

        // FBX materials are not imported (materialImportMode None) — apply the
        // character atlas explicitly or the hero renders as plain white.
        void ApplyHeroMats()
        {
            var m = Mats.Get("CHAR_HERO", "Chars/hero_diffuse.png", Color.white, false, 0.15f);
            if (m == null) return;
            foreach (var r in GetComponentsInChildren<Renderer>())
            {
                var sm = r.sharedMaterials;
                for (int i = 0; i < sm.Length; i++) sm[i] = m;
                r.sharedMaterials = sm;
            }
        }

        void Start()
        {
            var s = SaveSystem.Load();
            if (s.hasData && (s.px != 0 || s.pz != 0))
                transform.position = new Vector3(s.px, s.py, s.pz);
            else
                transform.position = new Vector3(-150, 1f, 6);
            Health = s.health; Money = s.money;
        }

        void Update()
        {
            if (Game.I.Paused) return;
            var inp = InputHub.I;

            // camera orbit
            float sens = SaveSystem.Load().camSens;
            _camYaw += inp.Look.x * 0.12f * sens;
            _camPitch = Mathf.Clamp(_camPitch - inp.Look.y * 0.08f * sens, -25f, 55f);

            if (InVehicle) { UpdateVehicle(); UpdateCamera(); return; }

            // move
            var fwd = Quaternion.Euler(0, _camYaw, 0) * Vector3.forward;
            var right = Quaternion.Euler(0, _camYaw, 0) * Vector3.right;
            var dir = (fwd * inp.Move.y + right * inp.Move.x);
            bool moving = dir.sqrMagnitude > 0.02f;
            bool sprint = inp.SprintHeld && moving;
            float speed = sprint ? 6.5f : 3.4f;

            if (_cc.isGrounded)
            {
                if (_vel.y < 0) _vel.y = -2f;
                if (inp.JumpPressed) { _vel.y = 7f; SetState("jump"); }
            }
            _vel.y -= 18f * Time.deltaTime;
            _vel.x = Mathf.MoveTowards(_vel.x, 0f, 12f * Time.deltaTime);
            _vel.z = Mathf.MoveTowards(_vel.z, 0f, 12f * Time.deltaTime);
            var motion = dir.normalized * speed + Vector3.up * _vel.y;
            _cc.Move(motion * Time.deltaTime);

            if (_punchLock > 0f)
            {
                _punchLock -= Time.deltaTime;
                SetState("talk"); // hold the strike pose through the whole swing
            }
            else if (!_cc.isGrounded)
            {
                SetState("jump");
            }
            else if (moving)
            {
                var targetRot = Quaternion.LookRotation(dir.normalized, Vector3.up);
                transform.rotation = Quaternion.Slerp(transform.rotation, targetRot, Time.deltaTime * 10f);
                SetState(sprint ? "run" : "walk");
                _stepCd -= Time.deltaTime;
                if (_stepCd <= 0)
                {
                    _stepCd = sprint ? 0.28f : 0.45f;
                    AudioDirector.I.PlaySfx("Audio/Player/step_" + Random.Range(1, 5) + ".wav", 0.5f);
                }
            }
            else SetState("idle");

            // attack
            _attackCd -= Time.deltaTime;
            if (inp.AttackPressed && _attackCd <= 0) TryPunch();

            // interact
            if (inp.InteractPressed) TryInteract();

            if (Health <= 0 && !_dead) Die();
        }

        // direct entry points for on-screen buttons (no frame-flag races)
        public void PunchNow()
        {
            if (InVehicle) { if (CurrentVehicle != null) CurrentVehicle.Honk(); return; }
            if (_attackCd <= 0) TryPunch();
        }
        public void JumpNow()
        {
            if (InVehicle || Game.I.Paused) return;
            if (_cc != null && _cc.isGrounded) _vel.y = 7f;
        }
        public void InteractNow()
        {
            if (Game.I.Paused) return;
            if (InVehicle) { ExitVehicle(); return; }   // "تفاعل" also leaves the car
            TryInteract();
        }

        void TryPunch()
        {
            _attackCd = 0.55f;
            _punchLock = 0.45f;
            _shake = 0.16f;
            SetState("talk"); // punch windup pose (no dedicated attack clip)
            StartCoroutine(PunchRoutine());
            AudioDirector.I.PlaySfx("Audio/Player/punch_whoosh.wav", 0.7f);
        }

        System.Collections.IEnumerator PunchRoutine()
        {
            yield return new WaitForSeconds(0.12f);
            var best = World.I.NearestThreat(transform.position, Config.PunchRange + 0.6f);
            if (best != null)
            {
                best.Damage(Config.PunchDamage, transform.position);
                AudioDirector.I.PlaySfx("Audio/Player/punch_hit.wav", 0.9f);
                Bus.Fire("punch_hit");
            }
        }

        void TryInteract()
        {
            //1) vehicle
            var v = World.I.NearestVehicle(transform.position, 3.2f);
            if (v != null && !v.Occupied) { Enter(v); return; }
            // 2) mission trigger
            if (Missions.I.TryInteract()) return;
            // 3) side activity marker
            World.I.TryActivityInteract(transform.position);
        }

        public void Enter(Vehicle v)
        {
            InVehicle = true; CurrentVehicle = v;
            v.Occupied = true; v.Driver = this;
            _cc.enabled = false;
            SetState("sit"); // driving pose while behind the wheel
            AudioDirector.I.PlaySfx("Audio/Vehicles/door_open.wav");
            Missions.I.OnPlayerEnteredVehicle(v);
        }

        public void ExitVehicle()
        {
            if (!InVehicle) return;
            var v = CurrentVehicle;
            InVehicle = false; CurrentVehicle = null;
            v.Occupied = false; v.Driver = null;
            transform.position = v.transform.position + v.transform.right * 2.2f + Vector3.up * 0.5f;
            _cc.enabled = true;
            SetState("idle");
            AudioDirector.I.PlaySfx("Audio/Vehicles/door_close.wav");
        }

        void UpdateVehicle()
        {
            var v = CurrentVehicle;
            if (v == null) { InVehicle = false; _cc.enabled = true; return; }
            transform.position = v.transform.position + Vector3.up * 0.4f;
            transform.rotation = v.transform.rotation;
            if (InputHub.I.InteractPressed || InputHub.I.JumpPressed) ExitVehicle();
        }

        void UpdateCamera()
        {
            var v = CurrentVehicle;
            var target = v != null ? v.transform.position : transform.position;
            var back = Quaternion.Euler(_camPitch + 8f, _camYaw + 180f, 0) * Vector3.forward;
            float dist = v != null ? 9f : 4.6f;
            var desired = target - back * dist + Vector3.up * (v != null ? 3.2f : 1.9f);
            // simple ground clamp
            if (desired.y < 0.6f) desired.y = 0.6f;
            _cam.position = Vector3.Lerp(_cam.position, desired, Time.deltaTime * 6f);
            if (_shake > 0f)
            {
                _shake -= Time.deltaTime * 1.5f;
                _cam.position += (Vector3)(Random.insideUnitCircle * Mathf.Clamp01(_shake) * 0.13f);
            }
            _cam.rotation = Quaternion.Slerp(_cam.rotation,
                Quaternion.LookRotation((target + Vector3.up * (v != null ? 1.2f : 1.4f)) - _cam.position), Time.deltaTime * 8f);
            if (_camCam != null)
            {
                float want = (InVehicle || State == "run") ? 75f : 68f;
                _camCam.fieldOfView = Mathf.Lerp(_camCam.fieldOfView, want, Time.deltaTime * 5f);
            }
        }

        public void LateUpdate()
        {
            if (!InVehicle) UpdateCamera();
            InputHub.I.LateConsume();
        }

        public void Damage(float amount, Vector3 from)
        {
            if (_dead) return;
            Health -= amount;
            Bus.Fire("player_hurt");
            if (Health <= 0) Die();
        }

        void Die()
        {
            _dead = true;
            Health = 0;
            UIManager.I.ShowScreen("death");
        }

        public void Respawn()
        {
            _dead = false;
            Health = Config.PlayerStartHealth;
            if (InVehicle) ExitVehicle();
            var d = Config.ById(Game.I.District);
            transform.position = new Vector3(d.center.x, 1.2f, d.center.y);
            _cc.enabled = true;
            UIManager.I.ShowHud();
        }

        public void AddMoney(int m)
        {
            Money += m;
            Bus.Fire("money", m);
            AudioDirector.I.PlaySfx("Audio/UI/money.wav");
        }

        public bool Spend(int m)
        {
            if (Money < m) return false;
            Money -= m;
            return true;
        }
    }
}
