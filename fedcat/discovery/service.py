from __future__ import annotations

from urllib.parse import unquote

from rdflib import URIRef

from fedcat.config import NodeRef
from fedcat.discovery.models import DatasetResult, ProviderResult
from fedcat.sparql import queries
from fedcat.sparql.client import SparqlClient
from fedcat.vocab import CX


class DiscoveryService:
    def __init__(self, sparql_client: SparqlClient, nodes: list[NodeRef]) -> None:
        self.sparql_client = sparql_client
        self.nodes_by_connector = {node.connector_id: node for node in nodes}

    def list_all_datasets(self) -> list[DatasetResult]:
        return self._rows_to_datasets(self.sparql_client.select(queries.LIST_ALL_DATASETS))

    def discover_by_type(self, cx_type: str) -> list[DatasetResult]:
        target_type = _cx_type_iri(cx_type)
        return self._rows_to_datasets(
            self.sparql_client.select(queries.DISCOVER_BY_TYPE, {"targetType": target_type})
        )

    def resolve_provider(self, dataset_id_or_iri: str) -> ProviderResult | None:
        target = unquote(dataset_id_or_iri)
        identifier = target if not target.startswith(("http://", "https://", "urn:")) else "__no_identifier_match__"
        dataset_iri = target if target.startswith(("http://", "https://", "urn:")) else "urn:fedcat:no-iri"
        rows = self.sparql_client.select(
            queries.RESOLVE_PROVIDER,
            {"targetDataset": dataset_iri, "targetIdentifier": identifier},
        )
        datasets = self._rows_to_datasets(rows)
        if not datasets:
            return None
        dataset = datasets[0]
        return ProviderResult(
            dataset_iri=dataset.dataset_iri,
            identifier=dataset.identifier,
            title=dataset.title,
            connector_id=dataset.connector_id,
            participant_id=dataset.participant_id,
            dsp_endpoint=dataset.dsp_endpoint,
        )

    def datasets_with_policy(self) -> list[DatasetResult]:
        return self._rows_to_datasets(self.sparql_client.select(queries.DATASETS_WITH_POLICY))

    def _rows_to_datasets(self, rows: list[dict[str, str]]) -> list[DatasetResult]:
        results: list[DatasetResult] = []
        seen: set[tuple[str, str]] = set()
        for row in rows:
            connector_id = _connector_from_graph(row["graph"])
            node = self.nodes_by_connector.get(connector_id)
            if not node:
                continue
            key = (row["dataset"], connector_id)
            if key in seen:
                continue
            seen.add(key)
            results.append(
                DatasetResult(
                    dataset_iri=row["dataset"],
                    identifier=row.get("identifier"),
                    title=row.get("title"),
                    dataset_type=row.get("declaredType", ""),
                    connector_id=connector_id,
                    participant_id=node.participant_id,
                    dsp_endpoint=str(node.dsp_endpoint),
                    policy_iri=row.get("policy"),
                )
            )
        return results


def _connector_from_graph(graph_iri: str) -> str:
    return graph_iri.removeprefix("urn:catalog:")


def _cx_type_iri(cx_type: str) -> str:
    if cx_type.startswith(("http://", "https://")):
        return cx_type
    normalized = cx_type.removeprefix("cx:")
    return str(URIRef(CX[normalized]))

