"use client";

interface Props {
  file: File | null;
  imageUrl: string | null;   // backend-rendered PNG (any input type)
  previewUrl: string | null; // client object URL, images only, instant
}

export default function DrawingPreview({ file, imageUrl, previewUrl }: Props) {
  if (!file) {
    return <div className="preview"><div className="placeholder">no drawing loaded</div></div>;
  }
  // Prefer the backend render: it exists for PDFs and images alike and is the
  // exact image the pipeline read. Fall back to the client preview for images.
  const src = imageUrl || previewUrl;
  if (!src) {
    return (
      <div className="preview">
        <div className="placeholder">
          {file.name}
          <br />
          {(file.size / 1024).toFixed(0)} KB
        </div>
      </div>
    );
  }
  return (
    <div className="preview">
      <img src={src} alt={file.name} />
    </div>
  );
}
