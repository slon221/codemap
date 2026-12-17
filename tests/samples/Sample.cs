using System;
namespace Shop.Core {
    // FIXME: pooling
    public class Order : EntityBase {
        [JsonIgnore] private float discount = 2f;
        public int Total { get; set; }
        public Order(int hp) { Total = hp; }
        void Update() {
            if (Total <= 0) { Cancel(); }
            var s = "void Fake() {";
        }
        private static async Task<bool> Charge(Customer target, float amount) {
            return await target.Pay(amount);
        }
        public override string ToString() => $"Order {Total}";
    }
    public struct Money { public int X; }
    public interface IPayable { void Pay(float a); }
    enum State { Open, Paid }
}
