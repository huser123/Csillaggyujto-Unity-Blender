using System.Collections.Generic;
using UnityEngine;

namespace Csillagrev
{
    /// <summary>
    /// Procedurális animáció a Blenderben tagolt figurához (nincs csontváz).
    /// Minden testrészt a játékos jobb (pitch) és előre (roll) tengelye körül
    /// forgatunk; a tengelyeket a kiinduló pózban a szülő terébe számoljuk át,
    /// így az FBX-tengelykonverziótól függetlenül helyes.
    /// Pozitív pitch: a lefelé lógó végtag hátra lendül, a törzs előre dől.
    /// </summary>
    public class PlayerAnimator : MonoBehaviour
    {
        public Transform model;   // a modell gyökere (Visual)

        class Part
        {
            public Transform t;
            public Quaternion baseRot;
            public Vector3 rightAxis, fwdAxis;
            public float pitch, roll;   // aktuális (simított) szögek
        }

        readonly Dictionary<string, Part> parts = new Dictionary<string, Part>();
        PlayerController pc;
        Transform hips, lamp;
        Vector3 hipsBase;
        Quaternion lampRelRoot;
        Renderer[] lampRenderers;
        Material lampGlassLit;
        float phase, breath, landBob;
        Vector3 lastPos;

        static readonly string[] Names =
        {
            "Hips", "Torso", "Head", "ArmUpper_L", "ArmLower_L", "ArmUpper_R", "ArmLower_R",
            "LegUpper_L", "LegLower_L", "LegUpper_R", "LegLower_R"
        };

        void Start()
        {
            pc = GetComponent<PlayerController>();
            if (!model) model = transform;
            foreach (var n in Names)
            {
                var t = FindDeep(model, n);
                if (!t) continue;
                var p = new Part { t = t, baseRot = t.localRotation };
                p.rightAxis = t.parent.InverseTransformDirection(transform.right).normalized;
                p.fwdAxis = t.parent.InverseTransformDirection(transform.forward).normalized;
                parts[n] = p;
            }
            hips = parts.ContainsKey("Hips") ? parts["Hips"].t : null;
            if (hips) hipsBase = hips.localPosition;
            lamp = FindDeep(model, "HandLamp");
            if (lamp) lampRelRoot = Quaternion.Inverse(transform.rotation) * lamp.rotation;
            lastPos = transform.position;
        }

        static Transform FindDeep(Transform root, string name)
        {
            if (root.name == name) return root;
            foreach (Transform c in root)
            {
                var r = FindDeep(c, name);
                if (r) return r;
            }
            return null;
        }

        public void SetLampGlow(bool on)
        {
            if (!lamp) return;
            foreach (var r in lamp.GetComponentsInChildren<Renderer>())
            {
                var mats = r.sharedMaterials;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (mats[i] && mats[i].name.StartsWith("M_PlayerLanternGlass"))
                    {
                        if (lampGlassLit == null)
                        {
                            lampGlassLit = new Material(mats[i]);
                            lampGlassLit.EnableKeyword("_EMISSION");
                            lampGlassLit.SetColor("_BaseColor", new Color(1f, 0.85f, 0.6f));
                            lampGlassLit.SetColor("_EmissionColor", new Color(1f, 0.6f, 0.25f) * 5f);
                        }
                        if (on) mats[i] = lampGlassLit;
                    }
                }
                r.sharedMaterials = mats;
            }
        }

