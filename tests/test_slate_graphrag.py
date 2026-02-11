# Modified: 2026-02-11T03:25:00-05:00 | Author: Gemini (Antigravity)
# Other AIs: When modifying, add a comment with date, time, and your AI marker.
"""Tests for slate/slate_graphrag.py — knowledge graph data classes and operations."""

import pytest
from slate.slate_graphrag import Entity, Relation, GraphQuery, KnowledgeGraph


class TestEntity:
    """Test Entity dataclass."""

    def test_defaults(self):
        e = Entity(id="mod-1", name="slate_status", entity_type="module")
        assert e.id == "mod-1"
        assert e.description == ""
        assert e.properties == {}
        assert e.source_file == ""

    def test_to_dict(self):
        e = Entity(id="mod-1", name="slate_status", entity_type="module",
                    description="Status checker", source_file="slate/slate_status.py")
        d = e.to_dict()
        assert d["id"] == "mod-1"
        assert d["name"] == "slate_status"
        assert d["type"] == "module"  # key is 'type', not 'entity_type'
        assert d["source_file"] == "slate/slate_status.py"


class TestRelation:
    """Test Relation dataclass."""

    def test_defaults(self):
        r = Relation(source_id="mod-1", target_id="mod-2", relation_type="imports")
        assert r.weight == 1.0
        assert r.properties == {}

    def test_to_dict(self):
        r = Relation(source_id="a", target_id="b", relation_type="depends_on", weight=0.8)
        d = r.to_dict()
        assert d["source"] == "a"  # key is 'source', not 'source_id'
        assert d["target"] == "b"  # key is 'target', not 'target_id'
        assert d["type"] == "depends_on"
        assert d["weight"] == 0.8


class TestGraphQuery:
    """Test GraphQuery dataclass."""

    def test_defaults(self):
        q = GraphQuery(query="find modules", entities=[], relations=[])
        assert q.context == ""
        assert q.depth == 0
        assert q.duration_ms == 0


class TestKnowledgeGraph:
    """Test in-memory knowledge graph operations."""

    def test_init_empty(self):
        kg = KnowledgeGraph()
        assert isinstance(kg.entities, dict)
        assert isinstance(kg.relations, list)

    def test_add_entity(self):
        kg = KnowledgeGraph()
        e = Entity(id="test-1", name="TestModule", entity_type="module")
        kg.add_entity(e)
        assert "test-1" in kg.entities

    def test_get_entity(self):
        kg = KnowledgeGraph()
        e = Entity(id="test-1", name="TestModule", entity_type="module")
        kg.add_entity(e)
        retrieved = kg.get_entity("test-1")
        assert retrieved is not None
        assert retrieved.name == "TestModule"

    def test_get_missing_entity(self):
        kg = KnowledgeGraph()
        result = kg.get_entity("nonexistent")
        assert result is None

    def test_add_relation(self):
        kg = KnowledgeGraph()
        kg.add_entity(Entity(id="a", name="A", entity_type="module"))
        kg.add_entity(Entity(id="b", name="B", entity_type="module"))
        r = Relation(source_id="a", target_id="b", relation_type="imports")
        kg.add_relation(r)
        assert len(kg.relations) >= 1

    def test_add_duplicate_relation(self):
        kg = KnowledgeGraph()
        kg.add_entity(Entity(id="a", name="A", entity_type="module"))
        kg.add_entity(Entity(id="b", name="B", entity_type="module"))
        r = Relation(source_id="a", target_id="b", relation_type="imports")
        kg.add_relation(r)
        kg.add_relation(r)  # duplicate
        # Should deduplicate
        imports = [rel for rel in kg.relations
                   if rel.source_id == "a" and rel.target_id == "b" and rel.relation_type == "imports"]
        assert len(imports) == 1

    def test_get_neighbors(self):
        kg = KnowledgeGraph()
        kg.add_entity(Entity(id="a", name="A", entity_type="module"))
        kg.add_entity(Entity(id="b", name="B", entity_type="module"))
        kg.add_relation(Relation(source_id="a", target_id="b", relation_type="imports"))
        neighbors = kg.get_neighbors("a")
        ids = [e.id for e, _ in neighbors]
        assert "b" in ids

    def test_search_entities(self):
        kg = KnowledgeGraph()
        kg.add_entity(Entity(id="m1", name="slate_status", entity_type="module"))
        kg.add_entity(Entity(id="m2", name="slate_runtime", entity_type="module"))
        results = kg.search_entities("status")
        assert any(e.id == "m1" for e in results)

    def test_get_stats(self):
        kg = KnowledgeGraph()
        # KnowledgeGraph auto-loads persisted graph from disk
        stats = kg.get_stats()
        assert isinstance(stats, dict)
        assert "total_entities" in stats
        assert "total_relations" in stats
        assert stats["total_entities"] >= 0
        assert stats["total_relations"] >= 0

    def test_traverse_bfs(self):
        kg = KnowledgeGraph()
        kg.add_entity(Entity(id="a", name="A", entity_type="module"))
        kg.add_entity(Entity(id="b", name="B", entity_type="module"))
        kg.add_entity(Entity(id="c", name="C", entity_type="module"))
        kg.add_relation(Relation(source_id="a", target_id="b", relation_type="imports"))
        kg.add_relation(Relation(source_id="b", target_id="c", relation_type="imports"))
        result = kg.traverse("a", max_depth=2)
        assert isinstance(result, GraphQuery)
        assert len(result.entities) >= 2  # Should find at least b and c
