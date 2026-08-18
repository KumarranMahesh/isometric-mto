import type { StatusResponse } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export const MAX_UPLOAD_BYTES = 20 * 1024 * 1024;
export const ACCEPTED = ["image/png", "image/jpeg", "image/jpg", "application/pdf"];

export function validateFile(file: File): string | null {
  if (!ACCEPTED.includes(file.type)) {
    return "Unsupported file type. Upload a PNG, JPG or PDF.";
  }
  if (file.size > MAX_UPLOAD_BYTES) {
    return `File is ${(file.size / 1024 / 1024).toFixed(1)} MB; the limit is 20 MB.`;
  }
  return null;
}

async function readError(res: Response): Promise<string> {
  try {
    const body = await res.json();
    return typeof body.detail === "string" ? body.detail : `Request failed (${res.status}).`;
  } catch {
    return `Request failed (${res.status}).`;
  }
}

/**
 * Upload via XMLHttpRequest rather than fetch, because fetch cannot report
 * upload progress. onProgress fires with an integer percentage during the
 * request body transfer. fetch stays for status polling and CSV, which have
 * nothing to stream.
 */
export function uploadDrawing(
  file: File,
  onProgress?: (percent: number) => void,
): Promise<string> {
  const form = new FormData();
  form.append("file", file);

  return new Promise<string>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE}/api/upload`);

    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && onProgress) {
        onProgress(Math.round((e.loaded / e.total) * 100));
      }
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          resolve(JSON.parse(xhr.responseText).job_id as string);
        } catch {
          reject(new Error("Malformed upload response."));
        }
      } else {
        let detail = `Upload failed (${xhr.status}).`;
        try {
          const body = JSON.parse(xhr.responseText);
          if (typeof body.detail === "string") detail = body.detail;
        } catch {
          /* keep the status-based message */
        }
        reject(new Error(detail));
      }
    };
    xhr.onerror = () => reject(new Error("Network error during upload."));
    xhr.send(form);
  });
}

export async function getStatus(jobId: string): Promise<StatusResponse> {
  const res = await fetch(`${API_BASE}/api/mto/${jobId}`);
  if (!res.ok) throw new Error(await readError(res));
  return (await res.json()) as StatusResponse;
}

export function csvUrl(jobId: string): string {
  return `${API_BASE}/api/mto/${jobId}/csv`;
}

/** URL of the backend-rendered PNG of the drawing (works for PDFs too). */
export function imageUrl(jobId: string): string {
  return `${API_BASE}/api/mto/${jobId}/image`;
}

/** Poll until the job leaves the processing state, or time out. */
export async function pollUntilDone(
  jobId: string,
  onTick?: (s: StatusResponse) => void,
  timeoutMs = 120000,
): Promise<StatusResponse> {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    const status = await getStatus(jobId);
    onTick?.(status);
    if (status.status === "done" || status.status === "error") return status;
    await new Promise((r) => setTimeout(r, 800));
  }
  throw new Error("Timed out waiting for extraction.");
}
