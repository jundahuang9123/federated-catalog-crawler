from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException

from fedcat.config import default_settings, load_node_directory
from fedcat.discovery.service import DiscoveryService
from fedcat.sparql.client import GraphDbSparqlClient


app = FastAPI(title="Federated Catalog Crawler Discovery API")


def get_service() -> DiscoveryService:
    settings = default_settings()
    node_directory = load_node_directory(settings.node_directory_path)
    return DiscoveryService(GraphDbSparqlClient(settings), node_directory.nodes)


@app.get("/datasets")
def list_datasets(service: DiscoveryService = Depends(get_service)):
    return service.list_all_datasets()


@app.get("/datasets/by-type/{cx_type}")
def datasets_by_type(cx_type: str, service: DiscoveryService = Depends(get_service)):
    return service.discover_by_type(cx_type)


@app.get("/datasets/{dataset_id}/provider")
def dataset_provider(dataset_id: str, service: DiscoveryService = Depends(get_service)):
    result = service.resolve_provider(dataset_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"Dataset not found: {dataset_id}")
    return result


@app.get("/datasets/with-policy")
def datasets_with_policy(service: DiscoveryService = Depends(get_service)):
    return service.datasets_with_policy()

