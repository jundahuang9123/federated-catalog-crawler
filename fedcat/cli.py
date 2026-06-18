from __future__ import annotations

from typing import Annotated

import typer

from fedcat.config import default_settings, load_node_directory
from fedcat.crawler.orchestrator import CrawlerOrchestrator, CrawlStatus
from fedcat.crawler.status_store import clear_crawl_status, save_crawl_status
from fedcat.discovery.service import DiscoveryService
from fedcat.seams.sink import GraphDbSink, MemoryCatalogSink
from fedcat.seams.source import MockCatalogSource
from fedcat.sparql.client import GraphDbSparqlClient, MemorySparqlClient


app = typer.Typer(help="Federated DCAT catalog crawler prototype.")


@app.command()
def crawl() -> None:
    """Crawl mock catalogs into GraphDB named graphs."""
    settings = default_settings()
    nodes = load_node_directory(settings.node_directory_path).nodes
    orchestrator = CrawlerOrchestrator(MockCatalogSource(), GraphDbSink(settings), settings.identity)
    statuses = orchestrator.crawl(nodes)
    save_crawl_status(statuses)
    _print_statuses(statuses)


@app.command()
def reset() -> None:
    """Clear known connector graphs from GraphDB."""
    settings = default_settings()
    nodes = load_node_directory(settings.node_directory_path).nodes
    sink = GraphDbSink(settings)
    for node in nodes:
        sink.clear_graph(node.connector_id)
    clear_crawl_status()
    typer.echo(f"Cleared {len(nodes)} connector graphs.")


@app.command()
def query(
    kind: Annotated[str, typer.Argument(help="all | type | policy | provider")],
    value: Annotated[str | None, typer.Argument(help="Type name or dataset identifier")] = None,
) -> None:
    """Query GraphDB-backed discovery operations."""
    settings = default_settings()
    nodes = load_node_directory(settings.node_directory_path).nodes
    service = DiscoveryService(GraphDbSparqlClient(settings), nodes)
    if kind == "all":
        _print_datasets(service.list_all_datasets())
    elif kind == "type":
        if not value:
            raise typer.BadParameter("query type requires a cx type, e.g. BIMDataset")
        _print_datasets(service.discover_by_type(value))
    elif kind == "policy":
        _print_datasets(service.datasets_with_policy())
    elif kind == "provider":
        if not value:
            raise typer.BadParameter("query provider requires a dataset ID, e.g. D1")
        result = service.resolve_provider(value)
        typer.echo(result.model_dump_json(indent=2) if result else "not found")
    else:
        raise typer.BadParameter("kind must be one of: all, type, policy, provider")


@app.command()
def demo() -> None:
    """Run the full in-memory acceptance demo without GraphDB."""
    settings = default_settings()
    nodes = load_node_directory(settings.node_directory_path).nodes
    sink = MemoryCatalogSink()
    statuses = CrawlerOrchestrator(MockCatalogSource(), sink, settings.identity).crawl(nodes)
    service = DiscoveryService(MemorySparqlClient(sink.graphs), nodes)

    typer.echo("\nDemo 1 - Federation makes scattered data findable")
    _print_statuses(statuses)
    baseline = service.list_all_datasets()
    _print_datasets(baseline)

    typer.echo("\nDemo 2 - Semantic anchoring makes discovery domain-aware")
    typed = service.discover_by_type("BIMDataset")
    typer.echo(f"Baseline identifiers: {_identifiers(baseline)}")
    typer.echo(f"BIM identifiers:      {_identifiers(typed)}")
    _print_datasets(typed)

    typer.echo("\nDemo 3 - Catalog links to participant, is not the registry")
    provider = service.resolve_provider("D1")
    typer.echo(provider.model_dump_json(indent=2) if provider else "D1 not found")


def _print_statuses(statuses: list[CrawlStatus]) -> None:
    typer.echo("connector | participant | status | datasets | AAS | BIM | message")
    typer.echo("-" * 78)
    for status in statuses:
        typer.echo(
            f"{status.connector_id} | {status.participant_id} | {status.status} | "
            f"{status.dataset_count} | {status.aas_count} | {status.bim_count} | {status.message}"
        )


def _print_datasets(datasets) -> None:
    for dataset in datasets:
        typer.echo(
            f"{dataset.identifier or dataset.dataset_iri} | {dataset.title or '-'} | "
            f"{dataset.connector_id} | {dataset.dataset_type}"
        )


def _identifiers(datasets) -> list[str]:
    return sorted(dataset.identifier or dataset.dataset_iri for dataset in datasets)


if __name__ == "__main__":
    app()
