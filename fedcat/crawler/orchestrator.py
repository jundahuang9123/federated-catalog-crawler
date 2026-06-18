from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from fedcat.config import CrawlerIdentity, NodeRef
from fedcat.crawler.parse import ParseSummary, parse_catalog_jsonld
from fedcat.seams.sink import CatalogSink
from fedcat.seams.source import CatalogSource, CatalogUnavailable


@dataclass(frozen=True)
class CrawlStatus:
    connector_id: str
    participant_id: str
    status: str
    dataset_count: int = 0
    aas_count: int = 0
    bim_count: int = 0
    warnings: tuple[str, ...] = ()
    message: str = ""
    timestamp: datetime = datetime.now(timezone.utc)


class CrawlerOrchestrator:
    def __init__(self, source: CatalogSource, sink: CatalogSink, identity: CrawlerIdentity) -> None:
        self.source = source
        self.sink = sink
        self.identity = identity

    def crawl(self, nodes: list[NodeRef]) -> list[CrawlStatus]:
        statuses: list[CrawlStatus] = []
        for node in nodes:
            statuses.append(self._crawl_node(node))
        # TODO: periodic execution plan (cf. FCC execution plans).
        return statuses

    def _crawl_node(self, node: NodeRef) -> CrawlStatus:
        try:
            catalog = self.source.request_catalog(node, self.identity)
        except CatalogUnavailable as exc:
            return CrawlStatus(
                connector_id=node.connector_id,
                participant_id=node.participant_id,
                status="unavailable",
                message=str(exc),
                timestamp=datetime.now(timezone.utc),
            )

        try:
            graph, summary = parse_catalog_jsonld(catalog)
        except Exception as exc:
            return CrawlStatus(
                connector_id=node.connector_id,
                participant_id=node.participant_id,
                status="parse_error",
                message=str(exc),
                timestamp=datetime.now(timezone.utc),
            )

        self.sink.write_catalog(node.connector_id, graph)
        return _ok_status(node, summary)


def _ok_status(node: NodeRef, summary: ParseSummary) -> CrawlStatus:
    return CrawlStatus(
        connector_id=node.connector_id,
        participant_id=node.participant_id,
        status="ok",
        dataset_count=summary.dataset_count,
        aas_count=summary.aas_count,
        bim_count=summary.bim_count,
        warnings=tuple(summary.warnings),
        message=(
            f"{node.connector_id} -> {summary.dataset_count} datasets "
            f"({summary.aas_count} AAS, {summary.bim_count} BIM)"
        ),
        timestamp=datetime.now(timezone.utc),
    )

