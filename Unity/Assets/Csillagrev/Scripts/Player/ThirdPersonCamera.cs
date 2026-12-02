using UnityEngine;

namespace Csillagrev
{
    /// <summary>
    /// Harmadik személyű, ütközésérzékeny kamera.
    /// Módok: Intro (lassú körözés a város fölött), Follow (játék),
    /// Sweep (kilátópont-körpanoráma), Ending (befejező körözés a torony körül).
    /// </summary>
    public class ThirdPersonCamera : MonoBehaviour
    {
        public enum Mode { Intro, Follow, Sweep, Ending }

        public PlayerController target;
        public Transform introFocus;      // a torony
        public LayerMask collisionMask;
        public float distance = 4.6f;
        public float minDistance = 2.2f, maxDistance = 9f;
        public float height = 1.65f;
        public float shoulder = 0.45f;
        public float mouseSensitivity = 0.11f;
        public float padSensitivity = 160f;

        Mode mode = Mode.Intro;
        float yaw, pitch = 12f;
        float curDist;
        Vector3 pivot, pivotVel;
        float modeT;
        Vector3 sweepCenter;
        float sweepDur;
        float sweepYaw0;

        public Mode CurrentMode => mode;

        void Start()
        {
            curDist = distance;
            if (target)
            {
                yaw = target.transform.eulerAngles.y;
                pivot = target.transform.position + Vector3.up * height;
            }
        }

        public void SetMode(Mode m)
        {
            if (m == Mode.Follow && mode != Mode.Follow && target)
            {
                // a játékos mögé állunk
                Vector3 d = target.transform.position + Vector3.up * height - transform.position;
                yaw = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
                pitch = 12f;
                pivot = target.transform.position + Vector3.up * height;
            }
            mode = m;
            modeT = 0f;
        }

        public void SetLook(float newYaw, float newPitch)
        {
            yaw = newYaw; pitch = newPitch;
            if (target) pivot = target.transform.position + Vector3.up * height;
        }

        public void PlaySweep(Vector3 center, float duration)
        {
            mode = Mode.Sweep;
            modeT = 0f;
            sweepCenter = center;
            sweepDur = duration;
            sweepYaw0 = yaw;
        }

        void LateUpdate()
        {
            float dt = Time.unscaledDeltaTime;
            modeT += Time.deltaTime;
            switch (mode)
            {
                case Mode.Intro: Intro(); break;
                case Mode.Follow: Follow(dt); break;
                case Mode.Sweep: Sweep(); break;
                case Mode.Ending: Ending(); break;
            }
            if (CameraShake.I) transform.position += transform.rotation * CameraShake.I.Offset;
        }

        void Intro()
        {
            Vector3 c = introFocus ? introFocus.position : Vector3.zero;
            float a = Time.time * 0.045f + 3.6f;
            Vector3 pos = c + new Vector3(Mathf.Sin(a) * 62f, 34f + Mathf.Sin(Time.time * 0.1f) * 3f, Mathf.Cos(a) * 62f);
            transform.position = pos;
            transform.rotation = Quaternion.LookRotation((c + Vector3.up * 8f) - pos, Vector3.up);
        }

        void Follow(float dt)
        {
            if (!target) return;
            bool paused = GameManager.I && GameManager.I.Paused;
            if (!paused && !target.InputLocked)
            {
                Vector2 look = GameInput.Look(mouseSensitivity, padSensitivity);
                yaw += look.x;
                pitch = Mathf.Clamp(pitch - look.y, -40f, 72f);
                float z = GameInput.Zoom;
                if (Mathf.Abs(z) > 0.01f) distance = Mathf.Clamp(distance - Mathf.Sign(z) * 0.6f, minDistance, maxDistance);
            }
            bool climbing = target.CurrentState == PlayerController.State.Climb;
            float wantDist = distance + (climbing ? 1.0f : 0f) + target.HorizontalVelocity.magnitude * 0.06f;

            Vector3 wantPivot = target.transform.position + Vector3.up * height;
            pivot = Vector3.SmoothDamp(pivot, wantPivot, ref pivotVel, 0.07f, Mathf.Infinity, dt);

            Quaternion rot = Quaternion.Euler(pitch, yaw, 0);
            Vector3 shoulderOff = rot * Vector3.right * shoulder;
            Vector3 origin = pivot + shoulderOff;
            float d = wantDist;
            if (Physics.SphereCast(pivot, 0.22f, (origin - pivot).normalized, out RaycastHit sh, shoulder, collisionMask, QueryTriggerInteraction.Ignore))
                origin = pivot + (origin - pivot).normalized * Mathf.Max(0f, sh.distance - 0.05f);
            if (Physics.SphereCast(origin, 0.22f, rot * Vector3.back, out RaycastHit hit, wantDist, collisionMask, QueryTriggerInteraction.Ignore))
                d = Mathf.Max(0.4f, hit.distance - 0.05f);
            curDist = d < curDist ? d : Mathf.Lerp(curDist, d, 1f - Mathf.Exp(-5f * dt));
            transform.position = origin + rot * Vector3.back * curDist;
            transform.rotation = rot;
        }

        void Sweep()
        {
            float t = Mathf.Clamp01(modeT / sweepDur);
            float e = t * t * (3f - 2f * t);
            float y = sweepYaw0 + 360f * e;
            float p = Mathf.Lerp(18f, 8f, Mathf.Sin(t * Mathf.PI));
            float r = Mathf.Lerp(7f, 11f, Mathf.Sin(t * Mathf.PI));
            Quaternion rot = Quaternion.Euler(p, y, 0);
            transform.position = sweepCenter + rot * Vector3.back * r + Vector3.up * 1.5f;
            transform.rotation = Quaternion.LookRotation(sweepCenter + rot * Vector3.forward * 30f - transform.position, Vector3.up);
            yaw = y;
        }

        void Ending()
        {
            Vector3 c = introFocus ? introFocus.position : Vector3.zero;
            float a = modeT * 0.06f + yaw * Mathf.Deg2Rad;
            float r = Mathf.Lerp(30f, 52f, Mathf.Clamp01(modeT / 8f));
            float h = Mathf.Lerp(18f, 26f, Mathf.Clamp01(modeT / 8f));
            Vector3 pos = c + new Vector3(Mathf.Sin(a) * r, h, Mathf.Cos(a) * r);
            transform.position = Vector3.Lerp(transform.position, pos, 1f - Mathf.Exp(-2f * Time.deltaTime));
            Quaternion want = Quaternion.LookRotation((c + Vector3.up * 14f) - transform.position, Vector3.up);
            transform.rotation = Quaternion.Slerp(transform.rotation, want, 1f - Mathf.Exp(-3f * Time.deltaTime));
        }
    }
}
