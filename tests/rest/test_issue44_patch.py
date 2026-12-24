import asyncio

from pokie.constants import (
    HTTP_OK,
    HTTP_BADREQ,
    HTTP_NOT_FOUND,
    HTTP_NOAUTH,
    HTTP_INTERNAL_ERROR,
)
from pokie.http import AutoRouter, PokieView
from pokie.test import PokieClient
from pokie_test.dto import CategoryRecord
from pokie.rest import RestView, Auto


class PutOnlyView(PokieView):
    # a resource view with put() but no patch(); AutoRouter.resource() still routes PATCH to it
    handled = []

    def get(self, id_record=None):
        return self.success({"verb": "get"})

    def put(self, id_record):
        return self.success({"verb": "put"})

    def exception_handler(self, e):
        PutOnlyView.handled.append(str(e))
        return self.error("handled by exception_handler", code=HTTP_INTERNAL_ERROR)


class OverriddenPutView(RestView):
    record_class = CategoryRecord

    def put(self, id_record):
        return self.success({"verb": "overridden put", "id": id_record})


class PatchMixin:
    def patch(self, id_record):
        return self.success({"verb": "mixin patch", "id": id_record})


class AsyncPutView(RestView):
    record_class = CategoryRecord

    async def put(self, id_record):
        return self.success({"verb": "async put", "id": id_record})


class OwnPatchView(RestView):
    record_class = CategoryRecord

    def patch(self, id_record):
        return self.success({"verb": "own patch", "id": id_record})


class TestIssue44Patch:
    url = "/catalog/category"

    def _category(self, client, id_record):
        result = client.get("{}/{}".format(self.url, id_record))
        assert result.code == HTTP_OK
        return result.data

    def test_issue44_claim1_patch_updates_record(self, pokie_app):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            record = self._category(client, 1)
            result = client.patch(
                "{}/1".format(self.url),
                data={"id": 1, "category_name": record["name"], "description": "PATCHED"},
            )
            assert result.code == HTTP_OK
            assert result.success is True
            assert self._category(client, 1)["description"] == "PATCHED"

    def test_issue44_claim2_unresolved_handler_uses_exception_handler(self, pokie_app):
        PutOnlyView.handled = []
        AutoRouter.resource(pokie_app, "issue44_put_only", PutOnlyView)
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.patch("/issue44_put_only/1", data={})
            assert result.code == HTTP_INTERNAL_ERROR
            assert result.error["message"] == "handled by exception_handler"
            assert PutOnlyView.handled == ["Cannot resolve handler method for dispatch"]

    def test_issue44_claim3_unauthenticated_patch_is_401(self, pokie_app):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.patch(
                "/secure/category/1",
                data={"id": 1, "category_name": "x", "description": "x"},
            )
            assert result.code == HTTP_NOAUTH
            assert result.success is False

    def test_issue44_claim4_patch_invalid_body_is_400(self, pokie_app):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            before = self._category(client, 1)
            # category_name is NOT NULL without a default, so the generated request class requires it
            result = client.patch("{}/1".format(self.url), data={"id": 1, "description": "NOPE"})
            assert result.code == HTTP_BADREQ
            assert "category_name" in result.error["formError"]
            assert self._category(client, 1)["description"] == before["description"]

    def test_issue44_claim5_patch_missing_record_is_404(self, pokie_app):
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.patch(
                "{}/99999".format(self.url),
                data={"id": 99999, "category_name": "x", "description": "x"},
            )
            assert result.code == HTTP_NOT_FOUND

    def test_issue44_claim6_patch_runs_overridden_put(self, pokie_app):
        AutoRouter.resource(pokie_app, "issue44_overridden_put", OverriddenPutView)
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.patch("/issue44_overridden_put/7", data={})
            assert result.code == HTTP_OK
            assert result.data == {"verb": "overridden put", "id": 7}

    def test_issue44_guard_resolved_handler_skips_exception_handler(self, pokie_app):
        PutOnlyView.handled = []
        AutoRouter.resource(pokie_app, "issue44_put_only", PutOnlyView)
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.put("/issue44_put_only/1", data={})
            assert result.code == HTTP_OK
            assert result.data == {"verb": "put"}
            assert PutOnlyView.handled == []

    def test_issue44_guard_head_falls_back_to_get(self, pokie_app):
        PutOnlyView.handled = []
        AutoRouter.resource(pokie_app, "issue44_put_only", PutOnlyView)
        with pokie_app.test_client() as client:
            result = client.head("/issue44_put_only/1")
            assert result.status_code == HTTP_OK
            assert PutOnlyView.handled == []

    def test_issue44_claim7_patch_runs_mixin_patch(self, pokie_app):
        Auto.rest(pokie_app, "issue44_mixin_patch", CategoryRecord, mixins=(PatchMixin,), auth=False)
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            before = self._category(client, 1)
            result = client.patch(
                "/issue44_mixin_patch/1",
                data={"id": 1, "category_name": before["name"], "description": "MIXIN"},
            )
            assert result.code == HTTP_OK
            assert result.data == {"verb": "mixin patch", "id": 1}
            assert self._category(client, 1)["description"] == before["description"]

    def test_issue44_claim8_patch_runs_async_put(self, pokie_app, monkeypatch):
        # asgiref (flask[async]) is not installed; stand in for Flask's bridge so ensure_sync() still decides
        monkeypatch.setattr(
            pokie_app, "async_to_sync", lambda f: (lambda *a, **k: asyncio.run(f(*a, **k)))
        )
        AutoRouter.resource(pokie_app, "issue44_async_put", AsyncPutView)
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.patch("/issue44_async_put/3", data={})
            assert result.code == HTTP_OK
            assert result.data == {"verb": "async put", "id": 3}

    def test_issue44_claim9_own_patch_handles_patch(self, pokie_app):
        AutoRouter.resource(pokie_app, "issue44_own_patch", OwnPatchView)
        with pokie_app.test_client() as client:
            client = PokieClient(client)
            result = client.patch("/issue44_own_patch/5", data={})
            assert result.code == HTTP_OK
            assert result.data == {"verb": "own patch", "id": 5}
