from pokie.constants import HTTP_OK, HTTP_BADREQ
from pokie.test import PokieClient

URL = "/catalog/category"


def _list(client, query):
    result = client.get("{}?{}".format(URL, query))
    assert result.code == HTTP_OK, result.data
    return result.data


class TestIssue34OffsetWithoutLimit:
    def test_issue34_claim1_offset_without_limit_skips_rows(self, pokie_app):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            everything = _list(client, "sort=id:asc")
            paged = _list(client, "sort=id:asc&offset=3")
            assert paged["total"] == everything["total"] == 8
            assert [r["id"] for r in paged["items"]] == [r["id"] for r in everything["items"]][3:]

    def test_issue34_guard_no_offset_returns_every_row(self, pokie_app):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            data = _list(client, "sort=id:asc")
            assert data["total"] == 8
            assert len(data["items"]) == 8

    def test_issue34_guard_offset_with_limit_unchanged(self, pokie_app):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            everything = _list(client, "sort=id:asc")
            paged = _list(client, "sort=id:asc&offset=3&limit=2")
            assert [r["id"] for r in paged["items"]] == [r["id"] for r in everything["items"]][3:5]

    def test_issue34_guard_negative_offset_rejected(self, pokie_app):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.get("{}?offset=-1".format(URL))
            assert result.code == HTTP_BADREQ

    def test_issue34_claim2_offset_beyond_bigint_rejected(self, pokie_app):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.get("{}?offset={}".format(URL, 2**63))
            assert result.code == HTTP_BADREQ

    def test_issue34_guard_largest_bigint_offset_accepted(self, pokie_app):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            data = _list(client, "offset={}".format(2**63 - 1))
            assert data["total"] == 8
            assert data["items"] == []
