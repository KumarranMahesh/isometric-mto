import type { DrawingMeta } from "../lib/types";

const ROWS: [keyof DrawingMeta, string][] = [
  ["line_number", "Line number"],
  ["drawing_no", "Drawing no."],
  ["revision", "Rev"],
  ["nps", "Size (NPS)"],
  ["material_class", "Material class"],
  ["service", "Service"],
];

export default function MetaPanel({ meta }: { meta: DrawingMeta }) {
  return (
    <div className="meta">
      {ROWS.map(([key, label]) => (
        <div className="cell" key={key}>
          <div className="k">{label}</div>
          <div className="v">{meta[key] || "—"}</div>
        </div>
      ))}
    </div>
  );
}
