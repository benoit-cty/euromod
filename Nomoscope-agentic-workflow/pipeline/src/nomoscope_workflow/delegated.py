"""Following the parent-act link down: the instruments made under a retrieved provision (ADR 0007).

An Act leaves an amount «as may be prescribed» and a Minister's regulations
state it: the Social Welfare Consolidation Act 2005 s. 290 empowers the
regulations that fix PRSI rates, the Housing (Miscellaneous Provisions) Act
2014 the HAP rent limits. The S.I. says so in its enabling words («in exercise
of the powers conferred on me by sections 4 and 290 of the Social Welfare
Consolidation Act 2005 (No. 26 of 2005)»), which the ingester records as an
`implements` relation to that section (`metadata.to_unit`, its national id).

When a retrieved chunk belongs to such a section, the instruments made under
it, in force on the reference date, join the hits (`method="delegated"`):
their chunks nearest to the query, at most DELEGATED_PER_INSTRUMENT each and
DELEGATED_MAX in all. A consolidated text («… Act 2005 (Revised), s. 290»)
counts as the section it restates, through its `codifies` relation to the Act.
Country-neutral: any adapter that records `implements` with `to_unit` is
followed; France's references named in the text are `crossrefs.implementing_acts`.
"""

from __future__ import annotations

from datetime import date

import psycopg

from .corpus import _LIVE_VERSION_CTE, CHUNK_JOINS, HIT_COLUMNS, Scope, fetch_dicts, scope_codes
from .schema import RetrievalHit

#: Instruments considered, best-ranked parent provision first, before the query decides.
DELEGATED_CANDIDATES = 30
#: Chunks per instrument, and in all.
DELEGATED_PER_INSTRUMENT = 2
DELEGATED_MAX = 6

# The instruments made under the hits' provisions (or the provisions a
# consolidated hit restates), the link in effect on the reference date.
_MADE_UNDER_SQL = """
WITH hit AS (
  SELECT u.national_id AS unit_nid, i.id AS instrument_id, i.national_id AS instrument_nid, h.ord
  FROM unnest(%(ids)s::uuid[]) WITH ORDINALITY AS h(chunk_id, ord)
  JOIN chunks ch             ON ch.id = h.chunk_id
  JOIN unit_texts t          ON t.id = ch.unit_text_id
  JOIN legal_unit_versions v ON v.id = t.version_id
  JOIN legal_units u         ON u.id = v.legal_unit_id
  JOIN instruments i         ON i.id = u.instrument_id
  WHERE u.national_id IS NOT NULL
),
provision AS (
  SELECT ord, unit_nid AS target FROM hit
  UNION ALL
  SELECT h.ord, a.national_id || substr(h.unit_nid, length(h.instrument_nid) + 1)
  FROM hit h
  JOIN instrument_relations c ON c.from_instrument_id = h.instrument_id AND c.relation_type = 'codifies'
  JOIN instruments a          ON a.id = c.to_instrument_id
  WHERE starts_with(h.unit_nid, h.instrument_nid || '/')
)
SELECT r.from_instrument_id::text AS instrument_id, min(p.ord) AS rank
FROM provision p
JOIN instrument_relations r ON r.relation_type = 'implements' AND r.metadata->>'to_unit' = p.target
WHERE r.effective_date IS NULL OR r.effective_date <= %(as_of)s::date
GROUP BY r.from_instrument_id
ORDER BY rank
LIMIT %(cap)s
"""

# Their live chunks, nearest to the query; ranked inside a window function, not
# by a bare `embedding <=> q` the HNSW index would serve corpus-wide.
_NEAREST_SQL = f"""
WITH {_LIVE_VERSION_CTE},
ranked AS (
  SELECT {HIT_COLUMNS}, 0.0::float8 AS score,
         (e.embedding <=> %(qvec)s::halfvec(1024))::float8 AS d,
         row_number() OVER (PARTITION BY i.id ORDER BY (e.embedding <=> %(qvec)s::halfvec(1024)) + 0, ch.seq) AS k
  FROM chunks ch
  {CHUNK_JOINS}
  JOIN live_version lv ON lv.version_id = v.id
  JOIN embeddings e    ON e.chunk_id = ch.id AND e.model_id = %(model_id)s
  WHERE i.id = ANY(%(instruments)s::uuid[]) AND t.lang = %(lang)s
)
SELECT chunk_id, citation, context_header, content, lang, validity, version_status, source_trust_class, score
FROM ranked WHERE k <= %(per)s ORDER BY d LIMIT %(cap)s
"""

# Without a query vector (mock runs): the first chunks of the best-linked instruments.
_FIRST_SQL = f"""
WITH {_LIVE_VERSION_CTE},
ranked AS (
  SELECT {HIT_COLUMNS}, 0.0::float8 AS score,
         array_position(%(instruments)s::uuid[], i.id) AS rank,
         row_number() OVER (PARTITION BY i.id ORDER BY u.ordinal NULLS LAST, ch.seq) AS k
  FROM chunks ch
  {CHUNK_JOINS}
  JOIN live_version lv ON lv.version_id = v.id
  WHERE i.id = ANY(%(instruments)s::uuid[]) AND t.lang = %(lang)s
)
SELECT chunk_id, citation, context_header, content, lang, validity, version_status, source_trust_class, score
FROM ranked WHERE k <= %(per)s ORDER BY rank, k LIMIT %(cap)s
"""


def delegated_instruments(
    conn: psycopg.Connection,
    scope: Scope,
    lang: str,
    as_of: date,
    chunk_ids: list[str],
    query_vector: str | None = None,
    model_id: int = 1,
) -> list[RetrievalHit]:
    """The chunks of the instruments made under the retrieved provisions, not already among `chunk_ids`."""
    if not chunk_ids:
        return []
    instruments = [
        row["instrument_id"]
        for row in fetch_dicts(conn, _MADE_UNDER_SQL, {"ids": chunk_ids, "as_of": as_of, "cap": DELEGATED_CANDIDATES})
    ]
    if not instruments:
        return []
    known = set(chunk_ids)
    params = {
        "as_of": as_of,
        "jurisdictions": scope_codes(scope),
        "lang": lang,
        "instruments": instruments,
        "per": DELEGATED_PER_INSTRUMENT,
        "cap": DELEGATED_MAX + len(known),
    }
    if query_vector is not None:
        rows = fetch_dicts(conn, _NEAREST_SQL, {**params, "qvec": query_vector, "model_id": model_id})
    else:
        rows = fetch_dicts(conn, _FIRST_SQL, params)
    hits = [RetrievalHit(method="delegated", **row) for row in rows if row["chunk_id"] not in known]
    return hits[:DELEGATED_MAX]
