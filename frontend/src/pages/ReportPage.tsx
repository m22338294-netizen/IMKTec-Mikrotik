// Tela final de fechamento tecnico do atendimento.
import { ReportPanel } from "../components/ReportPanel";
import type { GeneratedReport, ReportPayload, SessionBundle } from "../types/api";

interface ReportPageProps {
  bundle: SessionBundle;
  error: string | null;
  loading: boolean;
  onBackToAnalysis: () => void;
  onGenerateReport: (payload: ReportPayload) => Promise<void> | void;
  report: GeneratedReport | null;
}

export function ReportPage({
  bundle,
  error,
  loading,
  onBackToAnalysis,
  onGenerateReport,
  report,
}: ReportPageProps) {
  return (
    <div className="stack page-stack">
      <section className="panel toolbar">
        <div>
          <p className="panel-kicker">Fechamento</p>
          <h2>Relatorio tecnico local</h2>
        </div>
        <div className="toolbar-actions">
          <button className="secondary-button" onClick={onBackToAnalysis} type="button">
            Voltar aos diagnosticos
          </button>
        </div>
      </section>
      {error ? <div className="error-banner">{error}</div> : null}
      <ReportPanel bundle={bundle} loading={loading} onGenerateReport={onGenerateReport} report={report} />
    </div>
  );
}
