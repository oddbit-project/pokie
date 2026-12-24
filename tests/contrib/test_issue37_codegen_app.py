import importlib
import io
import os
import re
import subprocess
import sys
from argparse import Namespace
from pathlib import Path

from rick.resource.console import ConsoleWriter

from pokie.contrib.base.cli.tpl_codegen import AppGenCmd

REPO_ROOT = Path(__file__).resolve().parents[2]


def generate_app(pokie_di, tmp_path, name="myapp"):
    writer = ConsoleWriter(stdout=io.StringIO(), stderr=io.StringIO())
    assert AppGenCmd(pokie_di, writer=writer).run(Namespace(name=name, path=str(tmp_path))) is True
    return tmp_path / "main.py"


def run_in_app(tmp_path, code):
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(p for p in [str(REPO_ROOT), env.get("PYTHONPATH")] if p)
    return subprocess.run(
        [sys.executable, "-c", code], cwd=tmp_path, env=env, capture_output=True, text=True, timeout=120
    )


class TestIssue37CodegenApp:
    def test_issue37_claim1_generated_app_imports_and_builds(self, pokie_di, tmp_path):
        main_py = generate_app(pokie_di, tmp_path)
        result = run_in_app(
            tmp_path, "import main; print(main.__file__, type(main.main).__name__, type(main.app).__name__)"
        )
        assert result.returncode == 0, result.stderr[-2000:]
        assert result.stdout.split() == [str(main_py), "FlaskApplication", "Flask"]

    def test_issue37_claim2_pytest_doc_names_a_real_config_class(self):
        doc = (REPO_ROOT / "docs" / "test" / "pytest.md").read_text()
        match = re.search(r"exposed via \*\*([\w.]+)\*\*", doc)
        assert match is not None
        module_name, _, class_name = match.group(1).rpartition(".")
        module = importlib.import_module(module_name)
        cls = getattr(module, class_name, None)
        assert cls is not None, match.group(1)
        params = re.findall(r"^\| (TEST_[A-Z0-9_]+)\s*\|", doc, re.MULTILINE)
        assert params
        assert [p for p in params if not hasattr(cls, p)] == []

    def test_issue37_guard_generated_config_keeps_test_overrides(self, pokie_di, tmp_path):
        main_py = generate_app(pokie_di, tmp_path)
        result = run_in_app(
            tmp_path,
            "import main; c = main.Config(); print(main.__file__, c.TEST_MANAGE_DB, hasattr(c, 'DB_HOST'))",
        )
        assert result.returncode == 0, result.stderr[-2000:]
        assert result.stdout.split() == [str(main_py), "True", "True"]
