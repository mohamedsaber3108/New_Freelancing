/**
 * File picker built on Uppy's Dashboard (spec 07 task 10). Uppy handles choosing, previews, limits
 * and progress; the bytes still go through `uploadFile` in src/services/files.ts, which speaks the
 * apps/files API for both backends (S3 multipart with presigned parts, or the local PUT).
 * Uppy 6's `@uppy/aws-s3` plugin signs requests itself (no createMultipartUpload callbacks), so it
 * does not fit that API; see docs/uppy-livekit-plan.md.
 *
 * The Uppy chunk loads when the user opens the picker, not with the page.
 */
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { useI18n } from "@/i18n/provider";
import { maxBytesFor, uploadedIds, type UploadScope } from "@/lib/uppy-config";
import { uploadFile } from "@/services/files";

export type UploadedFile = { id: string; name: string };

type Props = {
  scope: UploadScope;
  /** Conversation id (message) or project id (deliverable). */
  contextId?: string;
  label: string;
  maxFiles?: number;
  disabled?: boolean;
  onUploaded: (files: UploadedFile[]) => void;
};

type Handle = { open: () => void; destroy: () => void };

export function UppyUploader({ scope, contextId, label, maxFiles = 10, disabled, onUploaded }: Props) {
  const { locale, isRtl, tr } = useI18n();
  const [failed, setFailed] = useState(false);
  const handle = useRef<Handle | null>(null);
  const done = useRef(onUploaded);
  done.current = onUploaded;

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      const [{ default: Uppy }, { default: Dashboard }, en, ar] = await Promise.all([
        import("@uppy/core"),
        import("@uppy/dashboard"),
        import("@uppy/locales/lib/en_US"),
        import("@uppy/locales/lib/ar_SA"),
        import("@uppy/core/css/style.min.css"),
        import("@uppy/dashboard/css/style.min.css"),
      ]);
      if (cancelled) return;
      const uppy = new Uppy({
        autoProceed: false,
        locale: (locale === "ar" ? ar.default : en.default) as never,
        restrictions: { maxNumberOfFiles: maxFiles, maxFileSize: maxBytesFor(scope) },
      });
      uppy.use(Dashboard, {
        inline: false,
        closeAfterFinish: true,
        proudlyDisplayPoweredByUppy: false,
        theme: "auto",
        direction: isRtl ? "rtl" : "ltr",
      });
      // Our own uploader: one `uploadFile` call per file, progress reported back to the Dashboard.
      uppy.addUploader(async (ids) => {
        for (const id of ids) {
          const file = uppy.getFile(id);
          const size = file.size ?? 0;
          uppy.emit("upload-start", [file]);
          try {
            const stored = await uploadFile(file.data as File, {
              scope,
              ...(contextId ? { contextId } : {}),
              onProgress: (fraction) =>
                uppy.emit("upload-progress", uppy.getFile(id), {
                  uploadStarted: Date.now(),
                  bytesUploaded: Math.round(fraction * size),
                  bytesTotal: size,
                }),
            });
            // Our file id travels as `uploadURL`; uploadedIds() reads it back from the results.
            uppy.emit("upload-success", uppy.getFile(id), {
              status: 200,
              body: { id: stored.id },
              uploadURL: stored.id,
            } as never);
          } catch (error) {
            uppy.emit("upload-error", uppy.getFile(id), error as Error);
          }
        }
      });
      uppy.on("complete", (result) => {
        const ok = uploadedIds(result.successful);
        setFailed((result.failed ?? []).length > 0);
        if (ok.length) done.current(ok);
        for (const f of uppy.getFiles()) uppy.removeFile(f.id);
      });
      const dashboard = uppy.getPlugin("Dashboard") as unknown as { openModal: () => Promise<void> };
      handle.current = { open: () => void dashboard.openModal(), destroy: () => uppy.destroy() };
    })();
    return () => {
      cancelled = true;
      handle.current?.destroy();
      handle.current = null;
    };
  }, [scope, contextId, locale, isRtl, maxFiles]);

  return (
    <div className="space-y-1">
      <Button type="button" variant="outline" size="sm" disabled={disabled} onClick={() => handle.current?.open()}>
        {tr(label)}
      </Button>
      {failed ? (
        <p role="alert" className="text-xs text-destructive">
          {tr("Could not upload the file. Try again.")}
        </p>
      ) : null}
    </div>
  );
}
