import pytest

from pokie.constants import DI_SERVICES
from pokie.rest import RestService
from pokie.rest.auto import Auto
from pokie_test.dto import CustomerRecord


def _view(pokie_app, pokie_di, slug):
    view = Auto.rest(pokie_app, slug, CustomerRecord, auth=False)
    inst = view.__new__(view)
    inst.di = pokie_di
    return inst


def _race_on_first_contains(mgr, monkeypatch):
    """another request registers the service between this request's contains() and register()"""
    original = mgr.contains
    winner = {}

    def contains(name):
        found = original(name)
        if not found and name.startswith("svc.rest.") and not winner:
            svc = RestService(None)
            svc.set_record_class(CustomerRecord)
            mgr.register(name, svc)
            winner["svc"] = svc
        return found

    monkeypatch.setattr(mgr, "contains", contains)
    return winner


class TestIssue29SvcRegisterRace:
    def test_issue29_concurrent_registration_does_not_raise(
        self, pokie_app, pokie_di, monkeypatch
    ):
        inst = _view(pokie_app, pokie_di, "iss29-race")
        _race_on_first_contains(pokie_di.get(DI_SERVICES), monkeypatch)
        try:
            inst.svc
        except ValueError as e:
            pytest.fail("svc raised on a concurrent registration: {}".format(e))

    def test_issue29_loser_uses_the_registered_service(
        self, pokie_app, pokie_di, monkeypatch
    ):
        inst = _view(pokie_app, pokie_di, "iss29-loser")
        winner = _race_on_first_contains(pokie_di.get(DI_SERVICES), monkeypatch)
        try:
            svc = inst.svc
        except ValueError as e:
            pytest.fail("svc raised on a concurrent registration: {}".format(e))
        assert svc is winner["svc"]

    def test_issue29_uncontended_registration_unchanged(self, pokie_app, pokie_di):
        inst = _view(pokie_app, pokie_di, "iss29-plain")
        first = inst.svc
        assert isinstance(first, RestService)
        assert first._record_cls is CustomerRecord
        assert inst.svc is first
