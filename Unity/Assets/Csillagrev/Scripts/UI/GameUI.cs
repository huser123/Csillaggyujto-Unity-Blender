using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Csillagrev
{
    /// <summary>A teljes kezelőfelület, futásidőben felépítve (uGUI, beágyazott betűkészletek).</summary>
    public class GameUI : MonoBehaviour
    {
        public Font serif, serifItalic, sans, sansBold;
        public Camera cam;

        static readonly Color Gold = new Color(1f, 0.8f, 0.45f);
        static readonly Color Cream = new Color(0.97f, 0.94f, 0.87f);
        static readonly Color Navy = new Color(0.04f, 0.06f, 0.13f, 0.78f);
        static readonly Color Dim = new Color(0.97f, 0.94f, 0.87f, 0.6f);

        RectTransform root;
        GameObject intro, hud, pause, ending;
        Text introPrompt, objectiveTitle, objectiveText, countersText, timeText, promptText, promptKey, blockedText;
        GameObject promptBox;
        Text toastTitle, toastSub;
        CanvasGroup toastGroup, introGroup, endGroup;
        float toastT = -1f;
        Text endTitle, endStats, endPrompt;
        public bool EndShown { get; private set; }
        float endT;

        class Marker { public RectTransform rt; public Image diamond; public Text label; }
        readonly List<Marker> markers = new List<Marker>();
        readonly List<(Vector3 pos, string label, Color color)> targets = new List<(Vector3, string, Color)>();

        // ------------------------------------------------------------ felépítés
        void Awake()
        {
            var canvasGo = new GameObject("Felulet", typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            canvasGo.transform.SetParent(transform, false);
            var canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 10;
            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920, 1080);
            scaler.matchWidthOrHeight = 0.5f;
            root = canvasGo.GetComponent<RectTransform>();

            BuildHud();
            BuildIntro();
            BuildPause();
            BuildEnding();
            hud.SetActive(false);
            pause.SetActive(false);
            ending.SetActive(false);
        }

        RectTransform Rect(string name, Transform parent, Vector2 anchorMin, Vector2 anchorMax, Vector2 pivot, Vector2 pos, Vector2 size)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var rt = go.GetComponent<RectTransform>();
            rt.anchorMin = anchorMin; rt.anchorMax = anchorMax; rt.pivot = pivot;
            rt.anchoredPosition = pos; rt.sizeDelta = size;
            return rt;
        }

        Text Label(Transform parent, string name, Font font, int size, Color color, TextAnchor anchor, Vector2 aMin, Vector2 aMax, Vector2 pivot, Vector2 pos, Vector2 sz, string text = "")
        {
            var rt = Rect(name, parent, aMin, aMax, pivot, pos, sz);
            var t = rt.gameObject.AddComponent<Text>();
            t.font = font; t.fontSize = size; t.color = color; t.alignment = anchor; t.text = text;
            t.horizontalOverflow = HorizontalWrapMode.Wrap; t.verticalOverflow = VerticalWrapMode.Overflow;
            t.supportRichText = true;
            t.raycastTarget = false;
            var sh = rt.gameObject.AddComponent<Shadow>();
            sh.effectColor = new Color(0, 0, 0, 0.55f);
            sh.effectDistance = new Vector2(1.5f, -1.5f);
            return t;
        }

        Image Panel(Transform parent, string name, Color c, Vector2 aMin, Vector2 aMax, Vector2 pivot, Vector2 pos, Vector2 size)
        {
            var rt = Rect(name, parent, aMin, aMax, pivot, pos, size);
            var img = rt.gameObject.AddComponent<Image>();
            img.color = c;
            img.raycastTarget = false;
            return img;
        }

        static Sprite gradientSprite;
        static Sprite Gradient()
        {
            if (gradientSprite) return gradientSprite;
            var tex = new Texture2D(1, 64, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp };
            for (int y = 0; y < 64; y++)
            {
                float a = Mathf.SmoothStep(0.82f, 0.12f, y / 63f);
                tex.SetPixel(0, y, new Color(0.03f, 0.04f, 0.1f, a));
            }
            tex.Apply();
            gradientSprite = Sprite.Create(tex, new Rect(0, 0, 1, 64), new Vector2(0.5f, 0.5f));
            return gradientSprite;
        }

        void BuildIntro()
        {
            var rt = Rect("Nyito", root, Vector2.zero, Vector2.one, new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.zero);
            intro = rt.gameObject;
            introGroup = intro.AddComponent<CanvasGroup>();
            var bg = rt.gameObject.AddComponent<Image>();
            bg.sprite = Gradient();
            bg.raycastTarget = false;
            var c = new Vector2(0.5f, 0.5f);
            Label(rt, "Cim", serif, 124, Gold, TextAnchor.MiddleCenter, c, c, c, new Vector2(0, 250), new Vector2(1600, 160), "CSILLAGRÉV");
            Label(rt, "Alcim", serifItalic, 46, Cream, TextAnchor.MiddleCenter, c, c, c, new Vector2(0, 150), new Vector2(1200, 70), "A lámpagyújtó");
            Panel(rt, "Vonal", new Color(1f, 0.8f, 0.45f, 0.6f), c, c, c, new Vector2(0, 105), new Vector2(240, 2));
            Label(rt, "Tortenet", sans, 27, Cream, TextAnchor.UpperCenter, c, c, c, new Vector2(0, 20), new Vector2(1080, 170),
                "Csillagrévben minden alkonyatkor a lámpagyújtó gyújtja meg a háztetők jelzőlámpásait, " +
                "majd a toronyban megkongatja az esti harangot – addig a város nem gyújt fényt. " +
                "A régi lámpagyújtó eltűnt. Ma este te mászod meg a tetőket.");
            Label(rt, "Iranyitas", sans, 23, Dim, TextAnchor.UpperCenter, c, c, c, new Vector2(0, -150), new Vector2(1300, 140),
                "<color=#FFCC73>WASD</color> mozgás   •   <color=#FFCC73>Egér</color> nézelődés   •   <color=#FFCC73>Shift</color> futás – falnak futva felszaladsz\n" +
                "<color=#FFCC73>Space</color> ugrás, mászás közben lendülés   •   <color=#FFCC73>S + Space</color> elrugaszkodás a falról   •   <color=#FFCC73>C</color> elengedés\n" +
                "<color=#FFCC73>E</color> interakció   •   <color=#FFCC73>Esc</color> szünet   •   Szénásszekérbe bármilyen magasból ugorhatsz");
            introPrompt = Label(rt, "Kezdes", serif, 34, Gold, TextAnchor.MiddleCenter, c, c, c, new Vector2(0, -330), new Vector2(900, 60), "Kattints a kezdéshez");
            Label(rt, "Labjegyzet", sans, 18, new Color(1, 1, 1, 0.35f), TextAnchor.LowerCenter, new Vector2(0.5f, 0), new Vector2(0.5f, 0), new Vector2(0.5f, 0), new Vector2(0, 24), new Vector2(1400, 30),
                "Blender + Unity demó  •  fiktív település, minden modell, textúra és hang kódból generálva");
        }

        void BuildHud()
        {
            var rt = Rect("HUD", root, Vector2.zero, Vector2.one, new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.zero);
            hud = rt.gameObject;
            // jelölők (a többi elem alatt)
            var mk = Rect("Jelolok", rt, Vector2.zero, Vector2.one, new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.zero);
            for (int i = 0; i < 16; i++)
            {
                var m = new Marker();
                m.rt = Rect("Jelolo", mk, Vector2.zero, Vector2.zero, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(30, 30));
                var d = Panel(m.rt, "Rombusz", Gold, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(16, 16));
                d.rectTransform.localRotation = Quaternion.Euler(0, 0, 45);
                var outline = d.gameObject.AddComponent<Outline>();
                outline.effectColor = new Color(0, 0, 0, 0.6f);
                m.diamond = d;
                m.label = Label(m.rt, "Felirat", sans, 18, Cream, TextAnchor.UpperCenter, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 1f), new Vector2(0, -14), new Vector2(220, 26));
                m.rt.gameObject.SetActive(false);
                markers.Add(m);
            }
            // feladatpanel
            var tl = new Vector2(0, 1);
            var obj = Panel(rt, "Feladat", Navy, tl, tl, tl, new Vector2(36, -36), new Vector2(560, 128));
            Panel(obj.transform, "Csik", Gold, tl, new Vector2(0, 0), tl, Vector2.zero, new Vector2(4, 0));
            Label(obj.transform, "Fej", sansBold, 16, Gold, TextAnchor.UpperLeft, tl, tl, tl, new Vector2(24, -16), new Vector2(500, 24), "F E L A D A T");
            objectiveTitle = Label(obj.transform, "Cel", serif, 28, Cream, TextAnchor.UpperLeft, tl, tl, tl, new Vector2(24, -40), new Vector2(520, 40));
            objectiveText = Label(obj.transform, "Reszlet", sans, 19, Dim, TextAnchor.UpperLeft, tl, tl, tl, new Vector2(24, -80), new Vector2(520, 44));
            // számlálók jobb felül
            var tr = new Vector2(1, 1);
            var cnt = Panel(rt, "Szamlalok", Navy, tr, tr, tr, new Vector2(-36, -36), new Vector2(330, 128));
            countersText = Label(cnt.transform, "Szoveg", sans, 22, Cream, TextAnchor.UpperRight, tr, tr, tr, new Vector2(-22, -16), new Vector2(300, 80));
            timeText = Label(cnt.transform, "Ido", serif, 26, Gold, TextAnchor.LowerRight, new Vector2(1, 0), new Vector2(1, 0), new Vector2(1, 0), new Vector2(-22, 12), new Vector2(300, 36));
            // interakció
            var bc = new Vector2(0.5f, 0);
            promptBox = Panel(rt, "Interakcio", Navy, bc, bc, bc, new Vector2(0, 150), new Vector2(560, 64)).gameObject;
            var key = Panel(promptBox.transform, "Gomb", Gold, new Vector2(0, 0.5f), new Vector2(0, 0.5f), new Vector2(0, 0.5f), new Vector2(14, 0), new Vector2(42, 42));
            promptKey = Label(key.transform, "Betu", sansBold, 26, new Color(0.08f, 0.08f, 0.12f), TextAnchor.MiddleCenter, Vector2.zero, Vector2.one, new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.zero, "E");
            promptKey.GetComponent<Shadow>().enabled = false;
            promptText = Label(promptBox.transform, "Szoveg", sans, 24, Cream, TextAnchor.MiddleLeft, new Vector2(0, 0.5f), new Vector2(0, 0.5f), new Vector2(0, 0.5f), new Vector2(72, 0), new Vector2(470, 50));
            blockedText = Label(rt, "Tiltott", serifItalic, 24, Dim, TextAnchor.MiddleCenter, bc, bc, bc, new Vector2(0, 160), new Vector2(1100, 40));
            // értesítés
            var tc = new Vector2(0.5f, 1);
            var toast = Rect("Ertesites", rt, tc, tc, tc, new Vector2(0, -150), new Vector2(1200, 120));
            toastGroup = toast.gameObject.AddComponent<CanvasGroup>();
            toastTitle = Label(toast, "Cim", serif, 40, Gold, TextAnchor.UpperCenter, tc, tc, tc, Vector2.zero, new Vector2(1200, 56));
            toastSub = Label(toast, "Al", sans, 24, Cream, TextAnchor.UpperCenter, tc, tc, tc, new Vector2(0, -58), new Vector2(1100, 60));
            toastGroup.alpha = 0f;
            // segítség bal alul
            var bl = new Vector2(0, 0);
            Label(rt, "Sugo", sans, 17, new Color(1, 1, 1, 0.5f), TextAnchor.LowerLeft, bl, bl, bl, new Vector2(36, 28), new Vector2(1200, 30),
                "Shift futás  •  Space ugrás / lendülés  •  S+Space elrugaszkodás  •  C elengedés  •  E interakció  •  görgő: kamera távolság");
        }

        void BuildPause()
        {
            var rt = Rect("Szunet", root, Vector2.zero, Vector2.one, new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.zero);
            pause = rt.gameObject;
            var bg = rt.gameObject.AddComponent<Image>();
            bg.color = new Color(0.02f, 0.03f, 0.08f, 0.72f);
            var c = new Vector2(0.5f, 0.5f);
            Label(rt, "Cim", serif, 72, Gold, TextAnchor.MiddleCenter, c, c, c, new Vector2(0, 80), new Vector2(1000, 100), "Szünet");
            Label(rt, "Szoveg", sans, 26, Cream, TextAnchor.MiddleCenter, c, c, c, new Vector2(0, -10), new Vector2(1000, 60), "Kattints a folytatáshoz");
            Label(rt, "Ujra", sans, 20, Dim, TextAnchor.MiddleCenter, c, c, c, new Vector2(0, -70), new Vector2(1000, 40), "R – újrakezdés");
        }

        void BuildEnding()
        {
            var rt = Rect("Vege", root, Vector2.zero, Vector2.one, new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.zero);
            ending = rt.gameObject;
            endGroup = ending.AddComponent<CanvasGroup>();
            var bg = rt.gameObject.AddComponent<Image>();
            bg.sprite = Gradient();
            bg.raycastTarget = false;
            var c = new Vector2(0.5f, 0.5f);
            endTitle = Label(rt, "Cim", serif, 76, Gold, TextAnchor.MiddleCenter, c, c, c, new Vector2(0, 170), new Vector2(1700, 110), "Csillagrév ma éjjel is világos.");
            Label(rt, "Al", serifItalic, 32, Cream, TextAnchor.MiddleCenter, c, c, c, new Vector2(0, 90), new Vector2(1500, 50), "Kongott az esti harang – az ablakokban kigyúltak a fények.");
            endStats = Label(rt, "Stat", sans, 28, Cream, TextAnchor.UpperCenter, c, c, c, new Vector2(0, -70), new Vector2(1200, 200));
            endPrompt = Label(rt, "Ujra", serif, 30, Gold, TextAnchor.MiddleCenter, c, c, c, new Vector2(0, -230), new Vector2(1200, 50), "Kattints vagy nyomd meg az R-t az újrakezdéshez");
        }

        // ------------------------------------------------------------ nyilvános
        public void ShowIntro() { intro.SetActive(true); hud.SetActive(false); }
        public void HideIntro() { intro.SetActive(false); hud.SetActive(true); }
        public void ShowPause(bool p) { pause.SetActive(p); }

        public void Toast(string title, string sub)
        {
            toastTitle.text = title;
            toastSub.text = sub ?? "";
            toastT = 0f;
        }

        public void ShowEnding(float time, int shards, int shardTotal, int hayDives)
        {
            hud.SetActive(false);
            ending.SetActive(true);
            endGroup.alpha = 0f;
            endT = 0f;
            int m = Mathf.FloorToInt(time / 60f), s = Mathf.FloorToInt(time % 60f);
            endStats.text =
                $"Idő: <color=#FFCC73>{m:00}:{s:00}</color>\n" +
                $"Csillagszilánkok: <color=#FFCC73>{shards}/{shardTotal}</color>\n" +
                $"Ugrás a szénába: <color=#FFCC73>{hayDives}</color>";
        }

        // ------------------------------------------------------------ frissítés
        void Update()
        {
            var gm = GameManager.I;
            if (intro.activeSelf)
            {
                float a = 0.55f + 0.45f * Mathf.Sin(Time.unscaledTime * 3f);
                introPrompt.color = new Color(Gold.r, Gold.g, Gold.b, a);
            }
            if (ending.activeSelf)
            {
                endT += Time.unscaledDeltaTime;
                endGroup.alpha = Mathf.Clamp01(endT / 1.5f);
                EndShown = endT > 1.5f;
                endPrompt.color = new Color(Gold.r, Gold.g, Gold.b, 0.55f + 0.45f * Mathf.Sin(Time.unscaledTime * 3f));
            }
            if (toastT >= 0f)
            {
                toastT += Time.unscaledDeltaTime;
                float a = Mathf.Clamp01(toastT / 0.35f) * Mathf.Clamp01((5.2f - toastT) / 0.8f);
                toastGroup.alpha = a;
                if (toastT > 5.2f) toastT = -1f;
            }
            if (!hud.activeSelf || gm == null) return;

            // feladat
            switch (gm.Phase)
            {
                case GamePhase.FindFlame:
                    objectiveTitle.text = "Gyújts lángot";
                    objectiveText.text = "A kovácsműhely kohójánál meggyújthatod a lámpásodat.";
                    break;
                case GamePhase.LightLanterns:
                    objectiveTitle.text = $"Gyújtsd meg a tetőlámpásokat  {gm.LanternsLit}/{gm.LanternCount}";
                    objectiveText.text = "Mássz fel a háztetőkre, kéményekre és a kapura.";
                    break;
                case GamePhase.RingBell:
                    objectiveTitle.text = "Kongasd meg az esti harangot";
                    objectiveText.text = "A harangtorony bejárata a főtér felől nyílik.";
                    break;
            }
            string dots = "";
            for (int i = 0; i < gm.LanternCount; i++) dots += i < gm.LanternsLit ? "<color=#FFCC73>●</color>" : "<color=#FFFFFF55>○</color>";
            countersText.text = $"Lámpások  {dots}\nCsillagszilánk  <color=#9AD8FF>{gm.ShardsFound}/{gm.ShardCount}</color>";
            int mm = Mathf.FloorToInt(gm.PlayTime / 60f), ss = Mathf.FloorToInt(gm.PlayTime % 60f);
            timeText.text = $"{mm:00}:{ss:00}";

            // interakció
            var p = gm.player;
            bool has = p && p.Focus != null && !gm.Paused;
            promptBox.SetActive(has);
            if (has) promptText.text = p.Focus.Prompt;
            blockedText.text = (!has && p && p.FocusBlockedText != null) ? p.FocusBlockedText : "";

            UpdateMarkers(gm);
        }

        void UpdateMarkers(GameManager gm)
        {
            gm.CollectTargets(targets);
            var c = cam ? cam : Camera.main;
            Vector2 canvasSize = root.rect.size;
            Vector3 playerPos = gm.player ? gm.player.transform.position : Vector3.zero;
            bool showAll = !(gm.cam && gm.cam.CurrentMode != ThirdPersonCamera.Mode.Follow);
            for (int i = 0; i < markers.Count; i++)
            {
                var m = markers[i];
                if (!showAll || i >= targets.Count || c == null) { m.rt.gameObject.SetActive(false); continue; }
                var (pos, label, color) = targets[i];
                float dist = Vector3.Distance(playerPos, pos);
                Vector3 sp = c.WorldToViewportPoint(pos);
                bool behind = sp.z < 0f;
                if (behind) { sp.x = 1f - sp.x; sp.y = 1f - sp.y; }
                bool off = behind || sp.x < 0.03f || sp.x > 0.97f || sp.y < 0.05f || sp.y > 0.95f;
                if (off)
                {
                    // képernyőszélre vetítve
                    Vector2 d = new Vector2(sp.x - 0.5f, sp.y - 0.5f);
                    if (behind && d.sqrMagnitude < 1e-4f) d = Vector2.down;
                    float k = 0.45f / Mathf.Max(Mathf.Abs(d.x), Mathf.Abs(d.y) * (canvasSize.x / Mathf.Max(1, canvasSize.y)) + 1e-4f);
                    d *= Mathf.Min(k, 10f);
                    sp.x = Mathf.Clamp(0.5f + d.x, 0.04f, 0.96f);
                    sp.y = Mathf.Clamp(0.5f + d.y, 0.07f, 0.93f);
                }
                m.rt.gameObject.SetActive(true);
                m.rt.anchoredPosition = new Vector2(sp.x * canvasSize.x, sp.y * canvasSize.y);
                float near = Mathf.Clamp01((dist - 3f) / 6f);
                m.diamond.color = new Color(color.r, color.g, color.b, (off ? 0.75f : 0.95f) * Mathf.Max(0.25f, near));
                m.label.text = dist < 4f ? "" : $"{label}  {Mathf.RoundToInt(dist)} m";
                m.label.color = new Color(Cream.r, Cream.g, Cream.b, off ? 0.6f : 0.9f);
                m.rt.localScale = Vector3.one * (off ? 0.85f : 1f);
            }
        }
    }
}
