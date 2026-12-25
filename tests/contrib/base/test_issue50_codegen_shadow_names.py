import importlib.metadata
import io
from argparse import Namespace

import pytest
from rick.resource.console import ConsoleWriter

from pokie.contrib.base.cli.tpl_codegen import AppGenCmd, ModuleGenCmd


def _run(cmd_class, pokie_di, name, path):
    stderr = io.StringIO()
    writer = ConsoleWriter(stdout=io.StringIO(), stderr=stderr)
    result = cmd_class(pokie_di, writer=writer).run(Namespace(name=name, path=str(path)))
    return result, stderr.getvalue()


class TestIssue50CodegenShadowNames:
    @pytest.mark.parametrize("name", ["flask", "rick", "pokie", "email"])
    def test_issue50_claim1_app_rejects_dependency_name(self, pokie_di, tmp_path, name):
        result, err = _run(AppGenCmd, pokie_di, name, tmp_path)
        assert result is False
        assert name in err
        assert list(tmp_path.iterdir()) == []

    def test_issue50_claim2_app_rejects_main(self, pokie_di, tmp_path):
        result, err = _run(AppGenCmd, pokie_di, "main", tmp_path)
        assert result is False
        assert "main" in err
        assert list(tmp_path.iterdir()) == []

    def test_issue50_claim3_module_rejects_dependency_name(self, pokie_di, tmp_path):
        result, err = _run(ModuleGenCmd, pokie_di, "flask", tmp_path)
        assert result is False
        assert "flask" in err
        assert list(tmp_path.iterdir()) == []

    @pytest.mark.parametrize("name", ["myapp", "test"])
    def test_issue50_guard_app_accepts_free_name(self, pokie_di, tmp_path, name):
        result, _ = _run(AppGenCmd, pokie_di, name, tmp_path)
        assert result is True
        assert (tmp_path / name / "module.py").is_file()
        assert (tmp_path / "main.py").is_file()

    def test_issue50_guard_module_accepts_free_name(self, pokie_di, tmp_path):
        result, _ = _run(ModuleGenCmd, pokie_di, "myapp", tmp_path)
        assert result is True
        assert (tmp_path / "myapp" / "module.py").is_file()

    def test_issue50_claim3_module_rejects_main(self, pokie_di, tmp_path):
        result, err = _run(ModuleGenCmd, pokie_di, "main", tmp_path)
        assert result is False
        assert "main" in err
        assert list(tmp_path.iterdir()) == []

    def test_issue50_claim1_rejects_installed_but_unloaded_module(self, pokie_di, tmp_path, monkeypatch):
        name = "zz_issue50_installed"
        monkeypatch.setattr(importlib.metadata, "packages_distributions", lambda: {name: ["zz-issue50"]})
        result, err = _run(AppGenCmd, pokie_di, name, tmp_path)
        assert result is False
        assert name in err
        assert list(tmp_path.iterdir()) == []

    @pytest.mark.parametrize("name", ["./flask", "flask/"])
    def test_issue50_claim1_rejects_path_form_name(self, pokie_di, tmp_path, name):
        result, err = _run(AppGenCmd, pokie_di, name, tmp_path)
        assert result is False
        assert list(tmp_path.iterdir()) == []
