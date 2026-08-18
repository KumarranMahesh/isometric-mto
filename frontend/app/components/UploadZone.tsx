"use client";

import { useRef, useState } from "react";
import { validateFile } from "../lib/api";

interface Props {
  disabled?: boolean;
  onFile: (file: File) => void;
  onReject: (message: string) => void;
}

export default function UploadZone({ disabled, onFile, onReject }: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [drag, setDrag] = useState(false);

  function handle(file: File | undefined) {
    if (!file) return;
    const err = validateFile(file);
    if (err) {
      onReject(err);
      return;
    }
    onFile(file);
  }

  return (
    <div
      className={`dropzone ${drag ? "drag" : ""}`}
      onClick={() => !disabled && inputRef.current?.click()}
      onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
      onDragLeave={() => setDrag(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDrag(false);
        if (!disabled) handle(e.dataTransfer.files[0]);
      }}
    >
      <div className="dz-icon" aria-hidden>
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 16V4m0 0-4 4m4-4 4 4" />
          <path d="M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3" />
        </svg>
      </div>
      <div className="big">Drop an isometric drawing</div>
      <div className="hint">PNG, JPG or PDF &middot; one sheet &middot; max 20 MB &middot; or click to browse</div>
      <input
        ref={inputRef}
        type="file"
        accept=".png,.jpg,.jpeg,.pdf,image/png,image/jpeg,application/pdf"
        onChange={(e) => handle(e.target.files?.[0])}
      />
    </div>
  );
}
