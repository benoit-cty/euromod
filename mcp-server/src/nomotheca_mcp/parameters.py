"""Read side of the parameter store and the review queue, for the MCP tools.

`list_parameters` is the Parameters tab's list, narrowed to what an assistant
needs to pick a parameter; `parameter_context` is the review UI's query of the
same name (`ui/src-tauri/src/db/params.rs`), which the hand-off prompt reads.
Nothing here writes.
"""

from __future__ import annotations

from typing import Any

from psycopg import Connection
from psycopg.rows import dict_row

MAX_LIMIT = 200

_LIST_SQL = """
SELECT p.model_target, p.name, p.policy, p.unit, p.value_type, p.temporal_basis,
       coalesce(p.short_label->>'en', p.label->>'en') AS label,
       left(p.description->>'en', 240)                 AS description,
       (SELECT coalesce(jsonb_agg('group:' || (g->>'id')), '[]'::jsonb)
          FROM jsonb_array_elements(coalesce(p.parameter_group, '[]'::jsonb)) g) AS schedules,
       mv.raw_euromod_value AS held_raw, mv.value_raw AS held_value,
       mv.system_year AS held_system_year, mv.source_type AS held_source_type,
       q.item_id, q.routing, q.status,
       coalesce(q.item -> 'external_finding', 'null'::jsonb) <> 'null'::jsonb AS external_finding,
       count(*) OVER () AS total
FROM params.parameters p
LEFT JOIN LATERAL (
    SELECT * FROM params.model_values v
    WHERE v.parameter_id = p.id AND v.valid_from <= make_date(%(year)s, 7, 1)
    ORDER BY (v.system_year = %(year)s) DESC NULLS LAST, v.valid_from DESC LIMIT 1
) mv ON true
LEFT JOIN params.review_queue q ON q.model_target = p.model_target AND q.system_year = %(year)s
WHERE p.country = %(country)s
  AND (%(policy)s::text IS NULL OR p.policy = %(policy)s)
  AND (%(query)s::text IS NULL
       OR p.name ILIKE %(pattern)s OR p.model_target ILIKE %(pattern)s OR p.policy ILIKE %(pattern)s
       OR p.label::text ILIKE %(pattern)s OR p.short_label::text ILIKE %(pattern)s
       OR p.description::text ILIKE %(pattern)s)
  AND (%(review)s::text IS NULL
       OR (%(review)s = 'never_run' AND q.item_id IS NULL)
       OR (%(review)s = 'to_review' AND q.status = 'pending')
       OR (%(review)s = 'reviewed' AND q.status <> 'pending')
       OR q.routing = %(review)s)
ORDER BY p.policy, p.name
LIMIT %(limit)s OFFSET %(offset)s
"""

REVIEW_FILTERS = (
    "never_run",
    "to_review",
    "reviewed",
    "not_found",
    "provisional",
    "changed",
    "unchanged",
    "new",
    "derived",
    "national_team_source",
)


def system_years(conn: Connection, country: str) -> list[int]:
    """The EUROMOD system years a country defines, oldest first."""
    rows = conn.execute(
        """
        SELECT DISTINCT v.system_year FROM params.model_values v
        JOIN params.parameters p ON p.id = v.parameter_id
        WHERE p.country = %s AND v.system_year IS NOT NULL ORDER BY 1
        """,
        (country,),
    ).fetchall()
    return [row[0] for row in rows]


