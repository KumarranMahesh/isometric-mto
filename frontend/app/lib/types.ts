export type Category =
  | "PIPE" | "FITTING" | "FLANGE" | "VALVE"
  | "GASKET" | "BOLT" | "SUPPORT" | "INSTRUMENT";

export interface MTOItem {
  item_no: number;
  category: Category;
  description: string;
  size_nps: string;
  schedule_rating: string | null;
  material_spec: string | null;
  end_type: string | null;
  quantity: number;
  unit: string;
  length_m: number | null;
  confidence: number | null;
  remarks: string;
  derived: boolean;
}

export interface DrawingMeta {
  drawing_no: string | null;
  revision: string | null;
  line_number: string | null;
  nps: string | null;
  material_class: string | null;
  service: string | null;
  sheet: string | null;
  project: string | null;
}

export interface Summary {
  total_pipe_length_m: number;
  fittings: number;
  flanges: number;
  valves: number;
  gaskets: number;
  bolt_sets: number;
  field_welds: number;
  supports: number;
}

export interface MTOResult {
  drawing_meta: DrawingMeta;
  items: MTOItem[];
  summary: Summary;
  source: string;
  warnings: string[];
}

export type JobStatus = "queued" | "processing" | "done" | "error";

export interface StatusResponse {
  job_id: string;
  status: JobStatus;
  filename: string;
  mto: MTOResult | null;
  error: string | null;
}
