using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Csillagrev
{
    public enum GamePhase { Intro, FindFlame, LightLanterns, RingBell, Ending }

    /// <summary>A játékmenet állapotgépe: cél-szakaszok, számlálók, idő, befejezés.</summary>
    public class GameManager : MonoBehaviour
    {
        public static GameManager I;

        public PlayerController player;
        public ThirdPersonCamera cam;
        public SkyController sky;
        public GameUI ui;

        public GamePhase Phase { get; private set; } = GamePhase.Intro;
        public bool Paused { get; private set; }
        public bool IsPlaying => Phase != GamePhase.Intro && Phase != GamePhase.Ending && !Paused;

        public List<Lantern> Lanterns { get; private set; } = new List<Lantern>();
        public ForgeFire Forge { get; private set; }
        public BellRinger Bell { get; private set; }
        public Viewpoint ViewpointSpot { get; private set; }
        public int LanternCount => Lanterns.Count;
        public int LanternsLit { get; private set; }
        public int ShardsFound { get; private set; }
        public int ShardCount { get; private set; }
        public bool ShardsRevealed { get; private set; }
        public int HayDives { get; set; }
        public float PlayTime { get; private set; }

        void Awake()
        {
            I = this;
            Application.targetFrameRate = 60;
            Lanterns.AddRange(FindObjectsByType<Lantern>(FindObjectsInactive.Exclude));
            Lanterns.Sort((a, b) => a.Index.CompareTo(b.Index));
            Forge = FindAnyObjectByType<ForgeFire>();
            Bell = FindAnyObjectByType<BellRinger>();
            ViewpointSpot = FindAnyObjectByType<Viewpoint>();
            ShardCount = FindObjectsByType<StarShard>(FindObjectsInactive.Exclude).Length;
        }

        void Start()
        {
            player.InputLocked = true;
            cam.SetMode(ThirdPersonCamera.Mode.Intro);
            ui.ShowIntro();
        }

        public void StartGame()
        {
            if (Phase != GamePhase.Intro) return;
            Phase = GamePhase.FindFlame;
            ui.HideIntro();
            player.InputLocked = false;
            cam.SetMode(ThirdPersonCamera.Mode.Follow);
            LockCursor(true);
            GameAudio.I?.StartAmbience();
            GameAudio.Play2D(GameAudio.I ? GameAudio.I.click : null);
            ui.Toast("Csillagrévben lemenőben a nap.", "Gyújts lángot a kovácsműhely kohójánál!");
        }

        void Update()
        {
            if (Phase == GamePhase.Intro)
            {
                if (GameInput.ClickDown) StartGame();
                return;
            }
            if (Phase == GamePhase.Ending)
            {
                if (GameInput.RestartDown || (ui.EndShown && GameInput.ClickDown)) Restart();
                return;
            }
            // a böngésző Esc-re magától elengedi az egeret: ilyenkor szünet
            if (!Paused && (GameInput.PauseDown || (Application.platform == RuntimePlatform.WebGLPlayer && Cursor.lockState != CursorLockMode.Locked && Time.unscaledTime - lockRequestTime > 1.5f)))
                SetPaused(true);
            else if (Paused && GameInput.ClickDown)
                SetPaused(false);
            if (IsPlaying) PlayTime += Time.deltaTime;
        }

        public void SetPaused(bool p)
        {
            Paused = p;
            Time.timeScale = p ? 0f : 1f;
            ui.ShowPause(p);
            LockCursor(!p);
            AudioListener.pause = p;
        }

        static float lockRequestTime;
        public static void LockCursor(bool locked)
        {
            if (locked) lockRequestTime = Time.unscaledTime;
            Cursor.lockState = locked ? CursorLockMode.Locked : CursorLockMode.None;
            Cursor.visible = !locked;
        }

        // ------------------------------------------------------------ események
        public void OnFlameTaken()
        {
            Phase = GamePhase.LightLanterns;
            player.SetLampLit(true);
            ui.Toast("Ég a lámpásod!", $"Mászd meg a tetőket, és gyújtsd meg mind a {LanternCount} jelzőlámpást.");
        }

        public void OnLanternLit(Lantern l)
        {
            LanternsLit++;
            sky.SetProgress((float)LanternsLit / Mathf.Max(1, LanternCount));
            if (LanternsLit >= LanternCount)
            {
                Phase = GamePhase.RingBell;
                ui.Toast("Mind a hat lámpás ég!", "Kongasd meg az esti harangot a toronyban.");
            }
            else
            {
                ui.Toast($"Lámpás meggyújtva ({LanternsLit}/{LanternCount})", null);
            }
        }

        public void OnShardCollected(StarShard s)
        {
            ShardsFound++;
            ui.Toast($"Csillagszilánk ({ShardsFound}/{ShardCount})",
                ShardsFound == ShardCount ? "Megvan az összes! A régi lámpagyújtó büszke lenne." : null);
        }

        public void OnViewpoint(Viewpoint v)
        {
            ShardsRevealed = true;
            GameAudio.Play2D(GameAudio.I ? GameAudio.I.viewpoint : null, 0.9f);
            StartCoroutine(ViewpointRoutine(v));
        }

        IEnumerator ViewpointRoutine(Viewpoint v)
        {
            player.InputLocked = true;
            cam.PlaySweep(player.transform.position + Vector3.up * 1.2f, 7f);
            ui.Toast("Kilátópont", "Innen az egész város belátható – a csillagszilánkok helye mostantól látszik.");
            yield return new WaitForSeconds(7.2f);
            cam.SetMode(ThirdPersonCamera.Mode.Follow);
            player.InputLocked = false;
        }

        public void OnBellRung()
        {
            Phase = GamePhase.Ending;
            player.InputLocked = true;
            GameAudio.I?.DuckMusic(0.18f);
            StartCoroutine(EndingRoutine());
        }

        IEnumerator EndingRoutine()
        {
            ui.Toast("Kong az esti harang…", null);
            yield return new WaitForSeconds(1.2f);
            sky.Nightfall();
            cam.SetMode(ThirdPersonCamera.Mode.Ending);
            yield return new WaitForSeconds(2.5f);
            sky.LightWindows();
            yield return new WaitForSeconds(5.5f);
            LockCursor(false);
            ui.ShowEnding(PlayTime, ShardsFound, ShardCount, HayDives);
            GameAudio.I?.DuckMusic(0.32f);
        }

        public void Restart()
        {
            Time.timeScale = 1f;
            AudioListener.pause = false;
            SceneManager.LoadScene(SceneManager.GetActiveScene().buildIndex);
        }

        /// <summary>
        /// Teszt-/bemutatóparancsok (böngészőből: unityInstance.SendMessage("Jatek", "DebugCommand", "...")).
        /// start · flame · lightall · tp x y z [yaw] · cam yaw pitch
        /// </summary>
        public void DebugCommand(string cmd)
        {
            var a = cmd.Split(' ');
            var ci = System.Globalization.CultureInfo.InvariantCulture;
            switch (a[0])
            {
                case "start": StartGame(); break;
                case "flame": if (Phase == GamePhase.FindFlame) OnFlameTaken(); break;
                case "lightall":
                    if (Phase == GamePhase.FindFlame) OnFlameTaken();
                    foreach (var l in Lanterns) if (!l.IsLit) { l.Light(false); OnLanternLit(l); }
                    break;
                case "tp":
                    float yaw = a.Length > 4 ? float.Parse(a[4], ci) : player.transform.eulerAngles.y;
                    player.Teleport(new Vector3(float.Parse(a[1], ci), float.Parse(a[2], ci), float.Parse(a[3], ci)), Quaternion.Euler(0, yaw, 0));
                    cam.SetLook(yaw, 12f);
                    break;
                case "cam": cam.SetLook(float.Parse(a[1], ci), float.Parse(a[2], ci)); break;
                case "teszt":
                    // lassú (szoftveres) gépen is valósághű szimuláció: rögzített lépésköz, olcsó kép
                    Time.captureDeltaTime = 1f / 30f;
                    if (UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline is UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset urp)
                    { urp.renderScale = 0.5f; urp.shadowDistance = 0f; }
                    UnityEngine.Rendering.Universal.CameraExtensions.GetUniversalAdditionalCameraData(Camera.main).renderPostProcessing = false;
                    break;
                case "allapot":
                    var near = new System.Text.StringBuilder();
                    Vector3 chest = player.transform.position + Vector3.up;
                    foreach (var it in Interactable.All)
                    {
                        float d = Vector3.Distance(chest, it.Point);
                        if (d < 8f) near.Append($" {it.GetType().Name}@{it.Point.ToString("F1")}:{d:F2}/{it.radius:F1}");
                    }
                    Debug.Log($"[TESZT] {player.CurrentState} {Phase} pos={player.transform.position.ToString("F2")} t={Time.time:F1} fókusz={(player.Focus ? player.Focus.GetType().Name : "-")}{near}");
                    break;
            }
        }

        /// <summary>A felület jelölői: az aktuális cél(ok) helye és neve.</summary>
        public void CollectTargets(List<(Vector3 pos, string label, Color color)> list)
        {
            list.Clear();
            var gold = new Color(1f, 0.78f, 0.35f);
            switch (Phase)
            {
                case GamePhase.FindFlame:
                    if (Forge) list.Add((Forge.Point + Vector3.up * 0.6f, "Kohó", gold));
                    break;
                case GamePhase.LightLanterns:
                    foreach (var l in Lanterns) if (!l.IsLit) list.Add((l.Point + Vector3.up * 0.5f, "Lámpás", gold));
                    break;
                case GamePhase.RingBell:
                    if (Bell) list.Add((Bell.Point + Vector3.up * 1.5f, "Harang", gold));
                    break;
            }
            if (Phase != GamePhase.Ending && ViewpointSpot && !ViewpointSpot.Done)
                list.Add((ViewpointSpot.Point + Vector3.up * 0.8f, "Kilátópont", new Color(0.75f, 0.9f, 1f)));
            if (ShardsRevealed && Phase != GamePhase.Ending)
                foreach (var s in StarShard.All) if (!s.Collected) list.Add((s.Point, "Szilánk", new Color(0.55f, 0.85f, 1f)));
        }
    }
}
