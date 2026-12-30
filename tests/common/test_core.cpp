#include "catan/planning.hpp"
#include <cstdio>
#include <cstdlib>
#define CHECK(x) do { if (!(x)) { std::printf("FAIL line %d: %s\n", __LINE__, #x); std::exit(1); } } while (0)
using namespace catanlan;

int main() {
    for (std::uint32_t seed = 0; seed < 50; ++seed) {
        Board b = makeBoard(seed);
        int ends = 0, pips = 0;
        for (const auto& ve : b.vertexEdges) { CHECK(ve.size() == 2 || ve.size() == 3); ends += ve.size(); }
        CHECK(ends == 2 * kEdges);
        for (int v = 0; v < kVertices; ++v) pips += b.pips(v);
        CHECK(pips == 6 * 58);  // 18 tokens total 58 pips, 6 corners each
    }
    GameState s = makeGame(1);
    s.vertexOwner[0] = 0; s.vertexLevel[0] = 1;
    s.hands[0] = {5, 5, 5, 5, 0};
    int e = s.board.vertexEdges[0][0], n = s.board.otherEnd(e, 0);
    CHECK(!isLegal(s, 0, {ActionType::Settlement, n}));  // distance rule
    CHECK(!isLegal(s, 1, {ActionType::Road, e}));        // no resources, no network
    CHECK(applyAction(s, 0, {ActionType::Road, e}));
    CHECK(s.hands[0][Brick] == 4 && s.hands[0][Lumber] == 4 && s.hands[0][Wool] == 5);
    CHECK(!isLegal(s, 0, {ActionType::Road, e}));        // occupied
    CHECK(!isLegal(s, 0, {ActionType::Road, kEdges}));   // out of range
    std::puts("core tests passed");
}