def list_parameters(
    conn: Connection,
    *,
    country: str,
    year: int | None = None,
    query: str | None = None,
    policy: str | None = None,
    review: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    """Parameters of a country with the value held and the review state for one system year."""
    country = country.strip().upper()
    if review is not None and review not in REVIEW_FILTERS:
        raise ValueError(f"review must be one of {', '.join(REVIEW_FILTERS)}")
    if not 1 <= limit <= MAX_LIMIT:
        raise ValueError(f"limit must be between 1 and {MAX_LIMIT}")
    if offset < 0:
        raise ValueError("offset must not be negative")
    years = system_years(conn, country)
    if not years:
        raise ValueError(f"no parameters for country {country!r} in the parameter store")
    year = year if year is not None else years[-1]
    query = query.strip() if query and query.strip() else None
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            _LIST_SQL,
            {
                "country": country,
                "year": year,
                "policy": policy.strip() if policy and policy.strip() else None,
                "query": query,
                "pattern": f"%{query}%" if query else None,
                "review": review,
                "limit": limit,
                "offset": offset,
            },
        )
        rows = cur.fetchall()
    total = rows[0]["total"] if rows else 0
    parameters = []
    for row in rows:
        held = row["held_raw"] if row["held_raw"] not in (None, "") else row["held_value"]
        entry = {
            "model_target": row["model_target"],
            "name": row["name"],
            "policy": row["policy"],
            "label": row["label"],
            "description": row["description"],
            "unit": row["unit"],
            "temporal_basis": row["temporal_basis"],
            "held": held,
            "held_system_year": row["held_system_year"],
            "review": (
                {
                    "routing": row["routing"],
                    "status": row["status"],
                    "external_finding": row["external_finding"],
                }
                if row["item_id"]
                else None
            ),
        }
        if row["held_source_type"] == "national_team":
            entry["national_team_source"] = True
        if row["schedules"]:
            # the constant is one band of a schedule, researched as a whole under this target
            entry["schedules"] = row["schedules"]
        parameters.append(entry)
    return {
        "country": country,
        "system_year": year,
        "system_years": years,
        "total": total,
        "offset": offset,
        "returned": len(parameters),
        "parameters": parameters,
    }


_CONTEXT_SQL = """
SELECT p.country, p.model_target, p.policy, p.function, p.name, p.unit, p.value_type,
       p.temporal_basis::text AS temporal_basis,
       jsonb_build_object('label', p.label, 'short_label', p.short_label,
                          'description', p.description,
                          'explanation', p.explanation) AS texts,
       coalesce((SELECT jsonb_agg(jsonb_build_object(
                     'lang', t.lang, 'field', t.field,
                     'origin', t.origin, 'content', t.content)
                   ORDER BY t.lang, t.field, t.origin)
                 FROM params.parameter_texts t
                 WHERE t.parameter_id = p.id), '[]'::jsonb) AS law_texts,
       coalesce((SELECT jsonb_agg(jsonb_build_object(
                     'system_year', v.system_year,
                     'valid_from', v.valid_from::text,
                     'valid_to', v.valid_to::text,
                     'value', v.value_raw,
                     'raw', v.raw_euromod_value)
                   ORDER BY v.valid_from)
                 FROM params.model_values v
                 WHERE v.parameter_id = p.id), '[]'::jsonb) AS history,
       (SELECT g->>'role' || ' ' || (g->>'index')
          FROM jsonb_array_elements(coalesce(p.parameter_group, '[]'::jsonb)) g
         WHERE g->>'id' = %(group)s LIMIT 1) AS group_role
FROM params.parameters p
WHERE (%(group)s::text IS NULL AND p.model_target = %(target)s)
   OR (%(group)s::text IS NOT NULL
       AND p.parameter_group @> jsonb_build_array(jsonb_build_object('id', %(group)s::text)))
ORDER BY group_role NULLS FIRST, p.name
"""


def parameter_context(conn: Connection, target: str) -> dict[str, Any]:
    """A parameter's EUROMOD texts, law-language texts and value history.

    A `group:<id>` target returns every member of that bracket schedule.
    """
    group = target.removeprefix("group:") if target.startswith("group:") else None
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(_CONTEXT_SQL, {"target": target, "group": group})
        return {"parameters": cur.fetchall()}


def queue_item(conn: Connection, target: str, year: int) -> dict[str, Any] | None:
    """The review-queue item of a target and system year, with its status, or None.

    A schedule's item is filed under an id derived from the group, so it is
    found by the target the run was asked for (`parameter_ref`).
    """
    row = conn.execute(
        """
        SELECT item, status FROM params.review_queue
        WHERE system_year = %s AND (model_target = %s OR item->>'parameter_ref' = %s)
        ORDER BY (model_target = %s) DESC, updated_at DESC LIMIT 1
        """,
        (year, target, target, target),
    ).fetchone()
    if row is None:
        return None
    item, status = row
    return {**item, "status": status}
