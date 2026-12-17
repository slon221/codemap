#include <vector>
namespace engine {
class Renderer : public Base {
public:
    Renderer();
    void draw(int x, int y) {
        if (x) { foo(); }
    }
    virtual ~Renderer() {}
};
struct Vec2 { float x, y; };
int Renderer::count(const std::vector<int>& v) const {
    return (int)v.size();
}
static void helper(int a,
                   int b) {
    printf("void fake() {");
}
}
