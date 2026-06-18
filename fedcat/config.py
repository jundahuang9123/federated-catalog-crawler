from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, HttpUrl


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
NODE_DIRECTORY_PATH = DATA_DIR / "node-directory.json"


class NodeRef(BaseModel):
    connector_id: str = Field(alias="connectorId")
    participant_id: str = Field(alias="participantId")
    dsp_endpoint: HttpUrl | str = Field(alias="dspEndpoint")
    mock_file: str | None = Field(default=None, alias="mockFile")
    dead: bool = False

    @property
    def graph_iri(self) -> str:
        return f"urn:catalog:{self.connector_id}"


class CrawlerIdentity(BaseModel):
    did: str
    membership_vc: dict[str, Any] | None = None
    note: str = "stubbed - always accepted"


class AppSettings(BaseModel):
    graphdb_base_url: str = "http://localhost:7200"
    graphdb_repository: str = "fedcat"
    node_directory_path: Path = NODE_DIRECTORY_PATH
    identity: CrawlerIdentity = Field(
        default_factory=lambda: CrawlerIdentity(
            did="did:web:example.org:participants:junda-crawler",
            membership_vc={"type": "MembershipCredential", "stub": True},
        )
    )

    @property
    def sparql_query_url(self) -> str:
        return f"{self.graphdb_base_url.rstrip('/')}/repositories/{self.graphdb_repository}"

    @property
    def statements_url(self) -> str:
        return f"{self.graphdb_base_url.rstrip('/')}/repositories/{self.graphdb_repository}/statements"


class NodeDirectory(BaseModel):
    nodes: list[NodeRef]

    def by_connector_id(self) -> dict[str, NodeRef]:
        return {node.connector_id: node for node in self.nodes}


def load_node_directory(path: Path = NODE_DIRECTORY_PATH) -> NodeDirectory:
    return NodeDirectory.model_validate(json.loads(path.read_text(encoding="utf-8")))


def default_settings() -> AppSettings:
    return AppSettings()

