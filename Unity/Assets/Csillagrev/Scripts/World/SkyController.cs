using System.Collections;
using UnityEngine;
using UnityEngine.Rendering;

namespace Csillagrev
{
    /// <summary>
    /// Napállás, égbolt, köd és szórt fény. A meggyújtott lámpások arányában
    /// ereszkedik a nap; a harangszó után beesteledik, kigyulladnak az ablakok
    /// és feltűnnek a csillagok.
    /// </summary>
    public class SkyController : MonoBehaviour
    {
        public Light sun;
        public Material skyboxTemplate;
        public Material windowGlass;     // M_WindowGlass (közös anyag)
        public Material streetLampGlass; // M_LampGlass
        public StarField stars;

        [Header("Alkony (0) → szürkület (1)")]
        public Gradient sunColor;
        public AnimationCurve sunIntensity = AnimationCurve.Linear(0, 1.35f, 1, 0.55f);
        public float sunElevStart = 14f, sunElevEnd = 3.5f, sunAzimuth = 248f;

        Material sky;
        float progress, shown;
        float night;           // 0 = alkony, 1 = éj
        Color windowTarget = Color.black, windowCur = Color.black;

        static readonly Color SkyDusk = new Color(0.45f, 0.52f, 0.72f);
        static readonly Color EquatorDusk = new Color(0.78f, 0.55f, 0.42f);
        static readonly Color GroundDusk = new Color(0.22f, 0.19f, 0.18f);
        static readonly Color SkyNight = new Color(0.10f, 0.14f, 0.28f);
        static readonly Color EquatorNight = new Color(0.10f, 0.11f, 0.20f);
        static readonly Color GroundNight = new Color(0.05f, 0.05f, 0.08f);
        static readonly Color FogDusk = new Color(0.80f, 0.60f, 0.52f);
        static readonly Color FogLate = new Color(0.55f, 0.40f, 0.45f);
        static readonly Color FogNight = new Color(0.07f, 0.09f, 0.17f);

        void Awake()
        {
            if (skyboxTemplate)
            {
                sky = new Material(skyboxTemplate);
                RenderSettings.skybox = sky;
            }
            if (sun) RenderSettings.sun = sun;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            if (windowGlass) windowGlass.SetColor("_EmissionColor", Color.black);
            if (streetLampGlass) streetLampGlass.SetColor("_EmissionColor", Color.black);
            if (sunColor == null || sunColor.colorKeys.Length < 2)
            {
                sunColor = new Gradient();
                sunColor.SetKeys(
                    new[] { new GradientColorKey(new Color(1f, 0.78f, 0.55f), 0f), new GradientColorKey(new Color(1f, 0.55f, 0.32f), 0.6f), new GradientColorKey(new Color(0.95f, 0.38f, 0.28f), 1f) },
                    new[] { new GradientAlphaKey(1, 0), new GradientAlphaKey(1, 1) });
            }
            Apply(true);
        }

        public void SetProgress(float p) { progress = Mathf.Clamp01(p); }

        public void Nightfall() { StartCoroutine(NightRoutine()); }

        IEnumerator NightRoutine()
        {
            float t = 0;
            while (t < 1f)
            {
                t += Time.deltaTime / 6f;
                night = Mathf.SmoothStep(0, 1, t);
                yield return null;
            }
            night = 1f;
        }

        public void LightWindows()
        {
            windowTarget = new Color(1f, 0.66f, 0.32f) * 2.4f;
            if (stars) stars.Reveal();
        }

        void Update() { Apply(false); }

        void Apply(bool instant)
        {
            shown = instant ? progress : Mathf.MoveTowards(shown, progress, Time.deltaTime * 0.08f);
            float p = shown;
            if (sun)
            {
                float elev = Mathf.Lerp(sunElevStart, sunElevEnd, p);
                // éjjel a „nap” holdfénnyé válik: magasabbra kerül, kékes, halvány
                float moonElev = 38f;
                float e = Mathf.Lerp(elev, moonElev, night);
                float az = Mathf.Lerp(sunAzimuth, sunAzimuth - 150f, night);
                sun.transform.rotation = Quaternion.Euler(e, az, 0);
                Color dusk = sunColor.Evaluate(p);
                sun.color = Color.Lerp(dusk, new Color(0.55f, 0.66f, 1f), night);
                sun.intensity = Mathf.Lerp(sunIntensity.Evaluate(p), 0.32f, night);
                sun.shadowStrength = Mathf.Lerp(0.85f, 0.6f, night);
            }
            Color skyC = Color.Lerp(SkyDusk, SkyDusk * 0.75f, p);
            Color eqC = Color.Lerp(EquatorDusk, EquatorDusk * 0.8f, p);
            Color grC = GroundDusk;
            RenderSettings.ambientSkyColor = Color.Lerp(skyC, SkyNight, night);
            RenderSettings.ambientEquatorColor = Color.Lerp(eqC, EquatorNight, night);
            RenderSettings.ambientGroundColor = Color.Lerp(grC, GroundNight, night);
            var sh = new SphericalHarmonicsL2();
            sh.AddAmbientLight(RenderSettings.ambientEquatorColor * 0.9f);
            sh.AddDirectionalLight(Vector3.up, RenderSettings.ambientSkyColor * 0.9f, 1f);
            sh.AddDirectionalLight(Vector3.down, RenderSettings.ambientGroundColor * 0.6f, 1f);
            RenderSettings.ambientProbe = sh;
            RenderSettings.fogColor = Color.Lerp(Color.Lerp(FogDusk, FogLate, p), FogNight, night);
            RenderSettings.fogStartDistance = Mathf.Lerp(70f, 50f, night);
            RenderSettings.fogEndDistance = Mathf.Lerp(520f, 380f, night);
            if (sky)
            {
                sky.SetFloat("_Exposure", Mathf.Lerp(Mathf.Lerp(1.25f, 0.95f, p), 0.12f, night));
                sky.SetFloat("_AtmosphereThickness", Mathf.Lerp(1.35f, 0.7f, night));
                sky.SetColor("_SkyTint", Color.Lerp(new Color(0.55f, 0.5f, 0.6f), new Color(0.25f, 0.3f, 0.55f), night));
                sky.SetColor("_GroundColor", Color.Lerp(new Color(0.42f, 0.36f, 0.36f), new Color(0.05f, 0.06f, 0.1f), night));
                sky.SetFloat("_SunSize", Mathf.Lerp(0.05f, 0.02f, night));
            }
            windowCur = Color.Lerp(windowCur, windowTarget, Time.deltaTime * 0.8f);
            if (windowGlass) windowGlass.SetColor("_EmissionColor", windowCur);
            if (streetLampGlass) streetLampGlass.SetColor("_EmissionColor", windowCur * 1.6f);
        }

        void OnDestroy()
        {
            // a közös anyagok alapállapotba (szerkesztőben ne maradjon kigyulladva)
            if (windowGlass) windowGlass.SetColor("_EmissionColor", Color.black);
            if (streetLampGlass) streetLampGlass.SetColor("_EmissionColor", Color.black);
        }
    }
}
