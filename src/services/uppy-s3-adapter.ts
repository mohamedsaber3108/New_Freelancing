/**
 * The five functions Uppy's `@uppy/aws-s3` plugin asks for (multipart mode), written against our
 * Files API (apps/files). It imports no Uppy package, so it builds and is tested today. Needs npm:
 * `@uppy/core`, `@uppy/dashboard` and `@uppy/aws-s3` are not installed (no npm install in this
 * wave). When they are, pass the result to the plugin:
 *
 *   uppy.use(AwsS3, { shouldUseMultipart: true, ...makeUppyS3Adapter(request) });
 *
 * The file's `meta` must carry `scope` ("deliverable" | "portfolio" | "message" | "document") and,
 * for deliverables and messages, `contextId`. Our file id plays both Uppy's `uploadId` and `key`.
 * S3 backend only: the local backend has no parts, so keep `src/services/files.ts` for it.
 */

export type UppyFile = {
  name: string;
  size: number | null;
  type?: string;
  meta: { scope?: string; contextId?: string };
};

export type Request = <T>(path: string, init?: { method?: string; body?: unknown }) => Promise<T>;

type Part = { PartNumber: number; Size: number; ETag: string };
type Ref = { uploadId: string; key: string; signal?: AbortSignal };

export function makeUppyS3Adapter(request: Request) {
  return {
    async createMultipartUpload(file: UppyFile) {
      const start = await request<{ id: string; backend: string }>("/files/uploads", {
        method: "POST",
        body: {
          name: file.name,
          size: file.size ?? 0,
          mime: file.type || "application/octet-stream",
          scope: file.meta.scope ?? "document",
          contextId: file.meta.contextId ?? "",
        },
      });
      if (start.backend !== "s3") throw new Error("multipart_needs_s3");
      return { uploadId: start.id, key: start.id };
    },

    async signPart(_file: UppyFile, part: Ref & { partNumber: number }) {
      const out = await request<{ url: string }>(`/files/uploads/${part.uploadId}/parts/sign`, {
        method: "POST",
        body: { number: part.partNumber },
      });
      return { url: out.url };
    },

    async listParts(_file: UppyFile, ref: Ref): Promise<Part[]> {
      const out = await request<{ parts: { number: number; etag: string; size: number }[] }>(
        `/files/uploads/${ref.uploadId}/parts`,
      );
      return out.parts.map((p) => ({ PartNumber: p.number, Size: p.size, ETag: p.etag }));
    },

    async abortMultipartUpload(_file: UppyFile, ref: Ref) {
      await request(`/files/uploads/${ref.uploadId}/abort`, { method: "POST" });
    },

    async completeMultipartUpload(_file: UppyFile, ref: Ref & { parts: Part[] }) {
      const out = await request<{ id: string }>(`/files/uploads/${ref.uploadId}/complete`, {
        method: "POST",
        body: { parts: ref.parts.map((p) => ({ number: p.PartNumber, etag: p.ETag })) },
      });
      return { location: out.id };
    },
  };
}
