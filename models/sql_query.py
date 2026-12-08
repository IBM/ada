from psycopg2 import sql
from models.templates.templates import queries

# Column identifiers can't be bind parameters, so they come only from this
# server-side allow-list and are quoted with sql.Identifier.
ALLOWED_OBJECT_IDS = {"dag_id", "task_id"}


class InvalidQueryParameter(ValueError):
    pass


def build_query(**params):
    """Build a query and its bind parameters.

    Returns a (psycopg2.sql.Composed, dict) tuple to be passed to
    cursor.execute(query, bind_params). User-supplied values are never
    formatted into the SQL text; psycopg2 binds them at execution time.
    """
    query_select = params.get("query_select")
    query_template = queries.get(query_select)
    if query_template is None:
        raise InvalidQueryParameter(f"Unknown query: {query_select!r}")

    object_id = params.get("object_id")
    identifiers = {}
    if object_id is not None:
        if object_id not in ALLOWED_OBJECT_IDS:
            raise InvalidQueryParameter(f"Invalid object_id: {object_id!r}")
        identifiers["object_id"] = sql.Identifier(object_id)

    bind_params = {
        "object_name": params.get("object_name"),
        "outlier_min": params.get("outlier_min"),
        "outlier_max": params.get("outlier_max"),
        "limit": params.get("limit"),
        "stddev_multiplier": params.get("stddev_multiplier"),
        "score_threshold": params.get("score_threshold"),
        "dag_id": params.get("dag_id"),
    }

    return query_template.format(**identifiers), bind_params
