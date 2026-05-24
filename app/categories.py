"""8 major PS categories (solved.ac style) with ALL 229 tags mapped.

Crawled from solved.ac/problems/tags pages 1-8 via Playwright.
Each sub-tag maps to exactly one major category for stats aggregation.
"""
from __future__ import annotations

CATEGORIES = {
    "수학": {
        "math", "number_theory", "combinatorics", "probability",
        "linear_algebra", "fft", "game_theory", "arithmetic",
        "sieve", "primality_test", "euclidean",
        "modular_multiplicative_inverse", "prime_factorization",
        "inclusion_and_exclusion", "parity", "randomization",
        "exponentiation_by_squaring", "flt", "euler_phi", "crt",
        "harmonic_number", "generating_function",
        "gaussian_elimination", "mobius_inversion", "pollard_rho",
        "miller_rabin", "xor_basis", "berlekamp_massey",
        "lucas", "burnside", "pisano", "lgv",
        "floor_sum", "bayes", "birthday", "lte",
        "kitamasa", "discrete_log", "discrete_sqrt", "discrete_kth_root",
        "polynomial_interpolation", "multipoint_evaluation",
        "statistics", "calculus", "physics",
        "pigeonhole_principle", "linearity_of_expectation",
        "sprague_grundy", "hackenbush",
        "permutation_cycle_decomposition",
    },
    "기하학": {
        "geometry", "convex_hull", "line_intersection",
        "point_in_convex_polygon", "point_in_non_convex_polygon",
        "rotating_calipers", "polygon_area", "geometry_3d",
        "half_plane_intersection", "angle_sorting",
        "pythagoras", "min_enclosing_circle",
        "geometric_boolean_operations", "voronoi", "delaunay",
        "green", "pick", "geometry_hyper", "bulldozer",
    },
    "구현": {
        "implementation", "simulation", "bruteforcing", "sorting",
        "ad_hoc", "case_work", "bitmask", "binary_search",
        "prefix_sum", "two_pointer", "sliding_window",
        "parametric_search", "coordinate_compression",
        "sweeping", "recursion", "divide_and_conquer",
        "constructive", "backtracking", "precomputation",
        "traceback", "difference_array", "mitm",
        "arbitrary_precision", "heuristics", "ternary_search",
        "offline_queries", "invariant", "maximum_subarray",
        "pbs", "simulated_annealing", "gradient_descent",
        "numerical_analysis", "bidirectional_search",
        "utf8", "differential_cryptanalysis",
    },
    "그리디": {
        "greedy", "matroid", "hall", "stable_marriage",
        "hungarian", "linear_programming", "duality",
        "majority_vote",
    },
    "문자열": {
        "string", "kmp", "trie", "aho_corasick",
        "suffix_array", "suffix_tree", "manacher",
        "rabin_karp", "hashing", "regex", "parsing",
        "z", "palindrome_tree", "lcs",
        "bitset_lcs", "hirschberg",
    },
    "자료구조": {
        "data_structures", "set", "hash_set", "tree_set",
        "stack", "queue", "deque", "priority_queue",
        "linked_list", "segtree", "lazyprop",
        "sparse_table", "disjoint_set",
        "lca", "hld", "euler_tour_technique",
        "centroid", "centroid_decomposition",
        "sqrt_decomposition", "bitset",
        "splay_tree", "pst", "merge_sort_tree",
        "cartesian_tree", "link_cut_tree", "rope",
        "li_chao_tree", "multi_segtree", "beats",
        "top_tree", "kinetic_segtree", "rb_tree",
        "deque_trick", "mo", "smaller_to_larger",
        "tree_compression", "cdq",
        "monotone_queue_optimization",
        "offline_dynamic_connectivity",
    },
    "그래프": {
        "graphs", "graph_traversal", "trees", "bfs", "dfs",
        "shortest_path", "dijkstra", "bellman_ford", "floyd_warshall",
        "mst", "topological_sorting",
        "flow", "mcmf", "mfmc", "circulation",
        "bipartite_matching", "general_matching",
        "scc", "bcc", "articulation",
        "2_sat", "eulerian_path", "tsp",
        "dag", "grid_graph", "bipartite_graph",
        "functional_graph", "planar_graph", "cactus",
        "tree_diameter", "flood_fill", "0_1_bfs",
        "dual_graph", "degree_sequence",
        "dominator_tree", "stoer_wagner",
        "a_star", "dial", "chordal_graph",
        "directed_mst", "tree_decomposition", "treewidth",
        "rerooting", "tree_isomorphism",
        "euler_characteristic", "knuth_x", "dancing_links",
    },
    "DP": {
        "dp", "knapsack", "lis",
        "dp_tree", "dp_bitfield", "dp_digit",
        "dp_sum_over_subsets", "dp_deque",
        "dp_connection_profile",
        "cht", "slope_trick",
        "divide_and_conquer_optimization",
        "knuth", "alien",
    },
}

ALL_TAGS = set()
for tags in CATEGORIES.values():
    ALL_TAGS.update(tags)

CATEGORY_NAMES = list(CATEGORIES.keys())
CATEGORY_COLORS = {
    "수학":     "#ec4899",
    "기하학":   "#f97316",
    "구현":     "#6b7280",
    "그리디":   "#22c55e",
    "문자열":   "#06b6d4",
    "자료구조": "#8b5cf6",
    "그래프":   "#3b82f6",
    "DP":       "#ef4444",
}


def tag_to_category(tag: str) -> str:
    for cat, tags in CATEGORIES.items():
        if tag in tags:
            return cat
    return "구현"


def tags_to_categories(tags: list[str]) -> list[str]:
    return list(set(tag_to_category(t) for t in tags))


def get_category_stats(tag_stats: list) -> dict[str, dict]:
    result = {}
    for cat in CATEGORY_NAMES:
        result[cat] = {"attempted": 0, "solved": 0, "accuracy": 0.0}

    for s in tag_stats:
        cat = tag_to_category(s.tag)
        result[cat]["attempted"] += s.attempted
        result[cat]["solved"] += s.solved

    for cat in CATEGORY_NAMES:
        d = result[cat]
        d["accuracy"] = round(d["solved"] / d["attempted"] * 100) if d["attempted"] > 0 else 0

    return result
