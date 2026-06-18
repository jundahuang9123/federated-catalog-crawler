from __future__ import annotations

import json
from abc import ABC, abstractmethod
from pathlib import Path

from fedcat.config import CrawlerIdentity, DATA_DIR, NodeRef


class CatalogUnavailable(RuntimeError):
    """Raised when a connector cannot return a catalog."""


class CatalogSource(ABC):
    @abstractmethod
    def request_catalog(self, node: NodeRef, identity: CrawlerIdentity) -> dict:
        """Return a DCAT catalog as a JSON-LD dict.

        Mock implementations return static parsed JSON. A real EDC/DSP
        implementation will POST a DSP CatalogRequest to `node.dsp_endpoint`,
        present `identity`, and return the JSON-LD body of the dcat:Catalog
        response. Callers must not assume how the catalog was obtained.

        Raises:
            CatalogUnavailable: when a node is dead, unreachable, or rejects the request.
        """


class MockCatalogSource(CatalogSource):
    def __init__(self, data_dir: Path = DATA_DIR) -> None:
        self.data_dir = data_dir

    def request_catalog(self, node: NodeRef, identity: CrawlerIdentity) -> dict:
        if node.dead:
            raise CatalogUnavailable(f"Mock node is marked dead: {node.connector_id}")
        if not node.mock_file:
            raise CatalogUnavailable(f"Mock node has no mockFile: {node.connector_id}")
        path = self.data_dir / node.mock_file
        if not path.exists():
            raise CatalogUnavailable(f"Mock catalog file missing for {node.connector_id}: {path}")
        return json.loads(path.read_text(encoding="utf-8"))


class EdcDspCatalogSource(CatalogSource):
    def request_catalog(self, node: NodeRef, identity: CrawlerIdentity) -> dict:
        """Request a catalog from a real EDC DSP endpoint.

        A production implementation should:

        1. Build a DSP CatalogRequest with the EDC/Construct-X pinned DSP
           version and `dspace:` message structure.
        2. POST that request to `{node.dsp_endpoint}/catalog/request`.
        3. Present `identity` through the DCP handshake. This prototype
           explicitly stubs DCP, credential presentation, wallet lookup, and
           revocation checks.
        4. Return the parsed JSON-LD body of the `dcat:Catalog` response.
        5. Map connector/version-specific quirks inside this class only.

        The orchestrator, parser, sink, and discovery layer must remain
        unchanged when this source replaces `MockCatalogSource`.
        """
        raise NotImplementedError("Real EDC DSP catalog requests are out of scope for this prototype")

