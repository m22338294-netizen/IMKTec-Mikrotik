// Tipos compartilhados entre componentes do frontend.
// Eles espelham os contratos HTTP do backend para reduzir divergencia entre as camadas.
export type ConnectionMode = "demo" | "device";
export type Severity = "info" | "low" | "medium" | "high" | "critical";

// Metadados de datasets demo usados na tela de conexao.
export interface DemoDatasetInfo {
  name: string;
  label: string;
  description: string;
  recommended_for?: string | null;
}

// Cabecalho de uma sessao de troubleshooting.
export interface SessionRecord {
  session_id: string;
  mode: ConnectionMode;
  device_label: string;
  host?: string | null;
  username?: string | null;
  dataset_name?: string | null;
  port?: number | null;
  use_ssl: boolean;
  verify_ssl: boolean;
  created_at: string;
  updated_at: string;
  status: string;
  last_error?: string | null;
  latest_snapshot_id?: string | null;
  previous_snapshot_id?: string | null;
  latest_analysis_id?: string | null;
  latest_report_id?: string | null;
}

// Informacoes gerais do equipamento.
export interface SystemInfo {
  identity: string;
  board_name?: string | null;
  model?: string | null;
  serial_number?: string | null;
  version?: string | null;
  uptime?: string | null;
  architecture_name?: string | null;
  cpu_load?: number | null;
  free_memory?: number | null;
  total_memory?: number | null;
  platform?: string | null;
}

// Recorte simplificado do snapshot necessario no frontend atual.
export interface DeviceSnapshot {
  snapshot_id: string;
  captured_at: string;
  source_mode: ConnectionMode;
  source_name?: string | null;
  system: SystemInfo;
  notes: string[];
}

// Diagnostico individual exibido na tela de analise.
export interface DiagnosticIssue {
  issue_id: string;
  code: string;
  title: string;
  severity: Severity;
  technical_explanation: string;
  simple_explanation: string;
  probable_impact: string;
  suggested_steps: string[];
  evidence: string[];
  affected_items: string[];
}

// Contadores por severidade.
export interface AnalysisStats {
  total: number;
  critical: number;
  high: number;
  medium: number;
  low: number;
  info: number;
}

// Resultado completo da analise atual.
export interface AnalysisResult {
  analysis_id: string;
  generated_at: string;
  diagnostics: DiagnosticIssue[];
  human_summary: string[];
  functional_assessment: string[];
  positive_observations: string[];
  stats: AnalysisStats;
}

// Mudanca unitara retornada pela comparacao antes/depois.
export interface SnapshotChange {
  category: string;
  item_key: string;
  change_type: string;
  description: string;
  probable_impact: string;
  risk: "info" | "low" | "medium" | "high";
}

// Resultado da comparacao entre snapshots.
export interface ComparisonResult {
  comparison_id: string;
  generated_at: string;
  base_snapshot_id: string;
  target_snapshot_id: string;
  changes: SnapshotChange[];
  summary: string[];
}

// Arquivo fisico gerado no relatorio.
export interface ReportFile {
  format: string;
  path: string;
  public_url?: string | null;
}

// Conjunto de arquivos de relatorio.
export interface GeneratedReport {
  report_id: string;
  session_id: string;
  created_at: string;
  files: ReportFile[];
  preview_markdown?: string | null;
}

// Objeto agregado devolvido pelo backend para renderizar a interface.
export interface SessionBundle {
  session: SessionRecord;
  snapshot?: DeviceSnapshot | null;
  analysis?: AnalysisResult | null;
  comparison?: ComparisonResult | null;
  latest_report?: GeneratedReport | null;
}

// Payload da abertura de sessao.
export interface ConnectPayload {
  mode: ConnectionMode;
  host?: string;
  username?: string;
  password?: string;
  port?: number;
  use_ssl: boolean;
  verify_ssl: boolean;
  demo_dataset?: string;
}

// Payload de refresh da sessao.
export interface RefreshPayload {
  demo_dataset?: string;
}

// Payload da geracao de relatorio.
export interface ReportPayload {
  formats: string[];
  actions_applied: string[];
}
