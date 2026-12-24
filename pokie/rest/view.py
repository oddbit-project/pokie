from typing import List

from flask import request
from flask.typing import ResponseReturnValue
from psycopg2 import IntegrityError, DataError

from pokie.http import DbGridRequest, PokieView
from pokie.rest import RestService, RestServiceMixin
from pokie.constants import DI_SERVICES, HTTP_BADREQ, HTTP_INTERNAL_ERROR


class RestView(PokieView):
    """
    Note: RestView extends PokieView, which is unauthenticated. When generating
    endpoints via Auto.rest()/Auto.view(), authentication is enforced by default
    (auth=True composes PokieAuthView into the view); pass auth=False for public
    access. If you instantiate RestView directly, it remains unauthenticated unless
    you also extend PokieAuthView.
    """

    record_class = None
    search_fields = None  # type: List
    service_name = None
    list_limit = -1
    camel_case = False

    def get(self, id_record=None):
        """
        Read single record by id
        :param id_record:
        :return:
        """
        if id_record is None:
            return self.list()

        record = self.svc.get(id_record)
        if record is None:
            return self.not_found()

        return self.success(record)

    def list(self):
        """
        Query records
        :return:
        """
        search_fields = self.search_fields if self.search_fields is not None else []
        dbgrid_request = DbGridRequest(
            self.record_class, use_camel_case=self.camel_case
        )

        if not dbgrid_request.is_valid(request.args):
            return self.request_error(dbgrid_request)
        try:
            count, data = self.svc.list(
                **dbgrid_request.dbgrid_parameters(self.list_limit, search_fields)
            )
            result = {"total": count, "items": data}
            return self.success(result)
        except Exception as e:
            self.logger.exception(e)
            return self.error("internal error", code=HTTP_INTERNAL_ERROR)

    def post(self):
        """
        Create Record
        :return:
        """
        if self.request is None:
            return self.error("invalid request", code=HTTP_BADREQ)
        record = self.request.bind(self.record_class)
        result = self.svc.insert(record)
        return self.success({"id": result})

    def put(self, id_record):
        """
        Update Record
        :return:
        """
        if not self.svc.exists(id_record):
            return self.not_found()
        if self.request is None:
            return self.error("invalid request", code=HTTP_BADREQ)
        record = self.request.bind(self.record_class)
        self.svc.update(id_record, record)
        return self.success()

    def patch(self, id_record):
        """
        Update Record; PATCH is handled as PUT
        :return:
        """
        return self.put(id_record)

    def delete(self, id_record):
        """
        delete Record by id
        :param id_record:
        :return:
        """
        if not self.svc.exists(id_record):
            return self.not_found()

        self.svc.delete(id_record)
        return self.success()

    def exception_handler(self, e) -> ResponseReturnValue:
        if e is not None:
            self.logger.exception(e)
        if isinstance(e, (IntegrityError, DataError)):
            return self.error("bad request", code=HTTP_BADREQ)
        return self.error("internal error", code=HTTP_INTERNAL_ERROR)

    @property
    def svc(self) -> RestService:
        mgr = self.di.get(DI_SERVICES)
        if not self.service_name:
            if self.record_class is None:
                raise RuntimeError("RestView: record_class or service_name must be set")
            # generated views share __module__ and may share a record name; id() keeps the key
            # unique, and cannot be reused while the registered service holds record_class
            svc_name = "svc.rest.{}.{}.{:x}".format(
                self.__module__,
                str(self.record_class.__name__).replace("Record", "", 1),
                id(self.record_class),
            )
            if mgr.contains(svc_name):
                return mgr.get(svc_name)

            # build service
            svc = RestService(self.di)
            svc.set_record_class(self.record_class)

            # register it in the service manager; contains() and register() are not atomic, so a
            # concurrent first request may have registered it in between - use that one
            try:
                mgr.register(svc_name, svc)
            except ValueError:
                return mgr.get(svc_name)
            return svc

        svc = mgr.get(self.service_name)
        if not isinstance(svc, RestServiceMixin):
            raise RuntimeError("Service '{}' does not implement RestService mixin".format(self.service_name))
        return svc
