#!/usr/bin/env python3
"""
SLATE Knowledge Graph — Full Analysis Suite
============================================
Centrality, cliques, hierarchy, domain trees, clusters, diagnostics.
"""

import json
import random
from collections import Counter, defaultdict
from pathlib import Path

GRAPH_FILE = Path(__file__).parent.parent / ".slate_index" / "graphrag" / "knowledge_graph.json"


def load_graph():
    with open(GRAPH_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    em = {e["id"]: e for e in data["entities"]}
    rels = data["relations"]
    return em, rels


def build_adjacency(em, rels):
    adj = defaultdict(set)
    adj_out = defaultdict(set)
    adj_in = defaultdict(set)
    rel_map = defaultdict(list)  # (src, tgt) -> [relation]
    for r in rels:
        adj[r["source"]].add(r["target"])
        adj[r["target"]].add(r["source"])
        adj_out[r["source"]].add(r["target"])
        adj_in[r["target"]].add(r["source"])
        rel_map[(r["source"], r["target"])].append(r)
    return adj, adj_out, adj_in, rel_map


def analyze_centrality(em, rels, adj, adj_out, adj_in):
    all_ids = set(em.keys())
    n = len(all_ids) - 1

    print("=" * 70)
    print("  1. DEGREE CENTRALITY")
    print("=" * 70)

    degree = {eid: len(adj[eid]) for eid in all_ids}
    print("\n  TOP 20 — Total Connections:")
    for eid, d in sorted(degree.items(), key=lambda x: -x[1])[:20]:
        e = em[eid]
        norm = d / n if n > 0 else 0
        bar = "#" * min(int(norm * 200), 30)
        print(f"  {norm:.4f}  [{d:3d}]  {bar:30s}  {e['type']:10s} | {e['name']}")

    print("\n  IN-DEGREE — Most Depended Upon:")
    in_deg = {eid: len(adj_in.get(eid, set())) for eid in all_ids}
    for eid, d in sorted(in_deg.items(), key=lambda x: -x[1])[:10]:
        e = em[eid]
        print(f"    [{d:3d} incoming]  {e['type']:10s} | {e['name']}")

    print("\n  OUT-DEGREE — Most Dependent:")
    out_deg = {eid: len(adj_out.get(eid, set())) for eid in all_ids}
    for eid, d in sorted(out_deg.items(), key=lambda x: -x[1])[:10]:
        e = em[eid]
        print(f"    [{d:3d} outgoing]  {e['type']:10s} | {e['name']}")

    return degree, in_deg, out_deg


def analyze_betweenness(em, adj):
    all_ids = set(em.keys())
    print("\n" + "=" * 70)
    print("  2. BETWEENNESS CENTRALITY (bridge/bottleneck nodes)")
    print("=" * 70)

    random.seed(42)
    sample = random.sample(list(all_ids), min(40, len(all_ids)))
    betweenness = Counter()

    for src in sample:
        dist = {src: 0}
        queue = [src]
        parents = defaultdict(list)
        order = []
        while queue:
            node = queue.pop(0)
            order.append(node)
            for nbr in adj.get(node, set()):
                if nbr not in dist:
                    dist[nbr] = dist[node] + 1
                    queue.append(nbr)
                    parents[nbr].append(node)
                elif dist[nbr] == dist[node] + 1:
                    parents[nbr].append(node)

        sigma = defaultdict(float)
        sigma[src] = 1.0
        for node in order:
            for p in parents[node]:
                sigma[node] += sigma[p]

        delta = defaultdict(float)
        for node in reversed(order):
            for p in parents[node]:
                if sigma[node] > 0:
                    delta[p] += (sigma[p] / sigma[node]) * (1 + delta[node])
            if node != src:
                betweenness[node] += delta[node]

    max_b = max(betweenness.values()) if betweenness else 1
    print("\n  TOP 15 — Bridge Nodes (information bottlenecks):")
    for eid, b in sorted(betweenness.items(), key=lambda x: -x[1])[:15]:
        e = em.get(eid, {})
        norm = b / max_b
        bar = "#" * int(norm * 25)
        print(f"  {norm:.4f}  {bar:25s}  {e.get('type', '?'):10s} | {e.get('name', eid)}")

    return betweenness


def analyze_pagerank(em, adj_out, adj_in, iterations=30, damping=0.85):
    all_ids = list(em.keys())
    n = len(all_ids)
    print("\n" + "=" * 70)
    print("  3. PAGERANK (influence/authority)")
    print("=" * 70)

    pr = {eid: 1.0 / n for eid in all_ids}
    for _ in range(iterations):
        new_pr = {}
        for eid in all_ids:
            rank = (1 - damping) / n
            for src in adj_in.get(eid, set()):
                out_count = len(adj_out.get(src, set()))
                if out_count > 0:
                    rank += damping * pr[src] / out_count
            new_pr[eid] = rank
        pr = new_pr

    print("\n  TOP 15 — Most Influential Entities:")
    for eid, score in sorted(pr.items(), key=lambda x: -x[1])[:15]:
        e = em[eid]
        bar = "#" * int(score * n * 2)
        print(f"  {score:.5f}  {bar:25s}  {e['type']:10s} | {e['name']}")

    return pr


def detect_cliques(em, adj):
    print("\n" + "=" * 70)
    print("  4. CLIQUES (tightly interconnected groups)")
    print("=" * 70)

    # Find maximal cliques using Bron-Kerbosch (simplified)
    cliques = []

    def bron_kerbosch(R, P, X):
        if not P and not X:
            if len(R) >= 3:
                cliques.append(frozenset(R))
            return
        if len(cliques) > 50:  # safety limit
            return
        pivot = max(P | X, key=lambda v: len(adj[v] & P), default=None)
        if pivot is None:
            return
        for v in list(P - adj.get(pivot, set())):
            neighbors = adj.get(v, set())
            bron_kerbosch(R | {v}, P & neighbors, X & neighbors)
            P = P - {v}
            X = X | {v}

    all_ids = set(em.keys())
    bron_kerbosch(set(), all_ids, set())

    cliques.sort(key=lambda c: -len(c))
    print(f"\n  Found {len(cliques)} cliques (size >= 3)")
    for i, clique in enumerate(cliques[:10]):
        members = sorted(clique)
        names = [em[eid]["name"] for eid in members if eid in em]
        types = [em[eid]["type"] for eid in members if eid in em]
        print(f"\n  Clique {i+1} (size {len(clique)}):")
        for eid in members:
            if eid in em:
                e = em[eid]
                print(f"    {e['type']:10s} | {e['name']}")

    return cliques


def detect_clusters(em, adj):
    print("\n" + "=" * 70)
    print("  5. CLUSTERS (community detection via label propagation)")
    print("=" * 70)

    all_ids = list(em.keys())
    labels = {eid: i for i, eid in enumerate(all_ids)}

    # Label propagation
    for iteration in range(20):
        changed = False
        random.shuffle(all_ids)
        for eid in all_ids:
            neighbors = adj.get(eid, set())
            if not neighbors:
                continue
            neighbor_labels = [labels[n] for n in neighbors if n in labels]
            if not neighbor_labels:
                continue
            most_common = Counter(neighbor_labels).most_common(1)[0][0]
            if labels[eid] != most_common:
                labels[eid] = most_common
                changed = True
        if not changed:
            break

    # Group by cluster
    clusters = defaultdict(list)
    for eid, label in labels.items():
        clusters[label].append(eid)

    # Sort by size
    sorted_clusters = sorted(clusters.values(), key=lambda c: -len(c))

    print(f"\n  Found {len(sorted_clusters)} clusters")
    for i, cluster in enumerate(sorted_clusters[:8]):
        type_counts = Counter(em[eid]["type"] for eid in cluster if eid in em)
        type_str = ", ".join(f"{c}x {t}" for t, c in type_counts.most_common())
        print(f"\n  Cluster {i+1} ({len(cluster)} entities) — {type_str}:")
        # Show top 5 by degree
        cluster_degree = sorted(cluster, key=lambda eid: len(adj.get(eid, set())), reverse=True)
        for eid in cluster_degree[:6]:
            if eid in em:
                e = em[eid]
                d = len(adj.get(eid, set()))
                print(f"    [{d:2d}]  {e['type']:10s} | {e['name']}")
        if len(cluster) > 6:
            print(f"    ... and {len(cluster) - 6} more")

    return sorted_clusters


def map_hierarchy(em, adj_out, adj_in):
    print("\n" + "=" * 70)
    print("  6. HIERARCHY (layered dependency structure)")
    print("=" * 70)

    # Topological layers: entities with no incoming deps are layer 0
    all_ids = set(em.keys())
    in_count = {eid: len(adj_in.get(eid, set())) for eid in all_ids}
    out_count = {eid: len(adj_out.get(eid, set())) for eid in all_ids}

    # Classify by dependency direction
    roots = [eid for eid in all_ids if in_count[eid] == 0 and out_count[eid] > 0]
    leaves = [eid for eid in all_ids if out_count[eid] == 0 and in_count[eid] > 0]
    intermediates = [eid for eid in all_ids if in_count[eid] > 0 and out_count[eid] > 0]
    isolated = [eid for eid in all_ids if in_count[eid] == 0 and out_count[eid] == 0]

    print(f"\n  Roots (no incoming, drive dependencies): {len(roots)}")
    for eid in sorted(roots, key=lambda x: -out_count[x])[:10]:
        e = em[eid]
        print(f"    [{out_count[eid]:2d} out]  {e['type']:10s} | {e['name']}")

    print(f"\n  Leaves (no outgoing, pure consumers): {len(leaves)}")
    for eid in sorted(leaves, key=lambda x: -in_count[x])[:10]:
        e = em[eid]
        print(f"    [{in_count[eid]:2d} in ]  {e['type']:10s} | {e['name']}")

    print(f"\n  Intermediates (both in and out): {len(intermediates)}")
    for eid in sorted(intermediates, key=lambda x: -(in_count[x] + out_count[x]))[:10]:
        e = em[eid]
        print(f"    [{in_count[eid]:2d} in, {out_count[eid]:2d} out]  {e['type']:10s} | {e['name']}")

    print(f"\n  Isolated (no connections): {len(isolated)}")
    for eid in sorted(isolated)[:10]:
        e = em[eid]
        print(f"    {e['type']:10s} | {e['name']}")
    if len(isolated) > 10:
        print(f"    ... and {len(isolated) - 10} more")

    return roots, leaves, intermediates, isolated


def map_domain_trees(em, rels, adj):
    print("\n" + "=" * 70)
    print("  7. DOMAIN TREES (functional groupings)")
    print("=" * 70)

    # Group modules by domain prefix
    domains = defaultdict(list)
    for eid, e in em.items():
        if e["type"] == "module":
            name = e["name"]
            if name.startswith("slate_"):
                domain = name.split("_")[1] if "_" in name[6:] else "core"
            elif name.startswith("discord"):
                domain = "discord"
            elif name.startswith("claude") or name.startswith("copilot"):
                domain = "ai_agents"
            elif name.startswith("dmi"):
                domain = "dmi"
            elif name.startswith("design"):
                domain = "design"
            elif name.startswith("ml") or name.startswith("inference"):
                domain = "ml"
            elif name.startswith("sdk") or name.startswith("action"):
                domain = "security"
            elif name.startswith("k8s"):
                domain = "infrastructure"
            elif name.startswith("pii") or name.startswith("permission"):
                domain = "security"
            else:
                domain = "other"
            domains[domain].append(eid)

    # Also group non-module entities
    for eid, e in em.items():
        if e["type"] == "spec":
            domains["specifications"].append(eid)
        elif e["type"] == "tech_node":
            domains["tech_tree"].append(eid)
        elif e["type"] == "service":
            domains["services"].append(eid)

    for domain, members in sorted(domains.items(), key=lambda x: -len(x[1])):
        type_counts = Counter(em[eid]["type"] for eid in members)
        # Cross-domain links
        cross_links = 0
        for r in rels:
            src_domain = None
            tgt_domain = None
            for d, m in domains.items():
                if r["source"] in m:
                    src_domain = d
                if r["target"] in m:
                    tgt_domain = d
            if src_domain == domain and tgt_domain and tgt_domain != domain:
                cross_links += 1

        type_str = ", ".join(f"{c} {t}s" for t, c in type_counts.most_common())
        print(f"\n  {domain.upper()} ({len(members)} entities, {cross_links} cross-domain links)")
        print(f"    Types: {type_str}")
        # Show top members
        for eid in sorted(members, key=lambda x: len(adj.get(x, set())), reverse=True)[:5]:
            e = em[eid]
            d = len(adj.get(eid, set()))
            print(f"    [{d:2d}]  {e['name']}")


def run_diagnostics(em, rels, adj, adj_in, adj_out, degree, betweenness):
    print("\n" + "=" * 70)
    print("  8. DIAGNOSTICS")
    print("=" * 70)

    all_ids = set(em.keys())
    issues = []

    # Orphan entities (degree 0)
    orphans = [eid for eid in all_ids if len(adj.get(eid, set())) == 0]
    if orphans:
        issues.append(f"ORPHANS: {len(orphans)} entities with zero connections")
        for eid in orphans[:5]:
            e = em[eid]
            issues.append(f"  - {e['type']:10s} | {e['name']}")
        if len(orphans) > 5:
            issues.append(f"  ... and {len(orphans) - 5} more")

    # Weakly connected components
    visited = set()
    components = []
    for start in all_ids:
        if start in visited:
            continue
        component = set()
        queue = [start]
        while queue:
            node = queue.pop(0)
            if node in component:
                continue
            component.add(node)
            visited.add(node)
            for nbr in adj.get(node, set()):
                if nbr not in component:
                    queue.append(nbr)
        components.append(component)

    components.sort(key=lambda c: -len(c))
    issues.append(f"\nCOMPONENTS: {len(components)} connected components")
    for i, comp in enumerate(components[:5]):
        types = Counter(em[eid]["type"] for eid in comp if eid in em)
        type_str = ", ".join(f"{c}x{t}" for t, c in types.most_common())
        issues.append(f"  Component {i+1}: {len(comp)} entities ({type_str})")

    # Single points of failure (high betweenness, would disconnect graph)
    spof = []
    if betweenness:
        max_b = max(betweenness.values())
        for eid, b in betweenness.most_common(5):
            if b > max_b * 0.5:
                e = em.get(eid, {})
                spof.append(f"  - {e.get('name', eid)} (betweenness: {b/max_b:.2f})")
    if spof:
        issues.append(f"\nSINGLE POINTS OF FAILURE:")
        issues.extend(spof)

    # Specs without implementations
    unimpl_specs = []
    for eid, e in em.items():
        if e["type"] == "spec":
            has_impl = any(r["target"] == eid and r["type"] == "implements" for r in rels)
            has_dep = any(r["source"] == eid and r["type"] == "depends_on" for r in rels)
            if not has_impl and not has_dep:
                unimpl_specs.append(e["name"])
    if unimpl_specs:
        issues.append(f"\nUNLINKED SPECS ({len(unimpl_specs)}):")
        for name in unimpl_specs:
            issues.append(f"  - {name}")

    # Modules that import nothing and are imported by nothing
    lonely_modules = []
    for eid, e in em.items():
        if e["type"] == "module":
            has_import_rel = any(
                (r["source"] == eid or r["target"] == eid) and r["type"] == "imports"
                for r in rels
            )
            if not has_import_rel and len(adj.get(eid, set())) <= 1:
                lonely_modules.append(e["name"])
    if lonely_modules:
        issues.append(f"\nWEAKLY CONNECTED MODULES ({len(lonely_modules)}):")
        for name in sorted(lonely_modules)[:10]:
            issues.append(f"  - {name}")
        if len(lonely_modules) > 10:
            issues.append(f"  ... and {len(lonely_modules) - 10} more")

    # Graph density
    possible_edges = len(all_ids) * (len(all_ids) - 1) / 2
    density = len(rels) / possible_edges if possible_edges > 0 else 0
    avg_degree = sum(len(adj.get(eid, set())) for eid in all_ids) / len(all_ids) if all_ids else 0

    issues.append(f"\nGRAPH METRICS:")
    issues.append(f"  Density:         {density:.4f} ({density*100:.2f}%)")
    issues.append(f"  Avg degree:      {avg_degree:.1f}")
    issues.append(f"  Components:      {len(components)}")
    issues.append(f"  Largest comp:    {len(components[0]) if components else 0} / {len(all_ids)} entities")
    issues.append(f"  Orphans:         {len(orphans)}")
    issues.append(f"  Unlinked specs:  {len(unimpl_specs)}")

    for line in issues:
        print(f"  {line}")

    return orphans, components, unimpl_specs, lonely_modules


def suggest_improvements(orphans, unimpl_specs, lonely_modules, em):
    print("\n" + "=" * 70)
    print("  9. RECOMMENDED IMPROVEMENTS")
    print("=" * 70)

    improvements = []

    if orphans:
        improvements.append({
            "priority": "HIGH",
            "action": f"Connect {len(orphans)} orphan entities",
            "detail": "Entities with zero relations provide no graph value. Wire them to related entities or remove them.",
            "count": len(orphans),
        })

    if unimpl_specs:
        improvements.append({
            "priority": "HIGH",
            "action": f"Link {len(unimpl_specs)} unlinked specs to modules/tech nodes",
            "detail": f"Specs without relations: {', '.join(unimpl_specs)}",
            "count": len(unimpl_specs),
        })

    if lonely_modules:
        improvements.append({
            "priority": "MEDIUM",
            "action": f"Enrich {len(lonely_modules)} weakly connected modules",
            "detail": "Modules with no import relations miss dependency tracking.",
            "count": len(lonely_modules),
        })

    improvements.append({
        "priority": "MEDIUM",
        "action": "Add 'tested_by' relations (module -> test file)",
        "detail": "129 test files exist but aren't in the graph. Test coverage becomes queryable.",
        "count": 129,
    })

    improvements.append({
        "priority": "MEDIUM",
        "action": "Add 'workflow' entity type + 'triggered_by' relations",
        "detail": "36 GitHub Actions workflows aren't in the graph. Would enable workflow impact analysis.",
        "count": 36,
    })

    improvements.append({
        "priority": "LOW",
        "action": "Add 'documented_in' relations (module -> wiki page)",
        "detail": "69 wiki pages exist. Linking them enables doc coverage queries.",
        "count": 69,
    })

    for imp in improvements:
        print(f"\n  [{imp['priority']:6s}] {imp['action']}")
        print(f"          {imp['detail']}")

    return improvements


if __name__ == "__main__":
    em, rels = load_graph()
    adj, adj_out, adj_in, rel_map = build_adjacency(em, rels)

    degree, in_deg, out_deg = analyze_centrality(em, rels, adj, adj_out, adj_in)
    betweenness = analyze_betweenness(em, adj)
    pr = analyze_pagerank(em, adj_out, adj_in)
    cliques = detect_cliques(em, adj)
    clusters = detect_clusters(em, adj)
    roots, leaves, intermediates, isolated = map_hierarchy(em, adj_out, adj_in)
    map_domain_trees(em, rels, adj)
    orphans, components, unimpl_specs, lonely = run_diagnostics(
        em, rels, adj, adj_in, adj_out, degree, betweenness
    )
    suggest_improvements(orphans, unimpl_specs, lonely, em)
