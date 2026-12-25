import pytest
from rick_db import Repository, RepositoryError, fieldmapper

from pokie.constants import DI_SERVICES, HTTP_OK
from pokie.rest import Auto, RestService
from pokie.test import PokieClient
from pokie_test.dto import CategoryRecord

URL = "/catalog/category"


class CategoryService(RestService):
    record_class = CategoryRecord


def _category(client, id_record):
    result = client.get("{}/{}".format(URL, id_record))
    assert result.code == HTTP_OK
    return result.data


def _body(record, description, id_record=None):
    body = {"category_name": record["name"], "description": description}
    if id_record is not None:
        body["id"] = id_record
    return body


class TestRestUpdateUrlId:
    def test_put_updates_url_row_not_body_id_row(self, pokie_app):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            one, two = _category(client, 1), _category(client, 2)
            result = client.put("{}/1".format(URL), data=_body(one, "PUT URL ROW", id_record=2))
            assert result.code == HTTP_OK
            assert _category(client, 1)["description"] == "PUT URL ROW"
            assert _category(client, 2) == two

    def test_patch_updates_url_row_not_body_id_row(self, pokie_app):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            one, two = _category(client, 1), _category(client, 2)
            result = client.patch("{}/1".format(URL), data=_body(one, "PATCH URL ROW", id_record=2))
            assert result.code == HTTP_OK
            assert _category(client, 1)["description"] == "PATCH URL ROW"
            assert _category(client, 2) == two

    def test_service_update_uses_id_record_over_record_pk(self, pokie_di):
        svc = CategoryService(pokie_di)
        two = svc.get(2).asdict()
        svc.update(1, CategoryRecord(id=2, name="svc", description="SVC URL ROW"))
        assert svc.get(1).description == "SVC URL ROW"
        assert svc.get(2).asdict() == two

    def test_guard_put_with_matching_body_id_updates_url_row(self, pokie_app):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            one = _category(client, 1)
            result = client.put("{}/1".format(URL), data=_body(one, "SAME BODY ID", id_record=1))
            assert result.code == HTTP_OK
            assert _category(client, 1)["description"] == "SAME BODY ID"
            assert _category(client, 1)["name"] == one["name"]


class AuditedCategoryRepository(Repository):
    calls = []

    def __init__(self, db):
        super().__init__(db, CategoryRecord)

    def update(self, record, pk_value=None):
        AuditedCategoryRepository.calls.append((type(record), pk_value))
        return super().update(record, pk_value)


class AuditedCategoryService(RestService):
    record_class = CategoryRecord
    repository_class = AuditedCategoryRepository


class OverriddenUpdateService(RestService):
    record_class = CategoryRecord

    def update(self, id_record, record):
        return self.repository.update(record, id_record)


@fieldmapper(tablename="categories", pk="category_id")
class CategoryNameRecord:
    id = "category_id"
    name = "category_name"


class CategoryNameService(RestService):
    record_class = CategoryNameRecord


class TestRestUpdateUrlIdExtensions:
    def test_service_update_runs_custom_repository_update(self, pokie_di):
        AuditedCategoryRepository.calls = []
        svc = AuditedCategoryService(pokie_di)
        two = svc.get(2).asdict()
        svc.update(1, CategoryRecord(id=2, name="svc", description="REPO URL ROW"))
        assert AuditedCategoryRepository.calls == [(CategoryRecord, 1)]
        assert svc.get(1).description == "REPO URL ROW"
        assert svc.get(2).asdict() == two

    def test_put_with_service_overriding_update_uses_url_row(self, pokie_app, pokie_di):
        pokie_di.get(DI_SERVICES).register("svc.test.ghsa_override_update", OverriddenUpdateService(pokie_di))
        Auto.rest(pokie_app, "ghsa_override_update", CategoryRecord, service="svc.test.ghsa_override_update", auth=False)
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            one, two = _category(client, 1), _category(client, 2)
            result = client.put("/ghsa_override_update/1", data=_body(one, "OVERRIDE URL ROW", id_record=2))
            assert result.code == HTTP_OK
            assert _category(client, 1)["description"] == "OVERRIDE URL ROW"
            assert _category(client, 2) == two

    def test_guard_service_update_without_id_record_raises(self, pokie_di):
        svc = CategoryService(pokie_di)
        one = svc.get(1).asdict()
        with pytest.raises(RepositoryError):
            svc.update(None, CategoryRecord(id=1, name="svc", description="NO URL ID"))
        assert svc.get(1).asdict() == one

    def test_guard_service_update_keeps_explicit_none_and_unset_fields(self, pokie_di):
        svc = CategoryService(pokie_di)
        one, two = svc.get(1).asdict(), svc.get(2).asdict()
        record = CategoryRecord(id=2, name=one["name"], description=None)
        svc.update(1, record)
        assert svc.get(1).asdict() == dict(one, description=None)
        assert svc.get(2).asdict() == two
        assert record.id == 2

    def test_guard_service_update_keeps_fields_added_to_record(self, pokie_di):
        svc = CategoryNameService(pokie_di)
        two = CategoryService(pokie_di).get(2).asdict()
        record = CategoryNameRecord(id=2, name="svc")
        record.add("description", "ADDED URL ROW")
        svc.update(1, record)
        assert CategoryService(pokie_di).get(1).description == "ADDED URL ROW"
        assert CategoryService(pokie_di).get(2).asdict() == two
