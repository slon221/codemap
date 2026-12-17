package a;
public class Inventory {
    private List<Item> items = new ArrayList<>();
    public Inventory() {}
    public boolean add(Item it) {
        return items.add(it);
    }
    public static <T> T first(List<T> l) { return l.get(0); }
}
