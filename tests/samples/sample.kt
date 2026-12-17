data class Item(val id: Int)
class Bag {
    fun add(item: Item): Boolean {
        return true
    }
    private suspend fun load() {}
}
fun String.shout() = uppercase()
