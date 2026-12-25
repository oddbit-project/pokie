from rick_db import Repository, fieldmapper

from pokie.codegen import RequestGenerator
from pokie.codegen.pg import PgTableSpec
from pokie.constants import HTTP_OK
from pokie.http import AutoRouter
from pokie.rest import Auto
from pokie.test import PokieClient
from pokie_test.dto import CategoryRecord, TerritoriesRecord


@fieldmapper(tablename="categories", pk="category_id")
class CategoryChoicesRecord:
    id = "category_id"
    name = "category_name"
    description = "description"
    choices = ["a", "b"]


@fieldmapper(tablename="shippers", pk="shipper_id")
class ShipperKeyRecord:
    shipper_key = "shipper_id"
    company_name = "company_name"
    phone = "phone"


def _fetch(pokie_db, record_class, pk):
    return Repository(pokie_db, record_class).fetch_pk(pk)


class TestIssue52AutoBindAttributes:
    def test_issue52_claim1_put_writes_renamed_attribute(self, pokie_app, pokie_db):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.put(
                "/catalog/category/1",
                data={"id": 1, "category_name": "Renamed52", "description": "d52"},
            )
            assert result.code == HTTP_OK
        record = _fetch(pokie_db, CategoryRecord, 1)
        assert record.name == "Renamed52"
        assert record.description == "d52"

    def test_issue52_claim2_post_writes_renamed_attribute(self, pokie_app, pokie_db):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.post(
                "/catalog/category",
                data={"id": 952, "category_name": "New52", "description": "d52"},
            )
            assert result.code == HTTP_OK
        record = _fetch(pokie_db, CategoryRecord, 952)
        assert record is not None
        assert record.name == "New52"

    def test_issue52_claim4_auto_view_camel_case_binds_fields(self, pokie_app, pokie_db):
        view = Auto.view(pokie_app, "categories", camel_case=True, auth=False)
        AutoRouter.resource(pokie_app, "issue52/category", view)
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.put(
                "/issue52/category/1",
                data={"id": 1, "categoryName": "Camel52", "description": "c52"},
            )
            assert result.code == HTTP_OK
        record = _fetch(pokie_db, CategoryRecord, 1)
        assert record.name == "Camel52"
        assert record.description == "c52"

    def test_issue52_guard_column_named_record_binds_as_before(self, pokie_app, pokie_db):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.put(
                "/region/territories/01581",
                data={"id": "01581", "territory_description": "Guard52", "region_id": 1},
            )
            assert result.code == HTTP_OK
        record = _fetch(pokie_db, TerritoriesRecord, "01581")
        assert record.territory_description == "Guard52"

    def test_issue52_guard_auto_view_snake_case_binds_as_before(self, pokie_app, pokie_db):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            current = client.get("/catalog/supplier/1")
            assert current.code == HTTP_OK
            body = dict(current.data)
            body["company_name"] = "Supplier52"
            result = client.put("/catalog/supplier/1", data=body)
            assert result.code == HTTP_OK
            assert client.get("/catalog/supplier/1").data["company_name"] == "Supplier52"

    def test_issue52_guard_record_with_non_column_attribute_builds(self, pokie_app, pokie_db):
        Auto.rest(pokie_app, "issue52/choices", CategoryChoicesRecord, auth=False)
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.put(
                "/issue52/choices/1",
                data={"id": 1, "category_name": "Choices52", "description": "x"},
            )
            assert result.code == HTTP_OK
        assert _fetch(pokie_db, CategoryRecord, 1).name == "Choices52"

    def test_issue52_claim3_primary_key_binds_to_record_attribute(self, pokie_app, pokie_db):
        spec = PgTableSpec(pokie_db).generate("shippers")
        request = RequestGenerator().generate_class(spec, record_class=ShipperKeyRecord)()
        assert request.fields["id"].bind == "shipper_key"
        assert request.fields["company_name"].bind == "company_name"
