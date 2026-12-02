using System.Collections.Generic;
using UnityEngine;

namespace Csillagrev
{
    /// <summary>Szénásszekér: bármilyen magasról beleugorva puha érkezés.</summary>
    public class HayCart : MonoBehaviour
    {
        public static readonly List<HayCart> All = new List<HayCart>();
        public Bounds bounds;   // a szénakupac világkoordinátás befoglalója

        void OnEnable() { All.Add(this); }
        void OnDisable() { All.Remove(this); }

        public Vector3 Top => new Vector3(bounds.center.x, bounds.max.y, bounds.center.z);

        public bool Contains(Vector3 p)
        {
            var b = bounds;
            b.Expand(new Vector3(0.4f, 0.6f, 0.4f));
            return b.Contains(p);
        }
    }
}
