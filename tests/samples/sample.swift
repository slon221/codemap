struct Point { var x: Double }
class Player {
    init(name: String) { self.name = name }
    func attack(_ target: Enemy) -> Bool {
        return true
    }
}
extension Player { func heal() {} }
