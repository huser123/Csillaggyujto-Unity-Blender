using UnityEngine;

namespace Csillagrev
{
    /// <summary>Hangok: effektek, háttérzaj és zene (a hangfájlok Eszkozok/hangok.py-ból).</summary>
    public class GameAudio : MonoBehaviour
    {
        public static GameAudio I;
        public AudioClip[] steps;
        public AudioClip jump, land, grab, ignite, bell, shard, hay, viewpoint, click, ambience, music;
        AudioSource sfx, amb, mus;

        void Awake()
        {
            I = this;
            sfx = gameObject.AddComponent<AudioSource>();
            sfx.playOnAwake = false;
            amb = gameObject.AddComponent<AudioSource>();
            amb.loop = true; amb.playOnAwake = false; amb.volume = 0.0f;
            mus = gameObject.AddComponent<AudioSource>();
            mus.loop = true; mus.playOnAwake = false; mus.volume = 0.0f;
        }

        public void StartAmbience()
        {
            if (ambience && !amb.isPlaying) { amb.clip = ambience; amb.Play(); }
            if (music && !mus.isPlaying) { mus.clip = music; mus.Play(); }
            targetAmb = 0.55f; targetMus = 0.32f;
        }

        float targetAmb, targetMus;
        void Update()
        {
            amb.volume = Mathf.MoveTowards(amb.volume, targetAmb, Time.unscaledDeltaTime * 0.25f);
            mus.volume = Mathf.MoveTowards(mus.volume, targetMus, Time.unscaledDeltaTime * 0.12f);
        }

        public void DuckMusic(float level) { targetMus = level; }

        public static void Play2D(AudioClip clip, float volume = 1f, float pitch = 1f)
        {
            if (I == null || clip == null) return;
            I.sfx.pitch = pitch;
            I.sfx.PlayOneShot(clip, volume);
        }

        public static void Play3D(AudioClip clip, Vector3 pos, float volume = 1f)
        {
            if (clip == null) return;
            var go = new GameObject("Hang");
            go.transform.position = pos;
            var s = go.AddComponent<AudioSource>();
            s.clip = clip;
            s.volume = volume;
            s.spatialBlend = 0.85f;
            s.minDistance = 4f;
            s.maxDistance = 60f;
            s.rolloffMode = AudioRolloffMode.Linear;
            s.Play();
            Destroy(go, clip.length + 0.2f);
        }

        public void Step(float volume)
        {
            if (steps == null || steps.Length == 0) return;
            Play2D(steps[Random.Range(0, steps.Length)], volume, Random.Range(0.9f, 1.1f));
        }
    }
}
