# Files (Spec 07)

## API

| Call | What it does |
|---|---|
| `POST /api/v1/files/uploads` `{name,size,mime,scope,contextId}` | Checks type and size, creates a `StoredFile` (`uploading`). S3: returns `partSize` and presigned `parts`. Local: returns `uploadUrl`. |
| `PUT <uploadUrl>` (local only) | The browser sends the raw bytes. More bytes than declared gives 413. |
| `POST /api/v1/files/uploads/<id>/complete` `{parts:[{number,etag}], sha256?}` | S3: joins the parts and reads the real size. Checks it equals the declared size. Sets `ready` and `scan_status=pending`, then scans. |
| `POST /api/v1/files/uploads/<id>/parts/sign` `{number}` | S3 only. One presigned URL for one part (for the Uppy multipart client). 1 to 10000. |
| `GET /api/v1/files/uploads/<id>/parts` | S3 only. The parts S3 already holds (`number`, `etag`, `size`), all pages, so an upload can resume. |
| `POST /api/v1/files/uploads/<id>/abort` | Cancels an unfinished upload, frees the S3 session or the local bytes. Safe to repeat. 204. |
| `GET /api/v1/files/<id>/download[?inline=1]` | Permission check, then a short-lived link (300 s, `FILES_DOWNLOAD_TTL_S`). |

Limits: images 20 MB, documents 100 MB, deliverables 2 GB. Executables are refused in every scope.
Outside the `deliverable` scope only the image and document extensions in `apps/files/policy.py`
are accepted. Local uploads are also capped by `MAX_UPLOAD_SIZE_MB` (nginx allows 25 MB bodies).
Keys are random (`uploads/YYYY/MM/<32 hex>`); the user's file name is only stored as text.

Who may download: the owner; for `message` files, members of the conversation; for `deliverable`
files, the project's client and provider owner. `portfolio` and `document` files are owner-only
until Spec 08 and the portfolio spec define sharing. Everyone else, and unknown ids, get 404.

Inline display is allowed only for PNG, JPEG, GIF, WebP and PDF, and only when the caller asks for
it. HTML, SVG, XML and everything else is `attachment`. Local downloads add `nosniff` and a
sandbox CSP.

## Scan engine

`files.scan` (queue `default`) reads the first 8 KB and asks the scanner selected by
`FILES_SCANNER` (default `apps.files.scanning.NoopScanner`). The no-op scanner runs no antivirus.
It blocks executables and files whose bytes do not match the extension (a PNG named `.pdf`).
Only `clean` files can be downloaded; `pending` returns 409, `blocked` returns 403.

### ClamAV plan (not built)

1. Add a `clamav` service to compose (image `clamav/clamav`, about 1.5 GB RAM; not possible on the
   current host without raising the instance size) with `mem_limit`.
2. Add `ClamScanner(Scanner)` that streams the object to `clamd` over TCP (`INSTREAM`) and returns
   `blocked` with the signature name, or `error` when `clamd` is down (the engine retries).
3. Set `FILES_SCANNER=apps.files.scanning.ClamScanner`. Files stay `pending` while `clamd` is down.
4. Re-scan old files with a one-off engine run once signatures are fresh.

## Known limits

- S3: the sha256 is client-reported (stored lower-cased) because the server does not read a
  2 GB object back. Verify it in the scan engine once ClamAV streams the object anyway.
- Local backend: files live in the `media` volume under `_private/` (not served by nginx). Workers
  do not mount that volume, so the local backend scans inside the request. Use S3 in production.
- S3 CORS and bucket policy are not managed here: the bucket must allow `PUT` from the site origin
  and expose the `ETag` header.
