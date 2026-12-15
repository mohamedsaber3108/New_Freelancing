"""Files API. Thin views over `services`. Every route needs a signed-in user, except the signed
local download link, which proves access with its signature (listed in PUBLIC_VIEWS)."""

from __future__ import annotations

from django.http import FileResponse, HttpResponse
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework.exceptions import APIException, NotFound, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import services, storage
from .models import StoredFile

_Body = inline_serializer(name="FilesJsonBody", fields={"payload": drf.DictField(required=False)})


class _FileError(APIException):
    def __init__(self, exc: services.FileError):
        super().__init__(detail=exc.message)
        self.status_code = exc.status


def _guard(fn):
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except services.FileError as exc:
            raise _FileError(exc) from exc

    return wrapper


def _int(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError({name: "Send a whole number."})
    return value


@extend_schema(
    tags=["files"], request=_Body, responses={201: OpenApiResponse(description="Upload")}
)
class UploadStartView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "file_upload"

    @_guard
    def post(self, request):
        d = request.data if isinstance(request.data, dict) else {}
        out = services.start_upload(
            request.user,
            name=str(d.get("name", "")),
            size=_int(d.get("size"), "size"),
            mime=str(d.get("mime", "")),
            scope=str(d.get("scope", "")),
            context_id=str(d.get("contextId", "")),
        )
        return Response(out, status=201)


@extend_schema(tags=["files"], request=None, responses={200: OpenApiResponse(description="Stored")})
class UploadContentView(APIView):
    """Local backend only: the browser PUTs the raw bytes here."""

    permission_classes = [IsAuthenticated]
    parser_classes: list = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "file_upload"

    @_guard
    def put(self, request, upload_id):
        f = services.get_own_upload(request.user, upload_id)
        stream = request.stream
        chunks = iter(lambda: stream.read(1024 * 1024), b"") if stream is not None else iter(())
        services.save_local_content(f, chunks)
        return Response({"id": str(f.uuid), "size": f.size})


@extend_schema(tags=["files"], request=_Body, responses={200: OpenApiResponse(description="File")})
class UploadCompleteView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "file_upload"

    @_guard
    def post(self, request, upload_id):
        d = request.data if isinstance(request.data, dict) else {}
        f = services.get_own_upload(request.user, upload_id)
        parts = d.get("parts")
        if parts is not None:
            ok = isinstance(parts, list) and all(
                isinstance(p, dict) and isinstance(p.get("number"), int) and p.get("etag")
                for p in parts
            )
            if not ok:
                raise ValidationError({"parts": "Send [{number, etag}]."})
        f = services.finish_upload(request.user, f, parts=parts, sha256=str(d.get("sha256", "")))
        return Response(services.file_dict(f))


@extend_schema(tags=["files"], request=_Body, responses={200: OpenApiResponse(description="Part")})
class UploadSignPartView(APIView):
    """S3 only: presign one part. The client sends {number}."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "file_upload"

    @_guard
    def post(self, request, upload_id):
        d = request.data if isinstance(request.data, dict) else {}
        f = services.get_own_upload(request.user, upload_id)
        return Response(services.sign_part(f, _int(d.get("number"), "number")))


@extend_schema(tags=["files"], responses={200: OpenApiResponse(description="Parts")})
class UploadPartsView(APIView):
    """S3 only: the parts already stored, for resuming."""

    permission_classes = [IsAuthenticated]

    @_guard
    def get(self, request, upload_id):
        f = services.get_own_upload(request.user, upload_id)
        return Response({"parts": services.list_parts(f)})


@extend_schema(
    tags=["files"], request=None, responses={204: OpenApiResponse(description="Aborted")}
)
class UploadAbortView(APIView):
    permission_classes = [IsAuthenticated]

    @_guard
    def post(self, request, upload_id):
        f = services.get_own_upload(request.user, upload_id)
        services.abort_upload(request.user, f)
        return Response(status=204)


@extend_schema(tags=["files"], responses={200: OpenApiResponse(description="Signed link")})
class FileDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    @_guard
    def get(self, request, file_id):
        f = StoredFile.objects.filter(uuid=file_id).first()
        if not f:
            raise NotFound("File not found.")
        return Response(
            services.download_link(
                request.user, f, inline=request.query_params.get("inline") == "1"
            )
        )


@extend_schema(
    tags=["files"], request=None, responses={200: OpenApiResponse(description="File bytes")}
)
class SignedContentView(APIView):
    """Local backend download. The signed, short-lived token is the credential."""

    permission_classes = [AllowAny]
    authentication_classes: list = []

    @_guard
    def get(self, request, token):
        f, disposition = services.open_signed(token)
        safe = f.original_name.replace('"', "").replace("\r", "").replace("\n", "")
        try:
            resp = FileResponse(open(storage.local_path(f.key), "rb"), content_type=f.mime)
        except OSError:
            return HttpResponse(status=404)
        resp["Content-Disposition"] = f'{disposition}; filename="{safe}"'
        resp["X-Content-Type-Options"] = "nosniff"
        resp["Content-Security-Policy"] = "default-src 'none'; sandbox"
        resp["Cache-Control"] = "private, no-store"
        return resp
