using UnityEngine;

namespace Csillagrev
{
    /// <summary>Folyamatos forgás (malomkerék) a szülő x-tengelye körül.</summary>
    public class Spinner : MonoBehaviour
    {
        public float degreesPerSecond = 28f;
        void Update()
        {
            Vector3 axis = transform.parent ? transform.parent.right : Vector3.right;
            transform.Rotate(axis, degreesPerSecond * Time.deltaTime, Space.World);
        }
    }
}
