export interface GraphNode {
  id: number | string;
  kind?: string;
  file_path?: string;
  source_file?: string;
  symbol?: string;
  label?: string;
  start_line?: number;
  end_line?: number;
  x?: number;
  y?: number;
  community?: number;
}

export interface GraphEdge {
  id?: number | string;
  kind?: string;
  type?: string;
  src?: number | string;
  dst?: number | string;
  source?: number | string;
  target?: number | string;
  weight?: number;
}

export interface InteractiveGraphData {
  schema?: string;
  nodes: GraphNode[];
  edges?: GraphEdge[];
  links?: GraphEdge[];
  flagged?: Array<number | string>;
  stats?: Record<string, number>;
  truncated?: boolean;
  dropped_symbols?: number;
  dropped_files?: number;
}

export interface ImpactEdgeView {
  src: string;
  dst: string;
  edge_type: string;
  depth: number;
  source: string;
}
