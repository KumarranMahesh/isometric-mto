"use client";

import { useCallback, useEffect, useState } from "react";
import UploadZone from "./components/UploadZone";
import DrawingPreview from "./components/DrawingPreview";
import MetaPanel from "./components/MetaPanel";
import SummaryChips from "./components/SummaryChips";
import MTOTable from "./components/MTOTable";
import { csvUrl, imageUrl, pollUntilDone, uploadDrawing } from "./lib/api";
import type { MTOResult } from "./lib/types";

type Phase = "idle" | "uploading" | "processing" | "done" | "error";

function LogoMark() {
  return (
    <span className="logo" aria-hidden>
      <svg viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 2 3 7v10l9 5 9-5V7l-9-5Z" />
        <path d="M3 7l9 5 9-5M12 12v10" />
      </svg>
    </span>
  );
}

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [phase, setPhase] = useState<Phase>("idle");
  const [jobId, setJobId] = useState<string | null>(null);
  const [result, setResult] = useState<MTOResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    return () => { if (previewUrl) URL.revokeObjectURL(previewUrl); };
  }, [previewUrl]);

  const reset = useCallback(() => {
    setResult(null);
    setError(null);
    setJobId(null);
    setPhase("idle");
  }, []);

  async function start(f: File) {
    reset();
    setFile(f);
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(f.type.startsWith("image/") ? URL.createObjectURL(f) : null);

    try {
      setPhase("uploading");
      setProgress(0);
      const id = await uploadDrawing(f, setProgress);
      setJobId(id);
      setPhase("processing");
      const final = await pollUntilDone(id);
      if (final.status === "error" || !final.mto) {
        setError(final.error || "Extraction failed.");
        setPhase("error");
        return;
      }
      setResult(final.mto);
      setPhase("done");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong.");
      setPhase("error");
    }
  }

  const busy = phase === "uploading" || phase === "processing";
  const live = result?.source === "gemini";

  return (
    <div className="wrap">
      <header className="masthead">
        <LogoMark />
        <div className="titles">
          <h1>Isometric → MTO</h1>
          <span className="sub">Piping drawing · automated material take-off</span>
        </div>
        {result && (
          <span className={`status-pill ${live ? "live" : "mock"}`}>
            <span className="dot" />
            {live ? "Live · Gemini" : "Mock pipeline"}
          </span>
        )}
      </header>

      {phase === "idle" && (
        <section className="hero">
          <h2>Turn a drawing into a bill of materials</h2>
          <p>Upload one piping isometric and get a structured take-off you can export to CSV.</p>
          <UploadZone onFile={start} onReject={(m) => { setError(m); setPhase("error"); }} />
        </section>
      )}

      {error && (
        <div className="banner error">
          <span>{error}</span>
          <button className="btn ghost" style={{ padding: "5px 12px" }} onClick={reset}>
            Try again
          </button>
        </div>
      )}

      {busy && (
        <div className="center-state">
          {phase === "uploading" ? (
            <>
              <div className="progress" role="progressbar" aria-valuenow={progress}>
                <div className="bar" style={{ width: `${progress}%` }} />
              </div>
              <div>Uploading drawing… {progress}%</div>
            </>
          ) : (
            <>
              <span className="spinner" /> Running extraction pipeline…
            </>
          )}
        </div>
      )}

      {result && phase === "done" && (
        <div className="results">
          {result.source === "mock" && (
            <div className="banner mock">
              Mock pipeline (no GEMINI_API_KEY set). Figures are a realistic sample, not read from your drawing.
            </div>
          )}
          {result.warnings
            .filter((w) => !w.startsWith("Mock pipeline"))
            .map((w, i) => <div className="banner" key={i}>{w}</div>)}

          <div className="split">
            <div className="col">
              <div className="panel">
                <div className="section-label">Drawing</div>
                <DrawingPreview file={file} imageUrl={jobId ? imageUrl(jobId) : null} previewUrl={previewUrl} />
              </div>
              <div className="panel">
                <div className="section-label">Metadata</div>
                <MetaPanel meta={result.drawing_meta} />
              </div>
            </div>
            <div className="col">
              <div className="panel">
                <div className="section-label">Summary</div>
                <SummaryChips summary={result.summary} />
              </div>
              <div className="panel">
                <div className="section-label">Material take-off — {result.items.length} items</div>
                <MTOTable items={result.items} />
              </div>
            </div>
          </div>

          <div className="toolbar">
            <button className="btn ghost" onClick={reset}>New drawing</button>
            {jobId && <a className="btn" href={csvUrl(jobId)}>Export CSV</a>}
          </div>
        </div>
      )}

      <footer>
        Detection + reconciliation pipeline · pipe by length, everything else by count ·
        gaskets and bolt sets derived per flanged joint.
      </footer>
    </div>
  );
}