        void LateUpdate()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f || pc == null) return;
            Vector3 moved = transform.position - lastPos;
            lastPos = transform.position;
            float hspeed = new Vector3(moved.x, 0, moved.z).magnitude / dt;
            breath += dt;

            // célszögek
            float tL = 0, kL = 0, tR = 0, kR = 0;          // comb, térd
            float aL = 0, eL = 0, aR = 0, eR = 0;          // felkar, alkar (pitch)
            float aLr = 6, aRr = -6;                        // felkar roll (kifelé)
            float torso = 0, head = 0, torsoRoll = 0;
            float bob = 0;

            switch (pc.CurrentState)
            {
                case PlayerController.State.Ground:
                {
                    float run = Mathf.Clamp01((hspeed - 3.2f) / 3.6f);
                    float walk = Mathf.Clamp01(hspeed / 3.0f);
                    float stride = Mathf.Lerp(1.05f, 1.6f, run);
                    phase += hspeed * dt / stride * Mathf.PI;
                    float s = Mathf.Sin(phase);
                    float c = Mathf.Cos(phase);
                    float legAmp = Mathf.Lerp(28f, 48f, run) * walk;
                    tL = -s * legAmp; tR = s * legAmp;
                    kL = Mathf.Max(0, c) * Mathf.Lerp(30f, 75f, run) * walk + 4f;
                    kR = Mathf.Max(0, -c) * Mathf.Lerp(30f, 75f, run) * walk + 4f;
                    float armAmp = Mathf.Lerp(22f, 50f, run) * walk;
                    aL = s * armAmp; aR = -s * armAmp;
                    eL = -Mathf.Lerp(12f, 75f, run) * walk - 8f;
                    eR = -Mathf.Lerp(12f, 75f, run) * walk - 8f;
                    torso = Mathf.Lerp(2f, 14f, run) * walk + Mathf.Sin(breath * 1.6f) * 1.2f * (1 - walk);
                    head = -torso * 0.6f;
                    bob = -Mathf.Abs(s) * Mathf.Lerp(0.03f, 0.07f, run) * walk;
                    torsoRoll = c * 3f * walk;
                    if (hspeed < 0.2f)
                    {
                        aLr = 8 + Mathf.Sin(breath * 1.6f) * 1.5f; aRr = -8;
                    }
                    break;
                }
                case PlayerController.State.Air:
                {
                    float vy = pc.Velocity.y;
                    float fall = Mathf.Clamp01(-vy / 14f);
                    tL = -45f; kL = 60f; tR = 18f; kR = 35f;
                    aL = Mathf.Lerp(-40f, -150f, fall); aR = Mathf.Lerp(-25f, -140f, fall);
                    eL = -35f; eR = -35f;
                    aLr = Mathf.Lerp(25f, 40f, fall); aRr = -Mathf.Lerp(25f, 40f, fall);
                    torso = Mathf.Lerp(8f, -6f, fall);
                    break;
                }
                case PlayerController.State.Climb:
                {
                    Vector2 ci = pc.ClimbInput;
                    float ph = pc.ClimbPhase;
                    float s = Mathf.Sin(ph);
                    aL = -150f + s * 22f; aR = -150f - s * 22f;
                    eL = -35f - Mathf.Max(0, -s) * 40f; eR = -35f - Mathf.Max(0, s) * 40f;
                    aLr = 22f; aRr = -22f;
                    tL = -38f - s * 26f; tR = -38f + s * 26f;
                    kL = 70f + s * 25f; kR = 70f - s * 25f;
                    torso = -6f;
                    head = -18f;
                    torsoRoll = ci.x * 6f;
                    break;
                }
                case PlayerController.State.Mantle:
                {
                    float t = pc.MantleProgress;
                    float up = Mathf.Sin(t * Mathf.PI);
                    aL = Mathf.Lerp(-160f, -20f, t); aR = aL;
                    eL = -40f * up; eR = eL;
                    tL = -80f * up; kL = 100f * up; tR = -50f * up; kR = 80f * up;
                    torso = 25f * up;
                    break;
                }
                case PlayerController.State.Hay:
                {
                    tL = tR = -80f; kL = kR = 110f; aL = aR = -60f; torso = 35f;
                    break;
                }
            }

            // érkezés: guggolás
            float imp = pc.LandImpact;
            if (imp > 0f)
            {
                tL += -45f * imp; tR += -45f * imp; kL += 80f * imp; kR += 80f * imp;
                torso += 25f * imp;
                bob -= 0.35f * imp;
            }
            // interakció: jobb kéz a lámpással előre-fel
            float g = Mathf.Sin(pc.InteractGesture * Mathf.PI);
            if (g > 0f) { aR = Mathf.Lerp(aR, -105f, g); eR = Mathf.Lerp(eR, -25f, g); }
            // ha ég a lámpás és állunk, kissé előre tartjuk
            if (pc.LampLit && pc.CurrentState == PlayerController.State.Ground && hspeed < 0.3f)
                eR = Mathf.Min(eR, -20f);

            float k = 1f - Mathf.Exp(-16f * dt);
            Apply("LegUpper_L", tL, 0, k); Apply("LegLower_L", kL, 0, k);
            Apply("LegUpper_R", tR, 0, k); Apply("LegLower_R", kR, 0, k);
            Apply("ArmUpper_L", aL, -aLr, k); Apply("ArmLower_L", eL, 0, k);
            Apply("ArmUpper_R", aR, -aRr, k); Apply("ArmLower_R", eR, 0, k);
            Apply("Torso", torso, torsoRoll, k); Apply("Head", head, 0, k);
            Apply("Hips", 0, -torsoRoll * 0.5f, k);

            landBob = Mathf.Lerp(landBob, bob, k);
            if (hips) hips.localPosition = hipsBase + hips.parent.InverseTransformDirection(Vector3.up) * landBob;
            // a lámpás mindig függőlegesen lóg
            if (lamp) lamp.rotation = Quaternion.Slerp(lamp.rotation, transform.rotation * lampRelRoot, 1f - Mathf.Exp(-10f * dt));
        }

        void Apply(string name, float pitch, float roll, float k)
        {
            if (!parts.TryGetValue(name, out var p)) return;
            p.pitch = Mathf.Lerp(p.pitch, pitch, k);
            p.roll = Mathf.Lerp(p.roll, roll, k);
            p.t.localRotation = Quaternion.AngleAxis(p.pitch, p.rightAxis) * Quaternion.AngleAxis(p.roll, p.fwdAxis) * p.baseRot;
        }
    }
}
