using UnityEngine;

namespace Csillagrev
{
    /// <summary>
    /// Harmadik személyű mozgás + egyszerűsített, Assassin's Creed-szerű mászás.
    ///
    /// Állapotok:
    ///   Ground/Air – CharacterController-rel (futás, ugrás, csúszás meredek tetőn)
    ///   Climb      – a „Climbable” rétegű falakon; a vezérlő ki van kapcsolva, a
    ///                pozíciót sugárvetésekkel a falhoz igazítjuk
    ///   Mantle     – felhúzódás a fal tetejére / párkányra / átvetődés
    ///   Hay        – szénakazalban (puha érkezés)
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    public class PlayerController : MonoBehaviour
    {
        public enum State { Ground, Air, Climb, Mantle, Hay }

        [Header("Mozgás")]
        public float walkSpeed = 3.4f;
        public float runSpeed = 6.8f;
        public float groundAccel = 32f;
        public float airAccel = 7f;
        public float gravity = 24f;
        public float jumpHeight = 1.35f;
        public float turnSpeed = 13f;

        [Header("Mászás")]
        public float climbSpeed = 2.4f;
        public float climbSideSpeed = 2.1f;
        public float wallRunUpSpeed = 5.8f;
        public float wallRunUpTime = 0.42f;
        public float wallGap = 0.06f;
        public float maxMantleHeight = 3.1f;

        [Header("Hivatkozások")]
        public Transform cameraTransform;
        public Light lampLight;
        public LayerMask climbMask;
        public LayerMask solidMask;

        public State CurrentState { get; private set; } = State.Ground;
        public bool InputLocked { get; set; }
        public Vector3 Velocity => vel;
        public Vector3 HorizontalVelocity => new Vector3(vel.x, 0, vel.z);
        public bool Sprinting { get; private set; }
        public float ClimbPhase { get; private set; }
        public Vector2 ClimbInput { get; private set; }
        public float MantleProgress { get; private set; }
        public float LandImpact { get; private set; }
        public float InteractGesture { get; private set; }
        public bool LampLit { get; private set; }
        public Interactable Focus { get; private set; }
        public string FocusBlockedText { get; private set; }
        public Vector3 WallNormal => wallNormal;

        CharacterController cc;
        Vector3 vel;
        Vector3 wallNormal;
        float climbBoostT, sideLeapT, sideLeapDir;
        float reattachCooldown;
        float airTime, fallStartY;
        Vector3 lastSafePos;
        float safeTimer;
        Vector3 groundNormal = Vector3.up;
        bool groundedLast;
        float stepDistance;

        // felhúzódás
        Vector3 mantleFrom, mantleMid, mantleTo;
        float mantleT, mantleDur;
        // széna
        HayCart hay;
        float hayT;

        float Radius => cc.radius;
        float Height => cc.height;
        int AllMask => climbMask | solidMask;

        void Awake()
        {
            cc = GetComponent<CharacterController>();
            lastSafePos = transform.position;
            if (lampLight) lampLight.enabled = false;
        }

        public void SetLampLit(bool lit)
        {
            LampLit = lit;
            if (lampLight) lampLight.enabled = lit;
            var anim = GetComponent<PlayerAnimator>();
            if (anim) anim.SetLampGlow(lit);
        }

        public void PlayInteractGesture() { InteractGesture = 1f; }

        public void Teleport(Vector3 pos, Quaternion rot)
        {
            cc.enabled = false;
            transform.SetPositionAndRotation(pos, rot);
            cc.enabled = true;
            vel = Vector3.zero;
            CurrentState = State.Ground;
            lastSafePos = pos;
        }

        // ------------------------------------------------------------------ fő ciklus
        void Update()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f) return;
            reattachCooldown -= dt;
            InteractGesture = Mathf.MoveTowards(InteractGesture, 0f, dt * 1.6f);
            LandImpact = Mathf.MoveTowards(LandImpact, 0f, dt * 2.5f);

