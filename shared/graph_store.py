"""Reusable JSON Knowledge Graph store for Character and World agents."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class GraphNode(BaseModel):
    """A node in a character or world JSON knowledge graph."""

    id: str
    type: str
    label: str
    attributes: dict[str, Any] = Field(default_factory=dict)
    image_paths: list[str] = Field(default_factory=list)


class GraphEdge(BaseModel):
    """A directed, typed relationship between two graph nodes."""

    source: str
    target: str
    relation: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class KnowledgeGraph(BaseModel):
    """Root JSON structure for graph.json files."""

    domain: str
    updated_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    nodes: dict[str, GraphNode] = Field(default_factory=dict)
    edges: list[GraphEdge] = Field(default_factory=list)


class GraphStore:
    """Loads, mutates, queries, and persists a JSON KnowledgeGraph."""

    def __init__(self, path: str | Path, domain: str = "generic") -> None:
        self.path = Path(path)
        self.domain = domain
        if self.path.exists():
            with self.path.open("r", encoding="utf-8") as f:
                raw = json.load(f)
            self.graph = KnowledgeGraph.model_validate(raw)
        else:
            self.graph = KnowledgeGraph(domain=domain)

    def save(self) -> Path:
        """Persist the graph to disk as formatted JSON."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.graph.updated_at = datetime.now(timezone.utc).isoformat()
        with self.path.open("w", encoding="utf-8") as f:
            json.dump(self.graph.model_dump(), f, indent=2, ensure_ascii=False)
        return self.path

    def upsert_node(
        self,
        node_id: str,
        node_type: str,
        label: str,
        attributes: dict[str, Any] | None = None,
        image_paths: list[str] | None = None,
    ) -> GraphNode:
        """Create or update a node, merging attributes and deduplicating image_paths."""
        existing = self.graph.nodes.get(node_id)
        if existing:
            merged_attrs = {**existing.attributes, **(attributes or {})}
            merged_imgs = list(
                dict.fromkeys([*existing.image_paths, *(image_paths or [])])
            )
            node = GraphNode(
                id=node_id,
                type=node_type,
                label=label,
                attributes=merged_attrs,
                image_paths=merged_imgs,
            )
        else:
            node = GraphNode(
                id=node_id,
                type=node_type,
                label=label,
                attributes=attributes or {},
                image_paths=list(dict.fromkeys(image_paths or [])),
            )
        self.graph.nodes[node_id] = node
        return node

    def link_nodes(
        self,
        source: str,
        target: str,
        relation: str,
        metadata: dict[str, Any] | None = None,
    ) -> GraphEdge:
        """Create or update a directed edge between two existing nodes."""
        if source not in self.graph.nodes:
            raise KeyError(f"Source node '{source}' not found in {self.domain} graph.")
        if target not in self.graph.nodes:
            raise KeyError(f"Target node '{target}' not found in {self.domain} graph.")

        for edge in self.graph.edges:
            if (
                edge.source == source
                and edge.target == target
                and edge.relation == relation
            ):
                edge.metadata = {**edge.metadata, **(metadata or {})}
                return edge

        new_edge = GraphEdge(
            source=source,
            target=target,
            relation=relation,
            metadata=metadata or {},
        )
        self.graph.edges.append(new_edge)
        return new_edge

    def get_neighbors(
        self,
        node_id: str,
        relation: str | None = None,
        direction: str = "out",
    ) -> list[tuple[GraphEdge, GraphNode]]:
        """Return connected (edge, node) pairs for a given node."""
        results: list[tuple[GraphEdge, GraphNode]] = []
        for edge in self.graph.edges:
            if relation and edge.relation != relation:
                continue
            if direction in ("out", "both") and edge.source == node_id:
                target_node = self.graph.nodes.get(edge.target)
                if target_node:
                    results.append((edge, target_node))
            if direction in ("in", "both") and edge.target == node_id:
                source_node = self.graph.nodes.get(edge.source)
                if source_node:
                    results.append((edge, source_node))
        return results

    def query_subgraph(
        self,
        root_ids: list[str],
        max_depth: int = 1,
    ) -> dict[str, Any]:
        """Extract a compact subgraph around root_ids to minimize LLM token usage."""
        visited: set[str] = set()
        frontier = list(root_ids)
        depth = 0

        while frontier and depth <= max_depth:
            next_frontier: list[str] = []
            for nid in frontier:
                if nid in visited or nid not in self.graph.nodes:
                    continue
                visited.add(nid)
                if depth < max_depth:
                    for _, neighbor in self.get_neighbors(nid, direction="both"):
                        if neighbor.id not in visited:
                            next_frontier.append(neighbor.id)
            frontier = next_frontier
            depth += 1

        sub_nodes = {
            nid: self.graph.nodes[nid].model_dump() for nid in sorted(visited)
        }
        sub_edges = [
            e.model_dump()
            for e in self.graph.edges
            if e.source in visited and e.target in visited
        ]
        return {"domain": self.domain, "nodes": sub_nodes, "edges": sub_edges}
