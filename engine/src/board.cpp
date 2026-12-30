#include "catan/state.hpp"
#include <algorithm>
#include <cstdlib>
#include <map>
#include <random>

namespace catanlan {
namespace {
// Own shuffle: std::shuffle differs between compilers, mt19937 output does not.
template <class T> void mix(std::vector<T>& v, std::mt19937& rng) {
    for (std::size_t i = v.size(); i > 1; --i) std::swap(v[i - 1], v[rng() % i]);
}
bool redsAdjacent(const Board& b) {
    for (const auto& e : b.edges) {  // two hexes sharing an edge
        int red = 0;
        for (int h : b.vertexHexes[e[0]]) {
            const auto& o = b.vertexHexes[e[1]];
            int n = b.hexes[h].number;
            if ((n == 6 || n == 8) && std::count(o.begin(), o.end(), h)) ++red;
        }
        if (red > 1) return true;
    }
    return false;
}
}

int Board::pips(int v) const {
    int total = 0;
    for (int h : vertexHexes[v])
        if (hexes[h].number) total += 6 - std::abs(7 - hexes[h].number);
    return total;
}

Board makeBoard(std::uint32_t seed) {
    Board b;
    const int dx[6] = {0, 1, 1, 0, -1, -1}, dy[6] = {-2, -1, 1, 2, 1, -1};
    std::map<std::pair<int, int>, int> vid, eid;
    std::vector<std::pair<int, int>> corners;
    for (int r = -2; r <= 2; ++r)
        for (int q = -2; q <= 2; ++q) {
            if (std::abs(q + r) > 2) continue;
            for (int i = 0; i < 6; ++i) corners.push_back({3 * r + dy[i], 2 * q + r + dx[i]});
        }
    for (const auto& c : corners) vid[c] = 0;
    int next = 0;
    for (auto& entry : vid) entry.second = next++;  // top-to-bottom, left-to-right
    for (int h = 0; h < kHexes; ++h)
        for (int i = 0; i < 6; ++i) {
            int v = vid[corners[h * 6 + i]];
            b.hexes[h].vertices[i] = v;
            b.vertexHexes[v].push_back(h);
        }
    for (const auto& hex : b.hexes)
        for (int i = 0; i < 6; ++i)
            eid[std::minmax(hex.vertices[i], hex.vertices[(i + 1) % 6])] = 0;
    next = 0;
    for (auto& entry : eid) {
        b.edges[next] = {entry.first.first, entry.first.second};
        b.vertexEdges[entry.first.first].push_back(next);
        b.vertexEdges[entry.first.second].push_back(next);
        ++next;
    }
    std::vector<Resource> land = {Brick, Brick, Brick, Lumber, Lumber, Lumber, Lumber,
        Wool, Wool, Wool, Wool, Grain, Grain, Grain, Grain, Ore, Ore, Ore, Desert};
    std::vector<int> tokens = {2, 3, 3, 4, 4, 5, 5, 6, 6, 8, 8, 9, 9, 10, 10, 11, 11, 12};
    std::mt19937 rng(seed);
    do {
        mix(land, rng);
        mix(tokens, rng);
        int t = 0;
        for (int h = 0; h < kHexes; ++h) {
            b.hexes[h].resource = land[h];
            b.hexes[h].number = land[h] == Desert ? 0 : tokens[t++];
        }
    } while (redsAdjacent(b));
    return b;
}

GameState makeGame(std::uint32_t seed) {
    GameState s;
    s.board = makeBoard(seed);
    s.vertexOwner.fill(kNone);
    s.edgeOwner.fill(kNone);
    return s;
}
}
