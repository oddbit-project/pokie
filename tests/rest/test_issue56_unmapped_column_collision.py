from rick_db import Repository, fieldmapper

from pokie.codegen import RequestGenerator
from pokie.codegen.pg import PgTableSpec
from pokie.constants import HTTP_OK
from pokie.rest import Auto
from pokie.test import PokieClient
from pokie_test.dto import CategoryRecord


@fieldmapper(tablename="categories", pk="category_id")
class CrossRecord:
    id = "category_id"
    category_name = "description"


@fieldmapper(tablename="categories", pk="category_id")
class SwappedRecord:
    id = "category_id"
    description = "category_name"


def _category(pokie_db, pk):
    return Repository(pokie_db, CategoryRecord).fetch_pk(pk)


class TestIssue56UnmappedColumnCollision:
    def test_issue56_claim1_unmapped_field_not_written_into_other_column(self, pokie_app, pokie_db):
        Auto.rest(pokie_app, "collision/category", CrossRecord, auth=False)
        before = _category(pokie_db, 1)
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            # nothing writable is left, so the update itself is refused; the point is no column is overwritten
            client.put("/collision/category/1", data={"id": 1, "category_name": "NAME-VALUE"})
        after = _category(pokie_db, 1)
        assert after.description == before.description
        assert after.name == before.name

    def test_issue56_guard_both_fields_colliding_field_first(self, pokie_app, pokie_db):
        Auto.rest(pokie_app, "collision/category", CrossRecord, auth=False)
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.put(
                "/collision/category/2",
                data={"id": 2, "description": "DESC-VALUE", "category_name": "NAME-VALUE"},
            )
            assert result.code == HTTP_OK
        assert _category(pokie_db, 2).description == "DESC-VALUE"

    def test_issue56_claim1_unmapped_field_not_written_camel_case(self, pokie_app, pokie_db):
        Auto.rest(pokie_app, "collision/camel", CrossRecord, camel_case=True, auth=False)
        before = _category(pokie_db, 3)
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            client.put("/collision/camel/3", data={"id": 3, "categoryName": "NAME-VALUE"})
        assert _category(pokie_db, 3).description == before.description

    def test_issue56_claim3_records_without_collision_bind_as_before(self, pokie_app, pokie_db):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.put(
                "/catalog/category/1",
                data={"id": 1, "category_name": "Renamed", "description": "d"},
            )
            assert result.code == HTTP_OK
        after = _category(pokie_db, 1)
        assert (after.name, after.description) == ("Renamed", "d")

    def test_issue56_guard_unmapped_column_without_collision_keeps_field(self, pokie_app, pokie_db):
        spec = PgTableSpec(pokie_db).generate("categories")
        fields = RequestGenerator().generate_class(spec, record_class=CrossRecord)().fields
        assert "category_name" not in fields
        assert {"id", "description", "picture"} <= set(fields)
        assert fields["picture"].bind == "picture"

    def test_issue56_claim2_mapped_column_gets_its_own_value(self, pokie_app, pokie_db):
        Auto.rest(pokie_app, "collision/swapped", SwappedRecord, auth=False)
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.put(
                "/collision/swapped/2",
                data={"id": 2, "category_name": "N", "description": "D"},
            )
            assert result.code == HTTP_OK
        assert _category(pokie_db, 2).name == "N"

    def test_issue56_claim2_post_mapped_column_gets_its_own_value(self, pokie_app, pokie_db):
        Auto.rest(pokie_app, "collision/swapped", SwappedRecord, auth=False)
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.post(
                "/collision/swapped",
                data={"id": 956, "category_name": "N", "description": "D"},
            )
            assert result.code == HTTP_OK
        assert _category(pokie_db, 956).name == "N"
