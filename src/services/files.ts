/**
 * File uploads and downloads (Spec 07, apps/files).
 *
 * The server decides how: with S3 it returns presigned multipart `parts` and the browser PUTs
 * each slice straight to S3; without S3 it returns an `uploadUrl` and the browser PUTs the whole
 * file to the API. Either way the last call is `complete`, which checks the size and scans.
 *
 * Uppy is not used: no new npm packages are allowed in this wave. See docs/uppy-livekit-plan.md.
 */
import type { ChatFile } from "@/types/platform";
import { useAuthStore } from "@/stores/auth-store";

import { apiRequest } from "./api-client";
import { REAL_API_BASE } from "./http-transport";

export type UploadScope = "message" | "deliverable" | "portfolio" | "document";

type StartAnswer = {
  id: string;
  backend: "s3" | "local";
  maxBytes: number;
  partSize?: number;
  parts?: { number: number; url: string }[];
  uploadUrl?: string;
};

const PARALLEL_PARTS = 3;

/** PUT one body with progress. Resolves with the ETag header (S3 parts need it). */
function put(
  url: string,
  body: Blob,
  headers: Record<string, string>,
  onBytes: (loaded: number) => void,
): Promise<string> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("PUT", url);
    Object.entries(headers).forEach(([k, v]) => xhr.setRequestHeader(k, v));
    xhr.upload.onprogress = (e) => onBytes(e.loaded);
    xhr.onerror = () => reject(new Error("upload_failed"));
    xhr.onload = () =>
      xhr.status >= 200 && xhr.status < 300
        ? resolve((xhr.getResponseHeader("ETag") ?? "").replace(/"/g, ""))
        : reject(new Error(xhr.status === 413 ? "too_large" : "upload_failed"));
    xhr.send(body);
  });
}

export async function uploadFile(
  file: File,
  options: { scope: UploadScope; contextId?: string; onProgress?: (fraction: number) => void },
): Promise<ChatFile> {
  const start = await apiRequest<StartAnswer>("/files/uploads", {
    method: "POST",
    body: {
      name: file.name,
      size: file.size,
      mime: file.type || "application/octet-stream",
      scope: options.scope,
      contextId: options.contextId ?? "",
    },
  });
  const report = (loaded: number) => options.onProgress?.(Math.min(1, loaded / file.size));

  if (start.backend === "s3" && start.parts && start.partSize) {
    const size = start.partSize;
    const loadedByPart = new Map<number, number>();
    const etags: { number: number; etag: string }[] = [];
    const queue = [...start.parts];
    const worker = async () => {
      for (let part = queue.shift(); part; part = queue.shift()) {
        const slice = file.slice((part.number - 1) * size, part.number * size);
        const etag = await put(part.url, slice, {}, (n) => {
          loadedByPart.set(part.number, n);
          report([...loadedByPart.values()].reduce((a, b) => a + b, 0));
        });
        etags.push({ number: part.number, etag });
      }
    };
    await Promise.all(Array.from({ length: PARALLEL_PARTS }, worker));
    return apiRequest<ChatFile>(`/files/uploads/${start.id}/complete`, {
      method: "POST",
      body: { parts: etags.sort((a, b) => a.number - b.number) },
    });
  }

  const token = useAuthStore.getState().accessToken;
  const base = REAL_API_BASE.replace(/\/api\/v1$/, "");
  await put(
    `${base}${start.uploadUrl ?? ""}`,
    file,
    {
      "Content-Type": "application/octet-stream",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    report,
  );
  return apiRequest<ChatFile>(`/files/uploads/${start.id}/complete`, { method: "POST", body: {} });
}

/** A short-lived link to the file. The server checks that you may open it. */
export function fileLink(id: string, inline = false) {
  return apiRequest<{ url: string; expiresIn: number; name: string; disposition: string }>(
    `/files/${id}/download`,
    { query: inline ? { inline: 1 } : {} },
  );
}
