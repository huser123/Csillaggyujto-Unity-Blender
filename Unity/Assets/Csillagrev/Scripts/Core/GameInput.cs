using UnityEngine;
using UnityEngine.InputSystem;

namespace Csillagrev
{
    /// <summary>
    /// Egyszerű bemeneti réteg az Input System közvetlen eszköz-API-ja fölött.
    /// Billentyűzet + egér, illetve kontroller (ha van).
    /// </summary>
    public static class GameInput
    {
        static Keyboard K => Keyboard.current;
        static Mouse M => Mouse.current;
        static Gamepad G => Gamepad.current;

        public static Vector2 Move
        {
            get
            {
                Vector2 v = Vector2.zero;
                if (K != null)
                {
                    if (K.aKey.isPressed || K.leftArrowKey.isPressed) v.x -= 1;
                    if (K.dKey.isPressed || K.rightArrowKey.isPressed) v.x += 1;
                    if (K.sKey.isPressed || K.downArrowKey.isPressed) v.y -= 1;
                    if (K.wKey.isPressed || K.upArrowKey.isPressed) v.y += 1;
                }
                if (G != null)
                {
                    Vector2 s = G.leftStick.ReadValue();
                    if (s.sqrMagnitude > 0.04f) v += s;
                }
                return Vector2.ClampMagnitude(v, 1f);
            }
        }

        /// <summary>Nézelődés fokban (egér pixel × érzékenység, kontroller fok/s × dt).</summary>
        public static Vector2 Look(float mouseSens, float padSens)
        {
            Vector2 v = Vector2.zero;
            if (M != null && (Cursor.lockState == CursorLockMode.Locked || M.rightButton.isPressed)) v += M.delta.ReadValue() * mouseSens;
            if (G != null) v += G.rightStick.ReadValue() * padSens * Time.unscaledDeltaTime;
            return v;
        }

        public static bool Sprint => (K != null && (K.leftShiftKey.isPressed || K.rightShiftKey.isPressed))
                                     || (G != null && (G.rightTrigger.isPressed || G.leftStickButton.isPressed));
        public static bool JumpDown => (K != null && K.spaceKey.wasPressedThisFrame) || (G != null && G.buttonSouth.wasPressedThisFrame);
        public static bool JumpHeld => (K != null && K.spaceKey.isPressed) || (G != null && G.buttonSouth.isPressed);
        public static bool InteractDown => (K != null && (K.eKey.wasPressedThisFrame || K.fKey.wasPressedThisFrame))
                                           || (G != null && G.buttonWest.wasPressedThisFrame);
        public static bool DropDown => (K != null && (K.cKey.wasPressedThisFrame || K.leftCtrlKey.wasPressedThisFrame))
                                       || (G != null && G.buttonEast.wasPressedThisFrame);
        public static bool PauseDown => (K != null && (K.escapeKey.wasPressedThisFrame || K.pKey.wasPressedThisFrame))
                                        || (G != null && G.startButton.wasPressedThisFrame);
        public static bool RestartDown => K != null && K.rKey.wasPressedThisFrame;
        public static bool ClickDown => (M != null && M.leftButton.wasPressedThisFrame) || (G != null && G.buttonSouth.wasPressedThisFrame)
                                        || (K != null && K.enterKey.wasPressedThisFrame);
        public static float Zoom => (M != null ? M.scroll.ReadValue().y : 0f);
    }
}
