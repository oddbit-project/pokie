from rick_db import Repository, fieldmapper

from pokie.constants import HTTP_OK
from pokie.test import PokieClient
from pokie_test.dto import TerritoriesRecord

URL = "/tablespec"


@fieldmapper(tablename="tablespec_serial", pk="id_tablespec")
class TablespecRecord:
    id = "id_tablespec"
    field_text = "field_text"


def _post(client, body):
    result = client.post(URL, data=body)
    assert result.code == HTTP_OK
    return result


def _ids(pokie_db):
    return sorted(r.id for r in Repository(pokie_db, TablespecRecord).fetch_all())


def _next_sequence_value(pokie_db):
    with pokie_db.cursor() as c:
        row = c.fetchone(
            "SELECT CASE WHEN is_called THEN last_value + 1 ELSE last_value END AS next_id "
            "FROM tablespec_serial_id_tablespec_seq"
        )
    return row["next_id"]


class TestRestPostAutoPk:
    def test_post_ignores_client_id_for_serial_key(self, pokie_app, pokie_db):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            _post(client, {"id": 5000, "field_text": "client id"})
        assert 5000 not in _ids(pokie_db)
        assert [r.field_text for r in Repository(pokie_db, TablespecRecord).fetch_all()].count("client id") == 1

    def test_post_after_client_id_does_not_collide(self, pokie_app, pokie_db):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            before = _ids(pokie_db)
            next_id = _next_sequence_value(pokie_db)
            _post(client, {"id": next_id, "field_text": "squat"})
            _post(client, {"field_text": "after"})
        assert len(_ids(pokie_db)) == len(before) + 2

    def test_guard_post_without_id_for_serial_key(self, pokie_app, pokie_db):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            before = _ids(pokie_db)
            _post(client, {"field_text": "no id"})
        assert len(_ids(pokie_db)) == len(before) + 1

    def test_guard_post_keeps_client_id_for_non_serial_key(self, pokie_app, pokie_db):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.post(
                "/region/territories",
                data={"id": "99953", "territory_description": "client id", "region_id": 1},
            )
            assert result.code == HTTP_OK
        assert Repository(pokie_db, TerritoriesRecord).fetch_pk("99953") is not None
