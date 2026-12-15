/**
 * Pure settings for the Uppy uploader (spec 07 task 10). No Uppy import, so node tests can use it.
 * The server (apps/files/policy.py) is the authority on types and sizes; these limits only stop a
 * hopeless upload before it starts.
 */

export type UploadScope = "message" | "deliverable" | "portfolio" | "document";

const MB = 1024 * 1024;

/** Largest file the server accepts per scope: deliverables 2 GB, images 20 MB, documents 100 MB. */
export function maxBytesFor(scope: UploadScope): number {
  switch (scope) {
    case "deliverable":
      return 2048 * MB;
    case "portfolio":
      return 20 * MB;
    default:
      return 100 * MB;
  }
}

/** The file ids Uppy reports after an upload: our file id is the `uploadURL` of each result. */
export function uploadedIds(
  successful: ReadonlyArray<{ name?: string | null; uploadURL?: string | null }> | undefined,
): { id: string; name: string }[] {
  return (successful ?? [])
    .filter((f) => Boolean(f.uploadURL))
    .map((f) => ({ id: String(f.uploadURL), name: f.name ?? "" }));
}
