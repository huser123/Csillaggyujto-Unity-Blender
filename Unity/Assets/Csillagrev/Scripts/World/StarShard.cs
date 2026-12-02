using System.Collections.Generic;
using UnityEngine;

namespace Csillagrev
{
    /// <summary>Gyűjthető csillagszilánk: forog, lebeg, érintésre felvehető.</summary>
    public class StarShard : MonoBehaviour
    {
        public static readonly List<StarShard> All = new List<StarShard>();
        public bool Collected { get; private set; }
        Transform visual;
        Vector3 basePos;
        float seed;
        Light glow;

        public Vector3 Point => transform.position + Vector3.up * 0.5f;

        void OnEnable() { All.Add(this); }
        void OnDisable() { All.Remove(this); }

        void Start()
        {
            visual = transform.childCount > 0 ? transform.GetChild(0) : transform;
            basePos = visual.position;
            seed = Random.value * 10f;
            var go = new GameObject("Feny");
            go.transform.SetParent(transform, false);
            go.transform.position = transform.position + Vector3.up * 0.5f;
            glow = go.AddComponent<Light>();
            glow.type = LightType.Point;
            glow.color = new Color(0.5f, 0.8f, 1f);
            glow.range = 2.5f;
            glow.intensity = 1.2f;
            glow.shadows = LightShadows.None;
            glow.renderMode = LightRenderMode.ForceVertex;
        }

        void Update()
        {
            if (Collected) return;
            visual.position = basePos + Vector3.up * (Mathf.Sin(Time.time * 2f + seed) * 0.08f);
            visual.Rotate(Vector3.up, 90f * Time.deltaTime, Space.World);
        }

        public void Collect()
        {
            if (Collected) return;
            Collected = true;
            GameAudio.Play2D(GameAudio.I ? GameAudio.I.shard : null, 0.9f);
            gameObject.SetActive(false);
            GameManager.I.OnShardCollected(this);
        }
    }
}
