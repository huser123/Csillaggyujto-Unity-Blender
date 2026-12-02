using UnityEngine;

namespace Csillagrev
{
    /// <summary>A kovácsműhely kohója: itt kap lángot a játékos lámpása.</summary>
    public class ForgeFire : Interactable
    {
        public override bool CanInteract => GameManager.I != null && GameManager.I.Phase == GamePhase.FindFlame;
        public override string Prompt => "Lámpás meggyújtása a kohónál";

        public override void Interact(PlayerController player)
        {
            if (!CanInteract) return;
            player.PlayInteractGesture();
            GameAudio.Play3D(GameAudio.I ? GameAudio.I.ignite : null, Point, 1f);
            GameManager.I.OnFlameTaken();
        }
    }
}
