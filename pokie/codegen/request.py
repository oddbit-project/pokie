import re

from rick.util.string import snake_to_camel, snake_to_pascal
from rick.form import RequestRecord, field
from rick_db.mapper import ATTR_FIELDS, ATTR_PRIMARY_KEY
from pokie.codegen.spec import FieldSpec, TableSpec
from pokie.codegen.textfile import TextBuffer

# valid SQL/Python identifier pattern for codegen interpolation
_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _check_identifier(value: str):
    if value is None or not _IDENTIFIER_RE.match(str(value)):
        raise ValueError("RequestGenerator: invalid identifier '{}'".format(value))


class RequestGenerator:
    # default validators for misc data types
    validators = {
        "int2": ["numeric"],
        "int4": ["numeric"],
        "int8": ["numeric"],
        "numeric": ["decimal"],
        "bool": ["bool"],
        "timestamptz": ["iso8601"],
        "timestamp": ["iso8601"],
        "date": ["iso8601"],
    }

    def _field(self, f: FieldSpec, camelcase=False) -> tuple:
        """
        Generate a RequestRecord field definition
        :param f:
        :param camelcase:
        :return: touple with (name, validators, bind_name)
        """
        validators = []
        if not f.pk:
            _check_identifier(f.name)
            name = f.name if camelcase is False else snake_to_camel(f.name)
            target = f.name

            if not f.nullable and not f.auto and not f.has_default:
                validators.append("required")
        else:
            # primary key name is always id
            # if it is an auto number, validate as id
            name = "id"
            target = "id"
            if f.auto:
                validators.append("id")
            else:
                validators.append("required")

        # add predefined validators for data types
        if f.dtype in self.validators.keys():
            for v in self.validators[f.dtype]:
                validators.append(v)

        # add maxlen if defined in spec
        if "maxlen" in f.dtype_spec.keys():
            validators.append("maxlen:{}".format(str(f.dtype_spec["maxlen"])))

        # add foreign key lookup
        if f.fk:
            _check_identifier(f.fk_schema)
            _check_identifier(f.fk_table)
            _check_identifier(f.fk_column)
            validators.append(
                "pk:{}.{},{}".format(f.fk_schema, f.fk_table, f.fk_column)
            )

        return name, validators, target

    def _gen_field_src(self, f: FieldSpec, camelcase=False) -> str:
        """
        Assemble a field definition source code line
        :param f:
        :param db_camelcase:
        :return: str
        """
        name, validators, target = self._field(f, camelcase)
        validators = "|".join(validators)
        return "'{name}': field(validators='{validators}', bind='{bind}'),".format(
            name=name, validators=validators, bind=target
        )

    def generate_source(
        self,
        spec: TableSpec,
        camelcase=False,
        gen: TextBuffer = None,
        imports=True,
    ):
        """
        Generate a Rick RequestRecord source file

        :param spec: Table spec
        :param camelcase: if True, attributes will be camelCased
        :param gen: optional TextBuffer
        :param imports: if True, generate import line
        :return: source code string
        """
        if gen is None:
            gen = TextBuffer()

        if imports is True:
            gen.writeln("from rick.form import RequestRecord, field", newlines=2)

        gen.writeln(
            "class {}Request(RequestRecord):".format(snake_to_pascal(spec.table))
        )
        gen.writeln("fields = {", level=1)
        for f in spec.fields:
            if f.pk and f.auto:
                # the database assigns an auto-generated primary key; a client-chosen one is never bound
                continue
            gen.writeln(self._gen_field_src(f, camelcase), level=2)
        gen.writeln("}", level=1)
        gen.writeln(gen.newline())
        return gen.read()

    def generate_class(
        self, spec: TableSpec, camelcase=False, record_class=None
    ) -> RequestRecord:
        """
        Generate a Rick RequestRecord class from a spec
        :param spec:
        :param camelcase: if True, attributes will be camelCased
        :param db_camelcase: if True, db record attributes will be camelCased
        :param record_class: optional record class the request binds to; fields bind to its attribute for each column
            (the table's primary key gets no field when the record is keyed on another column); a non-pk column the
            record does not map, whose name is one of its attributes, gets no field
        :return: RequestRecord class
        """
        attributes = {}
        attribute_names = set()
        record_pk = None
        if record_class is not None:
            record_pk = getattr(record_class, ATTR_PRIMARY_KEY, None)
            fieldmap = getattr(record_class, ATTR_FIELDS, {})
            attributes = {
                column: attr for attr, column in fieldmap.items() if isinstance(column, str)
            }
            attribute_names = set(fieldmap.keys())

        class reqRecord(RequestRecord):
            pass

        fields = {}
        for f in spec.fields:
            if f.pk and f.auto:
                # the database assigns an auto-generated primary key; a client-chosen one is never bound
                continue
            if f.pk and record_class is not None and record_pk != f.name:
                # the record is keyed on another column, so updates would not protect the table's key: never bind it
                continue
            if not f.pk and f.name not in attributes and f.name in attribute_names:
                # the record does not map this column, and its name is an attribute mapped to another column
                continue
            name, validators, target = self._field(f, camelcase)
            fields[name] = field(
                validators="|".join(validators),
                bind=attributes.get(f.name, target),
            )

        setattr(reqRecord, "fields", fields)

        return reqRecord
