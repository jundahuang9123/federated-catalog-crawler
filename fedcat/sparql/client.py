from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import httpx
from rdflib import Dataset, Graph, URIRef

from fedcat.config import AppSettings


BindingRow = dict[str, str]


class SparqlClient(ABC):
    @abstractmethod
    def select(self, query: str, bindings: dict[str, str] | None = None) -> list[BindingRow]:
        """Run a SELECT query and return simple string bindings."""


class GraphDbSparqlClient(SparqlClient):
    def __init__(self, settings: AppSettings) -> None:
        self.settings = settings

    def select(self, query: str, bindings: dict[str, str] | None = None) -> list[BindingRow]:
        query = _apply_values(query, bindings or {})
        response = httpx.get(
            self.settings.sparql_query_url,
            params={"query": query},
            headers={"Accept": "application/sparql-results+json"},
            timeout=30,
        )
        response.raise_for_status()
        return _rows_from_sparql_json(response.json())


class MemorySparqlClient(SparqlClient):
    def __init__(self, named_graphs: dict[str, Graph]) -> None:
        self.dataset = Dataset()
        for connector_id, graph in named_graphs.items():
            context = self.dataset.graph(URIRef(f"urn:catalog:{connector_id}"))
            for triple in graph:
                context.add(triple)

    def select(self, query: str, bindings: dict[str, str] | None = None) -> list[BindingRow]:
        query = _apply_values(query, bindings or {})
        result = self.dataset.query(query)
        rows: list[BindingRow] = []
        for row in result:
            row_dict: BindingRow = {}
            labels = [str(label) for label in result.vars]
            for label, value in zip(labels, row):
                if value is not None:
                    row_dict[label] = str(value)
            rows.append(row_dict)
        return rows


def _rows_from_sparql_json(data: dict[str, Any]) -> list[BindingRow]:
    rows: list[BindingRow] = []
    for binding in data.get("results", {}).get("bindings", []):
        row = {}
        for key, value in binding.items():
            row[key] = value["value"]
        rows.append(row)
    return rows


def _apply_values(query: str, bindings: dict[str, str]) -> str:
    for key, value in bindings.items():
        if key.endswith("Iri"):
            rendered = f"<{value}>"
        elif value.startswith("http://") or value.startswith("https://") or value.startswith("urn:"):
            rendered = f"<{value}>"
        else:
            rendered = f'"{value}"'
        query = query.replace(f"?{key}", rendered)
    return query

