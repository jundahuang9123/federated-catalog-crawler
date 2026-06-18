PREFIXES = """
PREFIX dcat: <http://www.w3.org/ns/dcat#>
PREFIX dct: <http://purl.org/dc/terms/>
PREFIX odrl: <http://www.w3.org/ns/odrl/2/>
PREFIX cx: <https://w3id.org/cx#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
""".strip()


LIST_ALL_DATASETS = (
    PREFIXES
    + """

SELECT DISTINCT ?dataset ?identifier ?title ?declaredType ?graph ?policy
WHERE {
  GRAPH ?graph {
    ?dataset a ?declaredType .
    VALUES ?declaredType { dcat:Dataset cx:AASDataset cx:BIMDataset }
    OPTIONAL { ?dataset dct:identifier ?identifier . }
    OPTIONAL { ?dataset dct:title ?title . }
    OPTIONAL { ?dataset odrl:hasPolicy ?policy . ?policy a odrl:Offer . }
  }
}
ORDER BY ?identifier ?dataset
"""
)


DISCOVER_BY_TYPE = (
    PREFIXES
    + """

SELECT DISTINCT ?dataset ?identifier ?title ?declaredType ?graph ?policy
WHERE {
  GRAPH ?graph {
    ?dataset a ?declaredType .
    ?declaredType rdfs:subClassOf* ?targetType .
    OPTIONAL { ?dataset dct:identifier ?identifier . }
    OPTIONAL { ?dataset dct:title ?title . }
    OPTIONAL { ?dataset odrl:hasPolicy ?policy . ?policy a odrl:Offer . }
  }
}
ORDER BY ?identifier ?dataset
"""
)


RESOLVE_PROVIDER = (
    PREFIXES
    + """

SELECT DISTINCT ?dataset ?identifier ?title ?declaredType ?graph ?policy
WHERE {
  GRAPH ?graph {
    ?dataset a ?declaredType .
    VALUES ?declaredType { dcat:Dataset cx:AASDataset cx:BIMDataset }
    OPTIONAL { ?dataset dct:identifier ?identifier . }
    OPTIONAL { ?dataset dct:title ?title . }
    OPTIONAL { ?dataset odrl:hasPolicy ?policy . ?policy a odrl:Offer . }
    FILTER(?dataset = ?targetDataset || ?identifier = ?targetIdentifier)
  }
}
LIMIT 20
"""
)


DATASETS_WITH_POLICY = (
    PREFIXES
    + """

SELECT DISTINCT ?dataset ?identifier ?title ?declaredType ?graph ?policy
WHERE {
  GRAPH ?graph {
    ?dataset a ?declaredType .
    VALUES ?declaredType { dcat:Dataset cx:AASDataset cx:BIMDataset }
    ?dataset odrl:hasPolicy ?policy .
    ?policy a odrl:Offer .
    OPTIONAL { ?dataset dct:identifier ?identifier . }
    OPTIONAL { ?dataset dct:title ?title . }
  }
}
ORDER BY ?identifier ?dataset
"""
)
