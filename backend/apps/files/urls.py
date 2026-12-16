from django.urls import path

from .views import (
    FileDownloadView,
    SignedContentView,
    UploadAbortView,
    UploadCompleteView,
    UploadContentView,
    UploadPartsView,
    UploadSignPartView,
    UploadStartView,
)

urlpatterns = [
    path("files/uploads", UploadStartView.as_view(), name="files-upload-start"),
    path(
        "files/uploads/<uuid:upload_id>/content",
        UploadContentView.as_view(),
        name="files-upload-content",
    ),
    path(
        "files/uploads/<uuid:upload_id>/complete",
        UploadCompleteView.as_view(),
        name="files-upload-complete",
    ),
    path(
        "files/uploads/<uuid:upload_id>/parts/sign",
        UploadSignPartView.as_view(),
        name="files-upload-sign-part",
    ),
    path(
        "files/uploads/<uuid:upload_id>/parts",
        UploadPartsView.as_view(),
        name="files-upload-parts",
    ),
    path(
        "files/uploads/<uuid:upload_id>/abort",
        UploadAbortView.as_view(),
        name="files-upload-abort",
    ),
    path("files/content/<str:token>", SignedContentView.as_view(), name="files-signed-content"),
    path("files/<uuid:file_id>/download", FileDownloadView.as_view(), name="files-download"),
]
