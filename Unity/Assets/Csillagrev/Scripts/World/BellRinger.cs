using System.Collections;
using UnityEngine;

namespace Csillagrev
{
    /// <summary>Az esti harang: a hat lámpás után megkongatható, ez zárja a játékot.</summary>
    public class BellRinger : Interactable
    {
        public Transform bell;   // a harang forgáspontja (MK_Bell)
        bool rung;
        Quaternion baseRot;

        public override bool CanInteract => !rung && GameManager.I != null && GameManager.I.Phase == GamePhase.RingBell;
        public override string Prompt => "Az esti harang megkongatása";
        public override string BlockedPrompt
        {
            get
            {
                if (rung || GameManager.I == null) return null;
                if (GameManager.I.Phase == GamePhase.RingBell) return null;
                return $"Előbb gyújtsd meg mind a {GameManager.I.LanternCount} tetőlámpást ({GameManager.I.LanternsLit}/{GameManager.I.LanternCount})";
            }
        }

        void Start() { if (bell) baseRot = bell.localRotation; }

        public override void Interact(PlayerController player)
        {
            if (!CanInteract) return;
            rung = true;
            player.PlayInteractGesture();
            StartCoroutine(Swing());
            GameManager.I.OnBellRung();
        }

        IEnumerator Swing()
        {
            float t = 0f;
            int strikes = 0;
            float[] strikeTimes = { 0.35f, 2.2f, 4.05f };
            Vector3 axis = bell ? bell.parent.InverseTransformDirection(Vector3.right) : Vector3.right;
            while (t < 9f)
            {
                t += Time.deltaTime;
                float amp = 28f * Mathf.Clamp01(t / 0.6f) * Mathf.Clamp01((9f - t) / 4f);
                float a = Mathf.Sin(t * Mathf.PI / 0.93f) * amp;
                if (bell) bell.localRotation = Quaternion.AngleAxis(a, axis) * baseRot;
                if (strikes < strikeTimes.Length && t >= strikeTimes[strikes])
                {
                    strikes++;
                    GameAudio.Play2D(GameAudio.I ? GameAudio.I.bell : null, 1f);
                    if (CameraShake.I) CameraShake.I.Shake(0.15f, 0.5f);
                }
                yield return null;
            }
            if (bell) bell.localRotation = baseRot;
        }
    }
}
