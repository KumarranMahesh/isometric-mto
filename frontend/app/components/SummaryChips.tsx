import type { Summary } from "../lib/types";

export default function SummaryChips({ summary }: { summary: Summary }) {
  const chips: [string, string][] = [
    [`${summary.total_pipe_length_m}`, "Pipe (m)"],
    [`${summary.fittings}`, "Fittings"],
    [`${summary.flanges}`, "Flanges"],
    [`${summary.valves}`, "Valves"],
    [`${summary.gaskets}/${summary.bolt_sets}`, "Gasket/Bolt"],
    [`${summary.field_welds}`, "Field welds"],
  ];
  return (
    <div className="chips">
      {chips.map(([n, l]) => (
        <div className="chip" key={l}>
          <div className="n">{n}</div>
          <div className="l">{l}</div>
        </div>
      ))}
    </div>
  );
}
