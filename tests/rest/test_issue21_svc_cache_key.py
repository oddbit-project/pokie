from rick_db import fieldmapper

from pokie.constants import HTTP_OK
from pokie.rest.auto import Auto
from pokie.test import PokieClient

SCHEMAS = {"iss21_a": "row-a", "iss21_b": "row-b"}


def _exec(db, sql, params=None):
    with db.cursor() as c:
        c.exec(sql, params)


def _create_tables(db):
    for schema, name in SCHEMAS.items():
        _exec(db, "DROP SCHEMA IF EXISTS {} CASCADE".format(schema))
        _exec(db, "CREATE SCHEMA {}".format(schema))
        _exec(
            db,
            "CREATE TABLE {}.item (id serial PRIMARY KEY, name text NOT NULL)".format(
                schema
            ),
        )
        _exec(db, "INSERT INTO {}.item (name) VALUES (%s)".format(schema), (name,))


def _drop_tables(db):
    for schema in SCHEMAS:
        _exec(db, "DROP SCHEMA IF EXISTS {} CASCADE".format(schema))


def _dto(schema):
    @fieldmapper(tablename="item", pk="id", schema=schema)
    class ItemRecord:
        id = "id"
        name = "name"

    return ItemRecord


class TestIssue21SvcCacheKey:
    def test_issue21_auto_view_same_table_name_different_schema(
        self, pokie_app, pokie_db
    ):
        _create_tables(pokie_db)
        try:
            for schema in SCHEMAS:
                Auto.view(
                    pokie_app, "item", schema=schema, slug=schema, id_type="int",
                    auth=False,
                )
            with pokie_app.test_client() as client:
                client = PokieClient(client)
                for schema, name in SCHEMAS.items():
                    result = client.get("/{}/1".format(schema))
                    assert result.code == HTTP_OK
                    assert result.data["name"] == name
        finally:
            _drop_tables(pokie_db)

    def test_issue21_auto_rest_same_named_dto_different_table(
        self, pokie_app, pokie_db
    ):
        _create_tables(pokie_db)
        try:
            for schema in SCHEMAS:
                Auto.rest(pokie_app, schema, _dto(schema), id_type="int", auth=False)
            with pokie_app.test_client() as client:
                client = PokieClient(client)
                for schema, name in reversed(list(SCHEMAS.items())):
                    result = client.get("/{}/1".format(schema))
                    assert result.code == HTTP_OK
                    assert result.data["name"] == name
        finally:
            _drop_tables(pokie_db)

    def test_issue21_views_sharing_record_class_share_service(
        self, pokie_app, pokie_di
    ):
        dto = _dto("iss21_a")
        views = [
            Auto.rest(pokie_app, slug, dto, auth=False)
            for slug in ("iss21-shared-1", "iss21-shared-2")
        ]
        svcs = []
        for view in views:
            inst = view.__new__(view)
            inst.di = pokie_di
            svcs.append(inst.svc)
        assert svcs[0] is svcs[1]
        assert svcs[0]._record_cls is dto