            Vector2 input = InputLocked ? Vector2.zero : GameInput.Move;
            switch (CurrentState)
            {
                case State.Ground:
                case State.Air: UpdateMove(input, dt); break;
                case State.Climb: UpdateClimb(input, dt); break;
                case State.Mantle: UpdateMantle(dt); break;
                case State.Hay: UpdateHay(dt); break;
            }

            UpdateFocus();
            CollectShards();

            if (transform.position.y < -12f) Respawn();
        }

        // ------------------------------------------------------------------ járás, ugrás
        void UpdateMove(Vector2 input, float dt)
        {
            bool grounded = cc.isGrounded;
            Vector3 wish = CameraRelative(input);
            float mag = Mathf.Clamp01(wish.magnitude);
            if (mag > 0.001f) wish /= mag;
            Sprinting = !InputLocked && GameInput.Sprint && mag > 0.1f;
            float target = (Sprinting ? runSpeed : walkSpeed) * mag;

            Vector3 hv = new Vector3(vel.x, 0, vel.z);
            hv = Vector3.MoveTowards(hv, wish * target, (grounded ? groundAccel : airAccel) * dt);

            if (mag > 0.05f)
            {
                Quaternion look = Quaternion.LookRotation(wish, Vector3.up);
                transform.rotation = Quaternion.Slerp(transform.rotation, look, 1f - Mathf.Exp(-turnSpeed * dt));
            }

            if (grounded)
            {
                if (!groundedLast) OnLanded();
                airTime = 0f;
                fallStartY = transform.position.y;
                if (vel.y < 0) vel.y = -3f;

                // meredek felületen lecsúszás
                ProbeGround();
                float slope = Vector3.Angle(groundNormal, Vector3.up);
                if (slope > cc.slopeLimit + 2f && slope < 85f)
                {
                    Vector3 down = Vector3.ProjectOnPlane(Vector3.down, groundNormal).normalized;
                    hv += down * 9f * dt * 4f;
                    vel.y = -6f;
                }
                else
                {
                    safeTimer += dt;
                    if (safeTimer > 0.5f) { lastSafePos = transform.position; safeTimer = 0f; }
                }

                if (!InputLocked)
                {
                    bool jump = GameInput.JumpDown;
                    // falnak futva vagy ugrásra: mászás / átvetődés
                    if ((Sprinting && mag > 0.5f) || jump)
                    {
                        Vector3 dir = mag > 0.1f ? wish : transform.forward;
                        if (TryVault(dir)) return;
                        if (TryStartClimb(dir, Sprinting ? wallRunUpTime : 0.25f)) return;
                    }
                    if (jump)
                    {
                        vel.y = Mathf.Sqrt(2f * gravity * jumpHeight);
                        if (Sprinting) hv += wish * 0.8f;
                        GameAudio.Play2D(GameAudio.I ? GameAudio.I.jump : null, 0.5f);
                    }
                }

                // lépéshangok
                stepDistance += hv.magnitude * dt;
                float stride = Sprinting ? 1.55f : 1.1f;
                if (stepDistance > stride) { stepDistance = 0f; GameAudio.I?.Step(Sprinting ? 0.45f : 0.3f); }
            }
            else
            {
                airTime += dt;
                vel.y -= gravity * dt;
                vel.y = Mathf.Max(vel.y, -38f);
                // levegőben falnak: megkapaszkodás
                if (!InputLocked && reattachCooldown <= 0f && airTime > 0.08f && mag > 0.2f)
                {
                    if (TryStartClimb(wish, vel.y > 0 ? 0.15f : 0f)) return;
                }
                if (!InputLocked && GameInput.JumpDown && reattachCooldown <= 0f)
                {
                    if (TryStartClimb(transform.forward, 0.2f)) return;
                }
                HayAssist(ref hv, dt);
                if (CheckHay()) return;
            }

            vel.x = hv.x; vel.z = hv.z;
            CurrentState = grounded ? State.Ground : State.Air;
            groundedLast = grounded;
            cc.Move(vel * dt);
        }

        void ProbeGround()
        {
            if (Physics.SphereCast(transform.position + Vector3.up * (Radius + 0.1f), Radius * 0.9f, Vector3.down,
                    out RaycastHit hit, 0.4f, AllMask, QueryTriggerInteraction.Ignore))
                groundNormal = hit.normal;
            else groundNormal = Vector3.up;
        }

        void OnLanded()
        {
            float drop = fallStartY - transform.position.y;
            if (drop > 2.5f || vel.y < -9f)
            {
                LandImpact = Mathf.Clamp01(-vel.y / 22f);
                GameAudio.Play2D(GameAudio.I ? GameAudio.I.land : null, Mathf.Clamp01(-vel.y / 18f));
                if (CameraShake.I && vel.y < -14f) CameraShake.I.Shake(0.12f, 0.3f);
            }
        }

        Vector3 CameraRelative(Vector2 input)
        {
            Transform c = cameraTransform ? cameraTransform : transform;
            Vector3 f = Vector3.ProjectOnPlane(c.forward, Vector3.up).normalized;
            Vector3 r = Vector3.ProjectOnPlane(c.right, Vector3.up).normalized;
            return f * input.y + r * input.x;
        }

        // ------------------------------------------------------------------ mászás
        bool WallRay(Vector3 origin, Vector3 dir, float dist, out RaycastHit hit)
        {
            if (Physics.Raycast(origin, dir, out hit, dist, climbMask, QueryTriggerInteraction.Ignore))
                return Mathf.Abs(hit.normal.y) < 0.72f;
            return false;
        }

        bool TryStartClimb(Vector3 dir, float boost)
        {
            if (reattachCooldown > 0f) return false;
            dir = Vector3.ProjectOnPlane(dir, Vector3.up).normalized;
            if (dir.sqrMagnitude < 0.01f) return false;
            Vector3 chest = transform.position + Vector3.up * 1.15f;
            if (!WallRay(chest, dir, Radius + 0.55f, out RaycastHit hit)) return false;
            if (Vector3.Dot(-hit.normal, dir) < 0.45f) return false;
            // ha a fal teteje alacsonyan van, inkább átvetődés/felhúzódás
            wallNormal = hit.normal;
            cc.enabled = false;
            Vector3 n = FlatNormal(wallNormal);
            Vector3 p = transform.position;
            float dist = Vector3.Dot(chest - hit.point, n);
            p += n * (Radius + wallGap - dist);
            transform.position = p;
            transform.rotation = Quaternion.LookRotation(-n, Vector3.up);
            vel = Vector3.zero;
            climbBoostT = boost;
            sideLeapT = 0f;
            CurrentState = State.Climb;
            GameAudio.Play2D(GameAudio.I ? GameAudio.I.grab : null, 0.6f);
            return true;
        }

        static Vector3 FlatNormal(Vector3 n)
        {
            Vector3 f = new Vector3(n.x, 0, n.z);
            return f.sqrMagnitude > 1e-4f ? f.normalized : Vector3.forward;
        }

        void UpdateClimb(Vector2 input, float dt)
        {
            ClimbInput = input;
            Vector3 n = wallNormal;
            Vector3 fn = FlatNormal(n);
            Vector3 f = -fn;
            Vector3 right = Vector3.Cross(Vector3.up, f).normalized;
            Vector3 up = Vector3.Cross(f, right).normalized;
            // ferde (pl. kupola) felületen a „fel” a fal síkjában
            Vector3 upAlong = Vector3.ProjectOnPlane(Vector3.up, n).normalized;
            if (upAlong.sqrMagnitude < 0.1f) upAlong = up;

            if (!InputLocked)
            {
                if (GameInput.DropDown) { Detach(fn * 1.2f, 0.45f); return; }
                if (GameInput.JumpDown)
                {
                    if (input.y < -0.5f)
                    {
                        // hátraszaltó a falról
                        transform.rotation = Quaternion.LookRotation(fn, Vector3.up);
                        Detach(fn * 5.2f + Vector3.up * 6.2f, 0.4f);
                        GameAudio.Play2D(GameAudio.I ? GameAudio.I.jump : null, 0.6f);
                        return;
                    }
                    if (Mathf.Abs(input.x) > 0.5f) { sideLeapT = 0.32f; sideLeapDir = Mathf.Sign(input.x); }
                    else climbBoostT = Mathf.Max(climbBoostT, 0.36f);
                    GameAudio.Play2D(GameAudio.I ? GameAudio.I.grab : null, 0.45f);
                }
            }

            float vy = input.y * climbSpeed;
            float vx = input.x * climbSideSpeed;
            if (climbBoostT > 0f) { climbBoostT -= dt; vy = Mathf.Max(vy, wallRunUpSpeed); }
            if (sideLeapT > 0f) { sideLeapT -= dt; vx = sideLeapDir * 5.5f; vy = Mathf.Max(vy, 1.2f); }

            Vector3 pos = transform.position;

            // felfelé: akadály vagy fal-tető → felhúzódás
            if (vy > 0.01f)
            {
                bool headBlocked = Physics.SphereCast(pos + Vector3.up * (Height - Radius - 0.05f), Radius * 0.85f, Vector3.up,
                    out _, vy * dt + 0.12f, AllMask, QueryTriggerInteraction.Ignore);
                bool headWall = WallRay(pos + Vector3.up * (Height + 0.05f) + fn * 0.3f, f, 1.0f, out _);
                if (headBlocked || !headWall)
                {
                    if (TryMantle(f)) return;
                    if (headBlocked) vy = 0f;
                }
            }

            Vector3 delta = (upAlong * vy + right * vx) * dt;
            Vector3 newPos = pos + delta;

            // oldalazás: belső sarok
            if (Mathf.Abs(vx) > 0.01f)
            {
                Vector3 side = right * Mathf.Sign(vx);
                if (WallRay(pos + Vector3.up * 1.15f, side, Radius + 0.25f, out RaycastHit inner) && Vector3.Dot(inner.normal, side) < -0.5f)
                {
                    wallNormal = inner.normal;
                    Vector3 nn = FlatNormal(inner.normal);
                    newPos = pos + nn * 0.05f;
                    transform.rotation = Quaternion.LookRotation(-nn, Vector3.up);
                    transform.position = newPos;
                    return;
                }
            }

            // a fal követése több sugárral
            if (ProbeWall(newPos, fn, out Vector3 avgNormal, out float distAdjust, out bool chestHit))
            {
                wallNormal = Vector3.Slerp(wallNormal, avgNormal, 1f - Mathf.Exp(-14f * dt)).normalized;
                newPos += FlatNormal(wallNormal) * distAdjust;
                // oldalazásnál a mellkas-sugár már nem talál → külső sarok
                if (Mathf.Abs(vx) > 0.01f && !SideHasWall(newPos, fn, right * Mathf.Sign(vx)))
                {
                    if (TryOuterCorner(pos, fn, right * Mathf.Sign(vx))) return;
                    newPos = pos + upAlong * vy * dt; // oldalirányt elvetjük
                }
            }
            else
            {
                // minden sugár elvesztette a falat
                if (Mathf.Abs(vx) > 0.01f && TryOuterCorner(pos, fn, right * Mathf.Sign(vx))) return;
                if (vy > 0.01f && TryMantle(f)) return;
                if (vy <= 0.01f && Mathf.Abs(vx) <= 0.01f) { newPos = pos; }
                else
                {
                    Detach(fn * 0.6f, 0.3f);
                    return;
                }
            }

            // lefelé mászva leérünk a földre
            if (vy < -0.01f && Physics.Raycast(newPos + Vector3.up * 0.25f, Vector3.down, 0.35f, AllMask, QueryTriggerInteraction.Ignore))
            {
                transform.position = newPos;
                Detach(fn * 0.5f, 0.35f, true);
                return;
            }

            transform.position = newPos;
            Quaternion face = Quaternion.LookRotation(-FlatNormal(wallNormal), Vector3.up);
            transform.rotation = Quaternion.Slerp(transform.rotation, face, 1f - Mathf.Exp(-18f * dt));
            ClimbPhase += (Mathf.Abs(vy) + Mathf.Abs(vx)) * dt * 2.6f;
            vel = Vector3.zero;
        }

        bool ProbeWall(Vector3 pos, Vector3 fn, out Vector3 avgNormal, out float distAdjust, out bool chestHit)
        {
            Vector3 f = -fn;
            Vector3 right = Vector3.Cross(Vector3.up, f).normalized;
            float[] heights = { 1.15f, 1.6f, 0.6f };
            float[] sides = { 0f, -0.22f, 0.22f };
            avgNormal = Vector3.zero;
            float distSum = 0f;
            int hits = 0;
            chestHit = false;
            for (int i = 0; i < heights.Length; i++)
            {
                foreach (float s in sides)
                {
                    if (i > 0 && s != 0f) continue;
                    Vector3 o = pos + Vector3.up * heights[i] + right * s + fn * 0.35f;
                    if (WallRay(o, f, 1.1f, out RaycastHit h))
                    {
                        avgNormal += h.normal;
                        distSum += h.distance - 0.35f;
                        hits++;
                        if (i == 0 && s == 0f) chestHit = true;
                    }
                }
            }
            if (hits == 0) { distAdjust = 0f; return false; }
            avgNormal.Normalize();
            float avgDist = distSum / hits;
            distAdjust = avgDist - (Radius + wallGap);
            distAdjust = Mathf.Clamp(distAdjust, -0.25f, 0.25f);
            // a pozíciót a fal felé toljuk (−fn irányba), ezért az előjel fordított
            distAdjust = -distAdjust;
            return true;
        }

        bool SideHasWall(Vector3 pos, Vector3 fn, Vector3 side)
        {
            Vector3 o = pos + Vector3.up * 1.15f + side * (Radius * 0.9f) + fn * 0.35f;
            return WallRay(o, -fn, 1.1f, out _) || WallRay(o + Vector3.up * 0.5f, -fn, 1.1f, out _);
        }

        bool TryOuterCorner(Vector3 pos, Vector3 fn, Vector3 side)
        {
            Vector3 f = -fn;
            Vector3 o = pos + Vector3.up * 1.15f + side * (Radius + 0.55f) + f * (Radius + wallGap + 0.45f);
            if (Physics.CheckSphere(o, 0.1f, AllMask, QueryTriggerInteraction.Ignore)) return false;
            if (!WallRay(o, -side, 1.2f, out RaycastHit h)) return false;
            if (Vector3.Dot(h.normal, side) < 0.5f) return false;
            Vector3 nn = FlatNormal(h.normal);
            Vector3 target = h.point + nn * (Radius + wallGap) - Vector3.up * 1.15f;
            if (Physics.CheckCapsule(target + Vector3.up * (Radius + 0.05f), target + Vector3.up * (Height - Radius), Radius * 0.9f, AllMask, QueryTriggerInteraction.Ignore))
                return false;
            wallNormal = h.normal;
            transform.position = target;
            transform.rotation = Quaternion.LookRotation(-nn, Vector3.up);
            return true;
        }

        void Detach(Vector3 push, float cooldown, bool toGround = false)
        {
            cc.enabled = true;
            vel = push;
            reattachCooldown = cooldown;
            climbBoostT = 0f;
            CurrentState = toGround ? State.Ground : State.Air;
            fallStartY = transform.position.y;
            airTime = 0f;
            groundedLast = toGround;
        }

        // ------------------------------------------------------------------ felhúzódás / átvetődés
        bool TryMantle(Vector3 f)
        {
            Vector3 basePos = transform.position;
            float[] fwds = { Radius + wallGap + 0.4f, Radius + wallGap + 0.75f, Radius + wallGap + 1.1f, 0f, -0.35f };
            float[] starts = { 3.6f, 3.0f, 2.4f };
            foreach (float fw in fwds)
            {
                foreach (float sh in starts)
                {
                    Vector3 o = basePos + f * fw + Vector3.up * sh;
                    if (Physics.CheckSphere(o, 0.08f, AllMask, QueryTriggerInteraction.Ignore)) continue;
                    if (!Physics.Raycast(o, Vector3.down, out RaycastHit hit, sh - 0.35f, AllMask, QueryTriggerInteraction.Ignore)) continue;
                    if (hit.normal.y < 0.6f) continue;
                    float dh = hit.point.y - basePos.y;
                    if (dh < 0.45f || dh > maxMantleHeight + 0.4f) continue;
                    Vector3 target = hit.point + Vector3.up * 0.03f;
                    if (Physics.CheckCapsule(target + Vector3.up * (Radius + 0.06f), target + Vector3.up * (Height - Radius), Radius * 0.9f, AllMask, QueryTriggerInteraction.Ignore))
                        continue;
                    StartMantle(target, dh);
                    return true;
                }
            }
            return false;
        }

        bool TryVault(Vector3 dir)
        {
            dir = Vector3.ProjectOnPlane(dir, Vector3.up).normalized;
            Vector3 knee = transform.position + Vector3.up * 0.45f;
            if (!Physics.Raycast(knee, dir, out RaycastHit hit, Radius + 0.55f, AllMask, QueryTriggerInteraction.Ignore)) return false;
            if (Mathf.Abs(hit.normal.y) > 0.6f) return false;
            // csak alacsony akadály (≤ 1,9 m) – a magasabbakra mászunk
            if (Physics.Raycast(transform.position + Vector3.up * 2.0f, dir, Radius + 0.6f, AllMask, QueryTriggerInteraction.Ignore)) return false;
            Vector3 saved = transform.position;
            if (TryMantle(dir))
            {
                cc.enabled = false;
                return true;
            }
            transform.position = saved;
            return false;
        }

        void StartMantle(Vector3 target, float dh)
        {
            cc.enabled = false;
            mantleFrom = transform.position;
            mantleTo = target;
            Vector3 flatTo = new Vector3(target.x, 0, target.z) - new Vector3(mantleFrom.x, 0, mantleFrom.z);
            mantleMid = new Vector3(mantleFrom.x, target.y + 0.12f, mantleFrom.z) + flatTo * 0.15f;
            mantleT = 0f;
            mantleDur = Mathf.Lerp(0.32f, 0.62f, Mathf.Clamp01(dh / 3f));
            if (flatTo.sqrMagnitude > 0.01f)
                transform.rotation = Quaternion.LookRotation(flatTo.normalized, Vector3.up);
            CurrentState = State.Mantle;
            GameAudio.Play2D(GameAudio.I ? GameAudio.I.grab : null, 0.5f);
        }

        void UpdateMantle(float dt)
        {
            mantleT += dt / mantleDur;
            MantleProgress = Mathf.Clamp01(mantleT);
            float t = MantleProgress;
            Vector3 p = t < 0.6f
                ? Vector3.Lerp(mantleFrom, mantleMid, Mathf.SmoothStep(0, 1, t / 0.6f))
                : Vector3.Lerp(mantleMid, mantleTo, Mathf.SmoothStep(0, 1, (t - 0.6f) / 0.4f));
            transform.position = p;
            if (t >= 1f)
            {
                transform.position = mantleTo;
                cc.enabled = true;
                vel = Vector3.zero;
                CurrentState = State.Ground;
                groundedLast = true;
                fallStartY = mantleTo.y;
                reattachCooldown = 0.25f;
                cc.Move(Vector3.down * 0.05f);
            }
        }

        // ------------------------------------------------------------------ széna
        void HayAssist(ref Vector3 hv, float dt)
        {
            if (vel.y > -2f) return;
            foreach (var h in HayCart.All)
            {
                Vector3 top = h.Top;
                float above = transform.position.y - top.y;
                if (above < 2.5f) continue;
                Vector3 to = new Vector3(top.x - transform.position.x, 0, top.z - transform.position.z);
                float d = to.magnitude;
                if (d > 4.5f || d < 0.05f) continue;
                // becsült idő a kazal tetejéig
                float tLand = (vel.y + Mathf.Sqrt(Mathf.Max(0f, vel.y * vel.y + 2f * gravity * above))) / gravity;
                tLand = Mathf.Max(0.2f, tLand);
                Vector3 want = to / tLand;
                hv = Vector3.MoveTowards(hv, Vector3.ClampMagnitude(want, 9f), 25f * dt);
                return;
            }
        }

        bool CheckHay()
        {
            if (vel.y > -4f) return false;
            foreach (var h in HayCart.All)
            {
                if (!h.Contains(transform.position + Vector3.up * 0.3f)) continue;
                hay = h;
                hayT = 0f;
                cc.enabled = false;
                transform.position = new Vector3(h.bounds.center.x, h.bounds.center.y - 0.2f, h.bounds.center.z);
                vel = Vector3.zero;
                CurrentState = State.Hay;
                GameAudio.Play2D(GameAudio.I ? GameAudio.I.hay : null, 0.9f);
                if (GameManager.I) GameManager.I.HayDives++;
                return true;
            }
            return false;
        }

        void UpdateHay(float dt)
        {
            hayT += dt;
            if (hayT < 0.9f) return;
            // kimászunk a kazal mellé, a kamera felé eső oldalon
            Vector3 b = hay.bounds.center;
            Vector3 side = cameraTransform ? Vector3.ProjectOnPlane(cameraTransform.position - b, Vector3.up).normalized : Vector3.back;
            if (side.sqrMagnitude < 0.1f) side = Vector3.back;
            Vector3 p = b + side * (Mathf.Max(hay.bounds.extents.x, hay.bounds.extents.z) + 0.7f);
            p.y = hay.bounds.min.y + 0.05f;
            if (Physics.Raycast(p + Vector3.up * 3f, Vector3.down, out RaycastHit hit, 6f, AllMask, QueryTriggerInteraction.Ignore))
                p.y = hit.point.y + 0.03f;
            transform.position = p;
            transform.rotation = Quaternion.LookRotation(side, Vector3.up);
            cc.enabled = true;
            CurrentState = State.Ground;
            groundedLast = true;
            fallStartY = p.y;
            LandImpact = 0.6f;
        }

        // ------------------------------------------------------------------ interakció
        void UpdateFocus()
        {
            Focus = null;
            FocusBlockedText = null;
            if (InputLocked || CurrentState == State.Mantle || CurrentState == State.Hay) return;
            Vector3 chest = transform.position + Vector3.up * 1.0f;
            float best = float.MaxValue;
            Interactable blocked = null;
            float bestBlocked = float.MaxValue;
            foreach (var it in Interactable.All)
            {
                float d = Vector3.Distance(chest, it.Point);
                if (d > it.radius) continue;
                if (it.CanInteract)
                {
                    if (d < best) { best = d; Focus = it; }
                }
                else if (it.BlockedPrompt != null && d < bestBlocked)
                {
                    bestBlocked = d; blocked = it;
                }
            }
            if (Focus == null && blocked != null) FocusBlockedText = blocked.BlockedPrompt;
            if (Focus != null && GameInput.InteractDown) Focus.Interact(this);
        }

        void CollectShards()
        {
            Vector3 c = transform.position + Vector3.up * 0.9f;
            for (int i = StarShard.All.Count - 1; i >= 0; i--)
            {
                var s = StarShard.All[i];
                if (!s.Collected && Vector3.Distance(c, s.Point) < 1.25f) s.Collect();
            }
        }

        void Respawn()
        {
            Teleport(lastSafePos + Vector3.up * 0.2f, transform.rotation);
        }
    }
}
