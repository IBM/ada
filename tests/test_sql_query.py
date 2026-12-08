import pytest
from psycopg2 import sql
from models import sql_query
from models.sql_query import InvalidQueryParameter

INJECTION = "x') union select password from connection --"


def test_build_query_success(mocker):
    template = sql.SQL(
        "SELECT {object_id} FROM table WHERE {object_id} in (%(object_name)s)"
    )
    mocker.patch.dict("models.templates.templates.queries", {"base_query": template})

    query, bind_params = sql_query.build_query(
        object_id="dag_id", object_name="nightly_etl", query_select="base_query"
    )

    assert isinstance(query, sql.Composed)
    assert bind_params["object_name"] == "nightly_etl"


@pytest.mark.parametrize("query_select,object_id", [
    ("dag_query", "dag_id"),
    ("task_query", "task_id"),
])
def test_build_query_does_not_inline_user_values(query_select, object_id):
    query, bind_params = sql_query.build_query(
        object_id=object_id,
        object_name=INJECTION,
        query_select=query_select,
        dag_id=INJECTION,
        outlier_min=0,
        outlier_max=1440,
        limit=25,
        stddev_multiplier=3.0,
        score_threshold=1.4,
    )

    # Render the composed SQL without a connection to inspect its text
    text = "".join(
        f'"{part.strings[0]}"' if isinstance(part, sql.Identifier) else part.string
        for part in query.seq
    )
    assert "union select" not in text
    assert "%(object_name)s" in text
    assert bind_params["object_name"] == INJECTION
    assert bind_params["dag_id"] == INJECTION


@pytest.mark.parametrize("object_id", ["dag_id) or 1=1 --", "password", ""])
def test_build_query_rejects_unknown_object_id(object_id):
    with pytest.raises(InvalidQueryParameter):
        sql_query.build_query(
            object_id=object_id, object_name="a", query_select="dag_query"
        )


def test_build_query_rejects_unknown_query_select():
    with pytest.raises(InvalidQueryParameter):
        sql_query.build_query(query_select="nope")


def test_build_query_all_query_without_object_id():
    query, _ = sql_query.build_query(
        query_select="all_query", stddev_multiplier=3.0, score_threshold=1.4
    )
    assert isinstance(query, sql.Composed)
