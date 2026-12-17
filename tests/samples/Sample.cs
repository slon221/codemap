using System;
namespace Game.Core {
    // FIXME: pooling
    public class Zombie : MonoBehaviour {
        [SerializeField] private float speed = 2f;
        public int Health { get; set; }
        public Zombie(int hp) { Health = hp; }
        void Update() {
            if (Health <= 0) { Die(); }
            var s = "void Fake() {";
        }
        private static async Task<bool> Attack(Player target, float dmg) {
            return await target.Hit(dmg);
        }
        public override string ToString() => $"Zombie {Health}";
    }
    public struct Point { public int X; }
    public interface IHittable { void Hit(float d); }
    enum State { Idle, Walk }
}
