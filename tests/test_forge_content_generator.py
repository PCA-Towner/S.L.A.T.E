# test_forge_content_generator.py

import pytest
from slate.forge_content_generator import NPC_DEFINITIONS

def test_npc_definitions_exist():
    assert len(NPC_DEFINITIONS) == 5

def test_npc_has_required_keys():
    npc = NPC_DEFINITIONS["sage"]
    assert all(key in npc for key in ["name", "tier", "icon", "location", "personality", "system_prompt", "topics"])

def test_npc_topics_are_unique():
    topics = {npc["name"].lower(): set(npc["topics"]) for npc in NPC_DEFINITIONS.values()}
    assert len(topics) == 5
    assert all(len(topic_set) > 0 for topic_set in topics.values())
    assert not any(set1 & set2 for set1, set2 in zip(*topics.values()) if set1 != set2)