using System.Collections;
using UnityEngine;

namespace Csillagrev
{
    /// <summary>Csillagos égbolt: kis négyszögek egy nagy gömb felső felén, a kamerát követve.
    /// A harangszó után egyenként tűnnek fel.</summary>
    [RequireComponent(typeof(MeshFilter), typeof(MeshRenderer))]
    public class StarField : MonoBehaviour
    {
        public int count = 900;
        public float radius = 850f;
        public Material material;
        Mesh mesh;
        Color[] colors;
        float[] appear;
        float revealT = -1f;

        void Awake()
        {
            var rnd = new System.Random(1848);
            var verts = new Vector3[count * 4];
            var tris = new int[count * 6];
            colors = new Color[count * 4];
            appear = new float[count];
            for (int i = 0; i < count; i++)
            {
                // egyenletes eloszlás a felső féltekén, a horizont közelében ritkábban
                float u = (float)rnd.NextDouble();
                float v = (float)rnd.NextDouble();
                float y = Mathf.Lerp(0.08f, 1f, Mathf.Pow(u, 0.8f));
                float th = v * Mathf.PI * 2f;
                float r = Mathf.Sqrt(1f - y * y);
                Vector3 dir = new Vector3(r * Mathf.Cos(th), y, r * Mathf.Sin(th));
                Vector3 c = dir * radius;
                Vector3 a = Vector3.Cross(dir, Vector3.up).sqrMagnitude < 1e-4 ? Vector3.right : Vector3.Cross(dir, Vector3.up).normalized;
                Vector3 b = Vector3.Cross(dir, a).normalized;
                float s = Mathf.Lerp(0.9f, 2.6f, Mathf.Pow((float)rnd.NextDouble(), 3f));
                verts[i * 4 + 0] = c + (-a - b) * s;
                verts[i * 4 + 1] = c + (a - b) * s;
                verts[i * 4 + 2] = c + (a + b) * s;
                verts[i * 4 + 3] = c + (-a + b) * s;
                tris[i * 6 + 0] = i * 4; tris[i * 6 + 1] = i * 4 + 2; tris[i * 6 + 2] = i * 4 + 1;
                tris[i * 6 + 3] = i * 4; tris[i * 6 + 4] = i * 4 + 3; tris[i * 6 + 5] = i * 4 + 2;
                appear[i] = (float)rnd.NextDouble();
            }
            mesh = new Mesh { name = "Csillagok" };
            mesh.vertices = verts;
            mesh.triangles = tris;
            mesh.colors = colors;
            mesh.bounds = new Bounds(Vector3.zero, Vector3.one * radius * 3f);
            GetComponent<MeshFilter>().sharedMesh = mesh;
            var mr = GetComponent<MeshRenderer>();
            if (material) mr.sharedMaterial = material;
            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            mr.receiveShadows = false;
            mr.enabled = false;
        }

        public void Reveal()
        {
            GetComponent<MeshRenderer>().enabled = true;
            revealT = 0f;
        }

        void LateUpdate()
        {
            var cam = Camera.main;
            if (cam) transform.position = cam.transform.position;
            if (revealT < 0f) return;
            revealT += Time.deltaTime / 7f;
            float tw = Time.time;
            for (int i = 0; i < count; i++)
            {
                float k = Mathf.Clamp01((revealT - appear[i] * 0.8f) * 5f);
                float twinkle = 0.75f + 0.25f * Mathf.Sin(tw * (1.5f + appear[i] * 3f) + i);
                Color c = new Color(0.85f, 0.9f, 1f) * (k * twinkle * 1.6f);
                c.a = 1f;
                colors[i * 4] = colors[i * 4 + 1] = colors[i * 4 + 2] = colors[i * 4 + 3] = c;
            }
            mesh.colors = colors;
        }
    }
}
