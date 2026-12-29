"""Tests for shared.graph_store and multi-costume character graph resolution."""

from pathlib import Path

from agents.agent1_characters.manage_characters import (
    add_outfit,
    resolve_character_for_scene,
    upsert_character,
)
from shared.graph_store import GraphStore


def test_graph_store_upsert_link_and_subgraph(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "graph.json", domain="world")
    store.upsert_node("loc_city", "location", "Neo Veridia", {"weather": "neon rain"})
    store.upsert_node("mood_tense", "mood", "Noir Suspense", {"palette": "cyan/amber"})
    store.upsert_node("loc_unused", "location", "Far Moon", {})
    store.link_nodes("loc_city", "mood_tense", "HAS_MOOD")
    store.save()

    reloaded = GraphStore(tmp_path / "graph.json", domain="world")
    sub = reloaded.query_subgraph(["loc_city"], max_depth=1)
    assert "loc_city" in sub["nodes"]
    assert "mood_tense" in sub["nodes"]
    assert "loc_unused" not in sub["nodes"]
    assert len(sub["edges"]) == 1


def test_character_multiple_costumes(monkeypatch, tmp_path: Path) -> None:
    char_graph = tmp_path / "characters" / "graph.json"

    def fake_store():
        return GraphStore(char_graph, domain="characters")

    monkeypatch.setattr(
        "agents.agent1_characters.manage_characters.get_character_store", fake_store
    )

    upsert_character("char_aria", "Aria", {"hair": "silver", "eyes": "amber"})
    add_outfit(
        "char_aria",
        "outfit_aria_casual",
        "Streetwear",
        {"jacket": "denim"},
        is_default=True,
        context="casual",
    )
    add_outfit(
        "char_aria",
        "outfit_aria_armor",
        "Valkyrie Armor",
        {"armor": "obsidian plate"},
        is_default=False,
        context="battle",
    )

    default_res = resolve_character_for_scene("char_aria")
    assert default_res["outfit"]["id"] == "outfit_aria_casual"

    battle_res = resolve_character_for_scene("char_aria", outfit_id="outfit_aria_armor")
    assert battle_res["outfit"]["id"] == "outfit_aria_armor"
    assert battle_res["character"]["attributes"]["hair"] == "silver"
