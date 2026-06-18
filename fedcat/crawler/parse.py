from __future__ import annotations

import logging
import json
from dataclasses import dataclass

from rdflib import Graph, RDF, RDFS

from fedcat.vocab import CX, DCAT, DCTERMS


LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class ParseSummary:
    dataset_count: int
    aas_count: int
    bim_count: int
    warnings: list[str]


def parse_catalog_jsonld(catalog_json: dict) -> tuple[Graph, ParseSummary]:
    graph = Graph()
    _bind_prefixes(graph)
    graph.parse(data=json.dumps(catalog_json), format="json-ld")
    _add_construct_dcat_vocabulary(graph)

    datasets = set(graph.subjects(RDF.type, DCAT.Dataset))
    aas = set(graph.subjects(RDF.type, CX.AASDataset))
    bim = set(graph.subjects(RDF.type, CX.BIMDataset))
    datasets |= aas | bim

    warnings: list[str] = []
    if not datasets:
        warnings.append("catalog contains no dcat:Dataset resources")

    for dataset in sorted(datasets, key=str):
        if not list(graph.objects(dataset, DCTERMS.title)):
            warnings.append(f"{dataset} is missing dcterms:title")
        if not list(graph.objects(dataset, DCTERMS.identifier)):
            warnings.append(f"{dataset} is missing dcterms:identifier")

    for warning in warnings:
        LOGGER.warning(warning)

    summary = ParseSummary(
        dataset_count=len(datasets),
        aas_count=len(aas),
        bim_count=len(bim),
        warnings=warnings,
    )
    return graph, summary


def _bind_prefixes(graph: Graph) -> None:
    graph.bind("dcat", DCAT)
    graph.bind("dcterms", DCTERMS)
    graph.bind("dct", DCTERMS)
    graph.bind("cx", CX)


def _add_construct_dcat_vocabulary(graph: Graph) -> None:
    graph.add((CX.AASDataset, RDFS.subClassOf, DCAT.Dataset))
    graph.add((CX.BIMDataset, RDFS.subClassOf, DCAT.Dataset))
    # TODO(vocab): Load the canonical Construct-DCAT ontology file when it is
    # available instead of asserting this tiny demo vocabulary in code.
