using UnityEngine;

namespace Csillagrev
{
    /// <summary>Egyszerű kamerarázás (érkezés, harangszó).</summary>
    public class CameraShake : MonoBehaviour
    {
        public static CameraShake I;
        float amp, time, total;
        public Vector3 Offset { get; private set; }
        void Awake() { I = this; }
        public void Shake(float amplitude, float duration)
        {
            amp = Mathf.Max(amp * (time / Mathf.Max(total, 0.01f)), amplitude);
            time = total = duration;
        }
        void LateUpdate()
        {
            if (time <= 0f) { Offset = Vector3.zero; return; }
            time -= Time.deltaTime;
            float k = Mathf.Clamp01(time / total);
            float t = Time.time * 35f;
            Offset = new Vector3(Mathf.PerlinNoise(t, 0) - 0.5f, Mathf.PerlinNoise(0, t) - 0.5f, 0) * 2f * amp * k;
        }
    }
}
