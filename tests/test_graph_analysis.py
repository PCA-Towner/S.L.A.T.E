# test_graph_analysis.py

import pytest
from collections import defaultdict
import json
from slate.graph_analysis import load_graph, build_adjacency, analyze_centrality, analyze_betweenness, analyze_pagerank

@pytest.fixture
def sample_data():
    with open("test_graph.json", "r") as f:
        data = json.load(f)
    return data["entities"], data["relations"]

def test_load_graph(tmp_path):
    # Create a temporary JSON file for testing
    entities = {"1": {}, "2": {}, "3": {}}
    relations = [{"source": "1", "target": "2"}, {"source": "2", "target": "3"}]
    with open(tmp_path / "test_graph.json", "w") as f:
        json.dump({"entities": entities, "relations": relations}, f)

    em, rels = load_graph(str(tmp_path / "test_graph.json"))
    assert len(em) == 3
    assert len(rels) == 2

def test_build_adjacency(sample_data):
    em, rels = sample_data
    adj, adj_out, adj_in, rel_map = build_adjacency(em, rels)

    assert "1" in adj and "2" in adj["1"]
    assert "2" in adj and "1" in adj["2"]
    assert "1" in adj_out and "2" in adj_out["1"]
    assert "2" in adj_in and "1" in adj_in["2"]
    assert (("1", "2")) in rel_map and len(rel_map[("1", "2")]) == 1

def test_analyze_centrality(sample_data):
    em, rels = sample_data
    adj, _, _, _ = build_adjacency(em, rels)
    degree, in_deg, out_deg = analyze_centrality(em, rels, adj, {}, {})

    assert len(degree) == 3
    assert "1" in degree and degree["1"] == 2
    assert "2" in degree and degree["2"] == 2

def test_analyze_betweenness(sample_data):
    em, _ = sample_data
    adj = build_adjacency(em, [])[0]
    betweenness = analyze_betweenness(em, adj)

    # Betweenness centrality should be zero for all nodes in an empty graph
    assert len(betweenness) == 3
    assert all(betweenness[node] == 0 for node in em.keys())

def test_analyze_pagerank(sample_data):
    em, rels = sample_data
    _, adj_out, adj_in, _ = build_adjacency(em, rels)
    pagerank = analyze_pagerank(em, adj_out, adj_in)

    # Pagerank values should sum up to 1 for all nodes
    assert len(pagerank) == 3
    assert abs(sum(pagerank.values()) - 1) < 0.001