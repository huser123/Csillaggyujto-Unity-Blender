using UnityEngine;

namespace Csillagrev
{
    /// <summary>Kilátópont a torony csúcsán: körpanoráma, utána a csillagszilánkok is látszanak.</summary>
    public class Viewpoint : Interactable
    {
        public bool Done { get; private set; }
        public override bool CanInteract => !Done && GameManager.I != null && GameManager.I.IsPlaying;
        public override string Prompt => "Kilátás a városra";

        public override void Interact(PlayerController player)
        {
            if (!CanInteract) return;
            Done = true;
            GameManager.I.OnViewpoint(this);
        }
    }
}
