from __future__ import annotations

from abc import ABC, abstractmethod

import httpx
from rdflib import Graph

from fedcat.config import AppSettings


class CatalogSink(ABC):
    @abstractmethod
    def clear_graph(self, connector_id: str) -> None:
        """Clear the named graph for a connector."""

    @abstractmethod
    def write_catalog(self, connector_id: str, graph: Graph) -> None:
        """Replace the connector's named graph with `graph`.

        Implementations must be idempotent: clear then write, so re-crawls do
        not accumulate stale triples.
        """


class GraphDbSink(CatalogSink):
    def __init__(self, settings: AppSettings) -> None:
        self.settings = settings

    def clear_graph(self, connector_id: str) -> None:
        graph_iri = _graph_iri(connector_id)
        update = f"CLEAR GRAPH <{graph_iri}>"
        response = httpx.post(self.settings.statements_url, data={"update": update}, timeout=30)
        response.raise_for_status()

    def write_catalog(self, connector_id: str, graph: Graph) -> None:
        graph_iri = _graph_iri(connector_id)
        self.clear_graph(connector_id)
        data = graph.serialize(format="turtle")
        response = httpx.post(
            self.settings.statements_url,
            params={"context": f"<{graph_iri}>"},
            content=data,
            headers={"Content-Type": "text/turtle"},
            timeout=60,
        )
        response.raise_for_status()


class MemoryCatalogSink(CatalogSink):
    """In-memory sink used by tests and the CLI demo."""

    def __init__(self) -> None:
        self.graphs: dict[str, Graph] = {}

    def clear_graph(self, connector_id: str) -> None:
        self.graphs.pop(connector_id, None)

    def write_catalog(self, connector_id: str, graph: Graph) -> None:
        self.clear_graph(connector_id)
        self.graphs[connector_id] = Graph()
        self.graphs[connector_id] += graph


def _graph_iri(connector_id: str) -> str:
    return f"urn:catalog:{connector_id}"
