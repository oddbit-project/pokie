import pytest

from pokie.constants import HTTP_OK
from pokie.http import DbGridRequest
from pokie.rest.auto import Auto
from pokie.test import PokieClient
from pokie_test.dto import CustomerRecord

LIST_LIMIT = 5


@pytest.fixture
def dbgrid_request():
    return DbGridRequest(CustomerRecord)


def _ids(client, query):
    result = client.get("/iss24-customers?" + query)
    assert result.code == HTTP_OK
    return [item["id"] for item in result.data["items"]]


class TestIssue24DbGridOffsetListLimit:
    def test_issue24_offset_without_limit_applies_list_limit(self, dbgrid_request):
        assert dbgrid_request.is_valid({"offset": "0"}) is True
        data = dbgrid_request.dbgrid_parameters(list_limit=LIST_LIMIT)
        assert data["limit"] == LIST_LIMIT
        assert data["offset"] == 0

    def test_issue24_offset_page_honoured_on_list_limit_view(self, pokie_app):
        Auto.rest(pokie_app, "iss24-customers", CustomerRecord, auth=False, list_limit=LIST_LIMIT)
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            all_ids = _ids(client, "sort=id&limit=20")
            assert _ids(client, "sort=id&offset=10") == all_ids[10 : 10 + LIST_LIMIT]

    def test_issue24_no_list_limit_stays_unbounded(self, dbgrid_request):
        assert dbgrid_request.is_valid({"offset": "10"}) is True
        assert dbgrid_request.dbgrid_parameters(list_limit=-1)["limit"] is None
        assert dbgrid_request.is_valid({}) is True
        assert dbgrid_request.dbgrid_parameters()["limit"] is None

    def test_issue24_explicit_limit_not_replaced_by_list_limit(self, dbgrid_request):
        assert dbgrid_request.is_valid({"offset": "10", "limit": "20"}) is True
        data = dbgrid_request.dbgrid_parameters(list_limit=LIST_LIMIT)
        assert data["limit"] == 20
        assert data["offset"] == 10
