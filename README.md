# Federated Catalog Crawler Prototype

Prototype federated DCAT catalog crawler for Construct-X / EDC research demos.

The goal is to aggregate DCAT JSON-LD catalog responses from multiple dataspace connectors and expose a domain-aware discovery layer over heterogeneous AEC datasets such as AAS and BIM/IFC. This supports Construct-DCAT semantic anchoring research; it is not a production Federated Catalog Crawler reimplementation.

## Research Story

The prototype demonstrates three points:

1. Federation makes scattered datasets findable across connectors.
2. Construct-DCAT typed anchoring makes discovery domain-aware.
3. Catalog provenance can resolve which participant served a dataset without making the catalog an authoritative membership registry.

The acceptance tests encode these demos.

## Architecture

Two seams are deliberately stable:

```text
CatalogSource.request_catalog(node, identity) -> JSON-LD dict
CatalogSink.clear_graph(connector_id)
CatalogSink.write_catalog(connector_id, graph)
```

`CatalogSource` is the fetch seam:

- `MockCatalogSource`: serves static JSON-LD mock catalogs.
- `EdcDspCatalogSource`: documented stub for later real EDC/DSP catalog requests.

`CatalogSink` is the storage seam:

- `GraphDbSink`: writes RDF into GraphDB named graphs.
- `MemoryCatalogSink`: in-memory test/demo sink.

Each live connector catalog is written into:

```text
urn:catalog:<connectorId>
```

This keeps provider provenance available for discovery queries.

## Project Layout

```text
fedcat/
  config.py
  ui/
    index.html
  seams/
    source.py
    sink.py
  sparql/
    client.py
    queries.py
  crawler/
    orchestrator.py
    parse.py
  discovery/
    api.py
    service.py
  cli.py
data/
  catalogs/
  node-directory.json
docs/
  assets/
    catalog-index-ui-preview.png
  catalog-index-ui-clickable.html
tests/
docker-compose.yml
pyproject.toml
Makefile
```

## Install

```bash
cd federated-catalog-crawler
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## Run Tests

```bash
.venv/bin/pytest
```

or:

```bash
make test
```

## Run The In-Memory Demo

The demo does not require GraphDB:

```bash
.venv/bin/fedcat demo
```

It crawls the mock connectors into an in-memory named-graph sink and prints:

- Demo 1: baseline federated dataset union.
- Demo 2: BIM typed-discovery subset.
- Demo 3: provider resolution for `D1`.

## Run With GraphDB

Start GraphDB:

```bash
make up
```

Create the `fedcat` repository:

```bash
make graphdb-repo
```

Crawl mock catalogs into GraphDB:

```bash
make crawl
```

This also writes the latest connector crawl status to `data/crawl-status.json`,
which is intentionally ignored by git.

Query:

```bash
.venv/bin/fedcat query all
.venv/bin/fedcat query type BIMDataset
.venv/bin/fedcat query policy
.venv/bin/fedcat query provider D1
```

Start the JSON API:

```bash
make api
```

Open the catalog index UI:

```text
http://127.0.0.1:8000/
```

## Catalog Index UI

![Catalog index UI preview](docs/assets/catalog-index-ui-preview.png)

The catalog index is a read-only UI over the discovery API. It shows the latest
crawl status, dataset totals, type/connector/policy filters, and text search
over the indexed catalog payload. Selecting a dataset opens the detail drawer,
which fetches provider provenance from `GET /datasets/{id}/provider` and shows
the note that catalog provenance is not authoritative membership registry data.

A standalone clickable documentation snapshot is also available at:

```text
docs/catalog-index-ui-clickable.html
```

That file embeds the current demo dataset/status/provider snapshot, so it can
be opened directly from the repository without running GraphDB or FastAPI.

Routes:

```text
GET /
GET /datasets
GET /datasets/by-type/BIMDataset
GET /datasets/by-type/AASDataset
GET /datasets/D1/provider
GET /datasets/with-policy
GET /status
```

The UI is served by FastAPI from `fedcat/ui/` and only uses the discovery API
over HTTP/JSON. It does not query GraphDB, construct SPARQL, or import any
storage client.

The documentation snapshot in `docs/` follows the same visual design as the
served UI, but uses embedded static data for offline review.

## Mock Federation

The node directory is:

```text
data/node-directory.json
```

It contains three live connectors and one dead connector:

- `connector-a`: serves `D1`, `D2`, `D3`.
- `connector-b`: serves `D5`, `D6`.
- `connector-c`: serves `D7`, `D8`.
- `connector-d-dead`: marked unavailable.

The required demo identifiers are present:

```text
D1, D2, D3, D5, D8
```

The BIM typed-discovery set is:

```text
D1, D5, D8
```

The AAS typed-discovery set is:

```text
D2, D6
```

## Vocabulary

Namespaces:

| Prefix | IRI |
| --- | --- |
| `dcat` | `http://www.w3.org/ns/dcat#` |
| `dcterms` | `http://purl.org/dc/terms/` |
| `dct` | `http://purl.org/dc/terms/` |
| `odrl` | `http://www.w3.org/ns/odrl/2/` |
| `cx` | `https://w3id.org/cx#` |

Construct-DCAT terms used by the prototype:

- `cx:AASDataset`
- `cx:BIMDataset`
- `cx:describesAssetType`
- `cx:usesOntology`
- `cx:hasAASSubmodel`
- `cx:alignsWithConcept`

The parser asserts the minimal subclass triples needed for reproducible typed discovery:

```text
cx:AASDataset rdfs:subClassOf dcat:Dataset
cx:BIMDataset rdfs:subClassOf dcat:Dataset
```

This avoids relying on a specific GraphDB reasoning ruleset.

## Going From Mock To Real EDC

Only the source seam should change.

Current:

```python
MockCatalogSource()
```

Future:

```python
EdcDspCatalogSource()
```

The real implementation belongs in `fedcat/seams/source.py` and should:

1. Build the DSP `CatalogRequest` matching the EDC/DSP version Construct-X pins.
2. POST to `{node.dsp_endpoint}/catalog/request`.
3. Present identity through DCP. This prototype deliberately stubs DCP, wallet lookup, VC presentation, and revocation.
4. Return the parsed JSON-LD `dcat:Catalog` response body.

The orchestrator, parser, sink, SPARQL queries, discovery service, API, and tests should not need to change.

## Out Of Scope

- SHACL/formal validation.
- DCP credential presentation.
- Revocation and wallet integration.
- Production scheduling/execution plans.
- Precision/recall/F1 evaluation.
- Production frontend build tooling.
- New `cx:` vocabulary invention.

## Definition Of Done

This repo is complete for the prototype when:

- `make demo` prints the three demo stories.
- `pytest` passes.
- Re-running crawl is idempotent.
- Every dataset result carries its serving connector.
- Discovery imports no HTTP or GraphDB client directly.
