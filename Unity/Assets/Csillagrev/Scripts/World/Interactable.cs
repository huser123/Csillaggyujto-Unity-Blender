using System.Collections.Generic;
using UnityEngine;

namespace Csillagrev
{
    /// <summary>Közös alap minden E-vel használható pályaelemhez.</summary>
    public abstract class Interactable : MonoBehaviour
    {
        public static readonly List<Interactable> All = new List<Interactable>();

        [Tooltip("Ennyi méteren belül lehet használni (a játékos mellkasától mérve).")]
        public float radius = 2.4f;

        /// <summary>A használat pontja (ehhez mérjük a távolságot, ide mutat a jelölő).</summary>
        public virtual Vector3 Point => transform.position;
        public abstract bool CanInteract { get; }
        public abstract string Prompt { get; }
        /// <summary>Ha a közelben vagyunk, de még nem használható: ezt mutatja a felület.</summary>
        public virtual string BlockedPrompt => null;
        public abstract void Interact(PlayerController player);

        protected virtual void OnEnable() { All.Add(this); }
        protected virtual void OnDisable() { All.Remove(this); }
    }
}
