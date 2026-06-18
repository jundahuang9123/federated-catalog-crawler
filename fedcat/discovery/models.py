from __future__ import annotations

from pydantic import BaseModel, Field


class DatasetResult(BaseModel):
    dataset_iri: str
    identifier: str | None
    title: str | None
    dataset_type: str
    connector_id: str
    participant_id: str
    dsp_endpoint: str
    policy_iri: str | None = None


class ProviderResult(BaseModel):
    dataset_iri: str
    identifier: str | None
    title: str | None
    connector_id: str
    participant_id: str
    dsp_endpoint: str
    note: str = (
        "Provider is derived from catalog provenance: the named graph that served the dataset. "
        "It is not authoritative membership registry data."
    )


class CrawlSummary(BaseModel):
    connector_id: str
    participant_id: str
    status: str
    dataset_count: int
    aas_count: int
    bim_count: int
    message: str


class ConnectorStatusResult(BaseModel):
    connector_id: str
    participant_id: str
    status: str
    dataset_count: int
    aas_count: int = 0
    bim_count: int = 0
    message: str = ""
    warnings: list[str] = Field(default_factory=list)
    last_seen: str | None = None


class CrawlStatusResult(BaseModel):
    last_crawl: str | None = None
    connectors: list[ConnectorStatusResult] = Field(default_factory=list)
