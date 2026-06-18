from __future__ import annotations

import ast
from pathlib import Path

from fedcat.config import default_settings, load_node_directory
from fedcat.crawler.orchestrator import CrawlerOrchestrator
from fedcat.discovery.service import DiscoveryService
from fedcat.seams.sink import MemoryCatalogSink
from fedcat.seams.source import MockCatalogSource
from fedcat.sparql.client import MemorySparqlClient
from fedcat.sparql.queries import PREFIXES


def _crawl_demo():
    settings = default_settings()
    nodes = load_node_directory(settings.node_directory_path).nodes
    sink = MemoryCatalogSink()
    statuses = CrawlerOrchestrator(MockCatalogSource(), sink, settings.identity).crawl(nodes)
    service = DiscoveryService(MemorySparqlClient(sink.graphs), nodes)
    return nodes, sink, statuses, service


def _ids(results):
    return {result.identifier for result in results}


def test_demo_1_federation_makes_scattered_data_findable():
    _nodes, _sink, statuses, service = _crawl_demo()

    assert {status.connector_id for status in statuses if status.status == "ok"} == {
        "connector-a",
        "connector-b",
        "connector-c",
    }
    dead = [status for status in statuses if status.connector_id == "connector-d-dead"]
    assert dead and dead[0].status == "unavailable"

    baseline = service.list_all_datasets()
    assert {"D1", "D2", "D3", "D5", "D8"}.issubset(_ids(baseline))
    assert _ids(baseline) == {"D1", "D2", "D3", "D5", "D6", "D7", "D8"}
    assert {result.connector_id for result in baseline} == {"connector-a", "connector-b", "connector-c"}


def test_demo_2_semantic_anchoring_finds_bim_subset():
    _nodes, _sink, _statuses, service = _crawl_demo()

    baseline = service.list_all_datasets()
    bim = service.discover_by_type("BIMDataset")
    aas = service.discover_by_type("AASDataset")

    assert _ids(bim) == {"D1", "D5", "D8"}
    assert _ids(aas) == {"D2", "D6"}
    assert _ids(bim) < _ids(baseline)
    assert {result.connector_id for result in bim} == {"connector-a", "connector-b", "connector-c"}


def test_demo_3_resolve_provider_from_named_graph_provenance():
    _nodes, _sink, _statuses, service = _crawl_demo()

    provider = service.resolve_provider("D1")

    assert provider is not None
    assert provider.connector_id == "connector-a"
    assert provider.participant_id == "did:web:participants.example:construct-a"
    assert str(provider.dsp_endpoint) == "https://connector-a.example/dsp"
    assert "not authoritative membership registry data" in provider.note


def test_policy_metadata_survives_crawling():
    _nodes, _sink, _statuses, service = _crawl_demo()

    with_policy = service.datasets_with_policy()

    assert _ids(with_policy) == {"D1", "D5"}
    assert all(result.policy_iri for result in with_policy)


def test_re_crawl_is_idempotent_for_memory_sink():
    settings = default_settings()
    nodes = load_node_directory(settings.node_directory_path).nodes
    sink = MemoryCatalogSink()
    orchestrator = CrawlerOrchestrator(MockCatalogSource(), sink, settings.identity)

    orchestrator.crawl(nodes)
    first_counts = {connector_id: len(graph) for connector_id, graph in sink.graphs.items()}
    orchestrator.crawl(nodes)
    second_counts = {connector_id: len(graph) for connector_id, graph in sink.graphs.items()}

    assert first_counts == second_counts


def test_discovery_layer_does_not_import_http_or_graphdb_clients():
    root = Path(__file__).resolve().parents[1] / "fedcat" / "discovery"
    forbidden = {"httpx", "requests", "SPARQLWrapper"}
    imports = set()
    for path in root.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.add(node.module.split(".")[0])

    assert not forbidden.intersection(imports)


def test_sparql_prefixes_are_unique_for_graphdb():
    prefix_names = [
        line.split()[1]
        for line in PREFIXES.splitlines()
        if line.startswith("PREFIX ")
    ]

    assert len(prefix_names) == len(set(prefix_names))
