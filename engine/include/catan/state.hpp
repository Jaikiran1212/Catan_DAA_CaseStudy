#pragma once
#include <array>
#include <cstdint>
#include <vector>

namespace catanlan {
constexpr int kHexes = 19, kVertices = 54, kEdges = 72, kPlayers = 4;
constexpr int kMaxSettlements = 5, kMaxCities = 4, kMaxRoads = 15;
constexpr int kNone = -1;
enum Resource { Brick, Lumber, Wool, Grain, Ore, Desert };
using Hand = std::array<int, 5>;

struct Hex { Resource resource; int number; std::array<int, 6> vertices; };

// Graph: intersections are vertices, road slots are edges.
struct Board {
    std::array<Hex, kHexes> hexes{};
    std::array<std::array<int, 2>, kEdges> edges{};
    std::array<std::vector<int>, kVertices> vertexEdges, vertexHexes;
    int otherEnd(int e, int v) const { return edges[e][0] == v ? edges[e][1] : edges[e][0]; }
    int pips(int v) const;  // dice combinations (out of 36) touching v
};

Board makeBoard(std::uint32_t seed);

struct GameState {
    Board board;
    std::array<int, kVertices> vertexOwner{};
    std::array<int, kVertices> vertexLevel{};  // 0 empty, 1 settlement, 2 city
    std::array<int, kEdges> edgeOwner{};
    std::array<Hand, kPlayers> hands{};
};

GameState makeGame(std::uint32_t seed);
}
