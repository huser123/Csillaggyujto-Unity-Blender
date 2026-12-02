using UnityEngine;

namespace Csillagrev
{
    /// <summary>Tetőlámpás: a játékos lámpásáról meggyújtható.</summary>
    public class Lantern : Interactable
    {
        public Color flameColor = new Color(1f, 0.62f, 0.25f);
        public bool IsLit { get; private set; }
        public int Index;

        Renderer glassRenderer;
        int glassSlot = -1;
        Material litMaterial;
        Light lightSource;
        float flickerSeed;

        public override Vector3 Point => transform.position + Vector3.up * 1.55f;
        public override bool CanInteract => !IsLit && GameManager.I != null && GameManager.I.Phase == GamePhase.LightLanterns;
        public override string Prompt => "Lámpás meggyújtása";
        public override string BlockedPrompt
        {
            get
            {
                if (IsLit) return null;
                if (GameManager.I != null && GameManager.I.Phase == GamePhase.FindFlame)
                    return "Ehhez láng kell – a kovácsműhely kohójánál gyújthatsz";
                return null;
            }
        }

        void Awake()
        {
            flickerSeed = Random.value * 100f;
            foreach (var r in GetComponentsInChildren<Renderer>())
            {
                var mats = r.sharedMaterials;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (mats[i] != null && mats[i].name.StartsWith("M_BeaconGlass"))
                    {
                        glassRenderer = r;
                        glassSlot = i;
                    }
                }
            }
        }

        public override void Interact(PlayerController player)
        {
            if (!CanInteract) return;
            Light(true);
            player.PlayInteractGesture();
            GameManager.I.OnLanternLit(this);
        }

        public void Light(bool withEffects)
        {
            if (IsLit) return;
            IsLit = true;
            if (glassRenderer != null && glassSlot >= 0)
            {
                var mats = glassRenderer.sharedMaterials;
                litMaterial = new Material(mats[glassSlot]);
                litMaterial.name = "M_BeaconGlass_Lit";
                litMaterial.EnableKeyword("_EMISSION");
                litMaterial.SetColor("_BaseColor", new Color(1f, 0.85f, 0.6f));
                litMaterial.SetColor("_EmissionColor", flameColor * 6f);
                mats[glassSlot] = litMaterial;
                glassRenderer.sharedMaterials = mats;
            }
            var go = new GameObject("Lang");
            go.transform.SetParent(transform, false);
            go.transform.position = transform.position + Vector3.up * 1.58f;
            lightSource = go.AddComponent<Light>();
            lightSource.type = LightType.Point;
            lightSource.color = flameColor;
            lightSource.range = 11f;
            lightSource.intensity = 0f;
            lightSource.shadows = LightShadows.None;
            if (withEffects) GameAudio.Play3D(GameAudio.I ? GameAudio.I.ignite : null, Point, 1f);
        }

        void Update()
        {
            if (lightSource == null) return;
            float n = Mathf.PerlinNoise(flickerSeed, Time.time * 6f);
            float target = 3.2f + n * 1.4f;
            lightSource.intensity = Mathf.MoveTowards(lightSource.intensity, target, Time.deltaTime * 6f);
            if (litMaterial != null)
                litMaterial.SetColor("_EmissionColor", flameColor * (4.5f + n * 3f));
        }
    }
}
