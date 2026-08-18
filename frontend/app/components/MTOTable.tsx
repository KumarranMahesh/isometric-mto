import type { MTOItem } from "../lib/types";

function confidenceCell(c: number | null) {
  if (c === null || c === undefined) return <span className="conf">—</span>;
  const pct = Math.round(c * 100);
  const color = c >= 0.85 ? "#15925a" : c >= 0.6 ? "#b7791f" : "#e0483f";
  return <span className="conf" style={{ color }}>{pct}%</span>;
}

export default function MTOTable({ items }: { items: MTOItem[] }) {
  return (
    <div className="table-wrap">
      <table className="mto">
        <thead>
          <tr>
            <th>#</th>
            <th>Cat</th>
            <th>Description</th>
            <th>Size</th>
            <th>Sched/Class</th>
            <th>Material</th>
            <th>End</th>
            <th>Qty</th>
            <th>Unit</th>
            <th>Length&nbsp;m</th>
            <th>Conf</th>
          </tr>
        </thead>
        <tbody>
          {items.map((it) => (
            <tr key={it.item_no} className={it.derived ? "derived" : ""}>
              <td className="num" data-label="#">{it.item_no}</td>
              <td className="cat" data-label="Category">
                {it.category}
                {it.derived && <span className="tag">derived</span>}
              </td>
              <td data-label="Description">{it.description}</td>
              <td data-label="Size">{it.size_nps}</td>
              <td data-label="Sched/Class">{it.schedule_rating || "—"}</td>
              <td data-label="Material">{it.material_spec || "—"}</td>
              <td data-label="End">{it.end_type || "—"}</td>
              <td className="num" data-label="Qty">{it.quantity}</td>
              <td data-label="Unit">{it.unit}</td>
              <td className="num" data-label="Length m">{it.length_m ?? "—"}</td>
              <td data-label="Confidence">{confidenceCell(it.confidence)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
