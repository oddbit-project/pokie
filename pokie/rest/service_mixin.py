import copy

from rick_db import DbGrid, Repository
from rick_db.mapper import ATTR_PRIMARY_KEY


def without_pk(record, pk: str = None):
    """
    Return a copy of record without its primary key value, so an update can only target the given id
    :param record: Record object
    :param pk: optional primary key column; defaults to the record's primary key
    :return: record, or a copy of it without the primary key value
    """
    if pk is None:
        pk = getattr(record, ATTR_PRIMARY_KEY, None)
    data = record.asrecord()
    if pk is None or pk not in data:
        return record
    del data[pk]
    return copy.copy(record).fromrecord(data)


class RestServiceMixin:
    def get(self, id_record):
        return self.repository.fetch_pk(id_record)

    def delete(self, id_record):
        return self.repository.delete_pk(id_record)

    def insert(self, record):
        return self.repository.insert_pk(record)

    def update(self, id_record, record):
        repository = self.repository
        return repository.update(without_pk(record, repository.pk), id_record)

    def exists(self, id_record):
        return self.repository.valid_pk(id_record)

    def list(
        self,
        search_fields: list = None,
        search_text: str = None,
        match_fields: dict = None,
        limit: int = None,
        offset: int = None,
        sort_fields: dict = None,
    ):
        grid = DbGrid(self.repository, search_fields, DbGrid.SEARCH_ANY)
        return grid.run(
            None,
            search_text=search_text,
            match_fields=match_fields,
            limit=limit,
            offset=offset,
            sort_fields=sort_fields,
        )

    @property
    def repository(self) -> Repository:
        raise RuntimeError("RestServiceMixin::repository must be overridden")
