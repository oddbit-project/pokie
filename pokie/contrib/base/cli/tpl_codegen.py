import importlib.metadata
import os
import sys
from argparse import ArgumentParser
from pathlib import Path
from pokie.codegen.template import TemplateProcessor
from pokie.core import CliCommand


def shadows_module(name: str) -> bool:
    """
    True if a package named name would shadow a module of the Python environment: "main" (an application's main.py),
    a top-level module this process has loaded, or one an installed distribution provides
    """
    if name == "main" or name in {module.split(".")[0] for module in list(sys.modules)}:
        return True
    return name in importlib.metadata.packages_distributions()


class TplGenCommand(CliCommand):
    def check_name(self, name: str) -> bool:
        if shadows_module(name):
            self.tty.error(
                "error: name '{}' would shadow a module of this Python environment".format(
                    name
                )
            )
            return False
        return True

    def arguments(self, parser: ArgumentParser):
        parser.add_argument("name", type=str, help="new module name")
        parser.add_argument("path", type=str, help="where to create the module")

    def get_template_path(self, args) -> Path:
        raise RuntimeError("abstract method")

    def get_vars(self, args):
        return {}

    def run(self, args) -> bool:
        base_path = Path(args.path)
        if not base_path.exists() or not base_path.is_dir():
            self.tty.error(
                "error: directory '{}' does not exist".format(str(base_path))
            )
            return False

        if not self.check_name(Path(args.name).name):
            return False

        dest_path = base_path / Path(args.name)
        if dest_path.exists():
            self.tty.error(
                "error: directory '{}' already exists".format(str(dest_path))
            )
            return False

        tpl_path = self.get_template_path(args)
        vars = self.get_vars(args)

        self.tty.write(self.tty.colorizer.white("generating structure..."))
        processor = TemplateProcessor([tpl_path])
        processor.process(tpl_path, dest_path, vars, self.tty)
        self.tty.write(self.tty.colorizer.green("template processed successfully!"))
        return True


class ModuleGenCmd(TplGenCommand):
    description = "create module structure"

    def get_template_path(self, args) -> Path:
        return (
            Path(os.path.dirname(__file__))
            / Path("..")
            / Path("template")
            / Path("module")
        )

    def get_vars(self, args):
        return {"{module_name}": args.name, "{ModuleName}": args.name.capitalize()}


class AppGenCmd(ModuleGenCmd):
    description = "create Pokie application"

    def get_main_path(self) -> Path:
        return (
            Path(os.path.dirname(__file__))
            / Path("..")
            / Path("template")
            / Path("application")
        )

    def arguments(self, parser: ArgumentParser):
        parser.add_argument("name", type=str, help="application name")
        parser.add_argument("path", type=str, help="where to create the application")

    def run(self, args) -> bool:
        base_path = Path(args.path)
        if not base_path.exists() or not base_path.is_dir():
            self.tty.error(
                "error: directory '{}' does not exist".format(str(base_path))
            )
            return False

        if not self.check_name(Path(args.name).name):
            return False

        dest_path = base_path / Path(args.name)
        if dest_path.exists():
            self.tty.error(
                "error: directory '{}' already exists".format(str(dest_path))
            )
            return False

        tpl_path = self.get_template_path(args)
        vars = self.get_vars(args)

        # generate module
        self.tty.write(self.tty.colorizer.white("generating module structure..."))
        processor = TemplateProcessor([tpl_path])
        processor.process(tpl_path, dest_path, vars, self.tty)

        # generate app
        tpl_path = self.get_main_path()
        self.tty.write(self.tty.colorizer.white("generating main.py..."))
        processor = TemplateProcessor([tpl_path])
        processor.process(tpl_path, base_path, vars, self.tty)

        self.tty.write(self.tty.colorizer.green("operation completed sucessfully!"))
        return True
