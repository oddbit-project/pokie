import io
import json
from argparse import Namespace

from rick.resource.console import ConsoleWriter

from pokie.constants import HTTP_BADREQ, HTTP_OK, MAX_LIST_OFFSET, MAX_LIST_SIZE
from pokie.contrib.base.cli.openapi import OpenApiGenCmd
from pokie.test import PokieClient


def _list_params(pokie_di, path="/catalog/category"):
    stdout = io.StringIO()
    writer = ConsoleWriter(stdout=stdout, stderr=io.StringIO())
    OpenApiGenCmd(pokie_di, writer=writer).run(
        Namespace(file="", title="T", version="1", prefix="")
    )
    spec = json.loads(stdout.getvalue())
    return {p["name"]: p for p in spec["paths"][path]["get"]["parameters"]}


class TestIssue51OpenApiListBounds:
    def test_issue51_claim1_limit_has_no_default_of_100(self, pokie_app, pokie_di):
        schema = _list_params(pokie_di)["limit"]["schema"]
        assert "default" not in schema

    def test_issue51_claim2_limit_declares_bounds(self, pokie_app, pokie_di):
        schema = _list_params(pokie_di)["limit"]["schema"]
        assert schema.get("minimum") == 1
        assert schema.get("maximum") == MAX_LIST_SIZE

    def test_issue51_claim3_offset_declares_minimum(self, pokie_app, pokie_di):
        schema = _list_params(pokie_di)["offset"]["schema"]
        assert schema.get("minimum") == 0
        assert schema.get("maximum") == MAX_LIST_OFFSET

    def test_issue51_guard_list_params_otherwise_unchanged(self, pokie_app, pokie_di):
        params = _list_params(pokie_di)
        assert set(params) == {"offset", "limit", "sort", "match", "search"}
        assert params["limit"]["schema"]["type"] == "integer"
        assert params["offset"]["schema"]["type"] == "integer"
        assert params["offset"]["schema"]["default"] == 0
        assert all(p["in"] == "query" and p["required"] is False for p in params.values())

    def test_issue51_guard_declared_bounds_match_server(self, pokie_app, pokie_di):
        params = _list_params(pokie_di)
        limit, offset = params["limit"]["schema"], params["offset"]["schema"]
        cases = [
            ("limit", limit["maximum"], HTTP_OK),
            ("limit", limit["maximum"] + 1, HTTP_BADREQ),
            ("limit", limit["minimum"], HTTP_OK),
            ("limit", limit["minimum"] - 1, HTTP_BADREQ),
            ("offset", offset["minimum"], HTTP_OK),
            ("offset", offset["minimum"] - 1, HTTP_BADREQ),
            ("offset", offset["maximum"], HTTP_OK),
            ("offset", offset["maximum"] + 1, HTTP_BADREQ),
        ]
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            for name, value, expected in cases:
                result = client.get("/catalog/category?{}={}".format(name, value))
                assert (name, value, result.code) == (name, value, expected)
