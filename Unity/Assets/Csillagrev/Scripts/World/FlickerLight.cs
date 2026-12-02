using UnityEngine;

namespace Csillagrev
{
    /// <summary>Tűz-szerű fényvibrálás.</summary>
    [RequireComponent(typeof(Light))]
    public class FlickerLight : MonoBehaviour
    {
        public float baseIntensity = 2.5f;
        public float amount = 0.9f;
        public float speed = 7f;
        Light l;
        float seed;
        void Awake() { l = GetComponent<Light>(); seed = Random.value * 50f; }
        void Update()
        {
            float n = Mathf.PerlinNoise(seed, Time.time * speed) - 0.5f;
            l.intensity = baseIntensity + n * 2f * amount;
        }
    }
}
