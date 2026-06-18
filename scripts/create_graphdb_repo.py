from __future__ import annotations

import httpx


GRAPHDB_BASE_URL = "http://localhost:7200"
REPOSITORY_ID = "fedcat"


def main() -> None:
    repo_url = f"{GRAPHDB_BASE_URL}/repositories/{REPOSITORY_ID}"
    try:
        response = httpx.get(repo_url, timeout=10)
        if response.status_code == 200:
            print(f"GraphDB repository already exists: {REPOSITORY_ID}")
            return
    except httpx.HTTPError:
        pass

    config_ttl = f"""
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#>.
@prefix rep: <http://www.openrdf.org/config/repository#>.
@prefix sr: <http://www.openrdf.org/config/repository/sail#>.
@prefix sail: <http://www.openrdf.org/config/sail#>.
@prefix graphdb: <http://www.ontotext.com/config/graphdb#>.

[] a rep:Repository ;
  rep:repositoryID "{REPOSITORY_ID}" ;
  rdfs:label "Federated Catalog Crawler" ;
  rep:repositoryImpl [
    rep:repositoryType "graphdb:SailRepository" ;
    sr:sailImpl [
      sail:sailType "graphdb:Sail" ;
      graphdb:ruleset "empty" ;
      graphdb:entity-id-size "32" ;
      graphdb:enable-context-index "true" ;
      graphdb:enablePredicateList "true" ;
      graphdb:in-memory-literal-properties "true" ;
      graphdb:enable-literal-index "true" ;
      graphdb:check-for-inconsistencies "false"
    ]
  ].
""".strip()

    files = {"config": ("fedcat-repository.ttl", config_ttl, "text/turtle")}
    response = httpx.post(f"{GRAPHDB_BASE_URL}/rest/repositories", files=files, timeout=20)
    response.raise_for_status()
    print(f"Created GraphDB repository: {REPOSITORY_ID}")


if __name__ == "__main__":
    main()

