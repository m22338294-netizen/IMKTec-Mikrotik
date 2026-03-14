// Tela principal de diagnostico e comparacao.
import { useEffect, useState } from "react";

import { ComparisonPanel } from "../components/ComparisonPanel";
import { DiagnosticsPanel } from "../components/DiagnosticsPanel";
import { SummaryPanel } from "../components/SummaryPanel";
import type {
  DemoDatasetInfo,
  DiagnosticIssue,
  RefreshPayload,
  SessionBundle,
} from "../types/api";

interface AnalysisPageProps {
  bundle: SessionBundle;
  datasets: DemoDatasetInfo[];
  error: string | null;
  loading: boolean;
  onGenerateReportPage: () => void;
  onRefresh: (payload: RefreshPayload) => Promise<void> | void;
  onSelectIssue: (issue: DiagnosticIssue) => void;
  selectedIssue: DiagnosticIssue | null;
}

export function AnalysisPage({
  bundle,
  datasets,
  error,
  loading,
  onGenerateReportPage,
  onRefresh,
  onSelectIssue,
  selectedIssue,
}: AnalysisPageProps) {
  // No modo demo o tecnico pode trocar o dataset para simular mudancas.
  const [nextDataset, setNextDataset] = useState(bundle.session.dataset_name ?? datasets[0]?.name ?? "");

  useEffect(() => {
    // Mantem o seletor sincronizado com a sessao atual.
    setNextDataset(bundle.session.dataset_name ?? datasets[0]?.name ?? "");
  }, [bundle.session.dataset_name, datasets]);

  if (!bundle.analysis || !bundle.snapshot) {
    return <section className="panel">Nenhuma analise disponivel.</section>;
  }

  return (
    <div className="stack page-stack">
      <section className="panel toolbar">
        <div>
          <p className="panel-kicker">Operacao</p>
          <h2>Releitura e simulacao</h2>
        </div>
        <div className="toolbar-actions">
          {bundle.session.mode === "demo" ? (
            <>
              <select value={nextDataset} onChange={(event) => setNextDataset(event.target.value)}>
                {datasets.map((dataset) => (
                  <option key={dataset.name} value={dataset.name}>
                    {dataset.label}
                  </option>
                ))}
              </select>
              <button className="secondary-button" disabled={loading} onClick={() => onRefresh({ demo_dataset: nextDataset })} type="button">
                {loading ? "Atualizando..." : "Simular novo snapshot"}
              </button>
            </>
          ) : (
            <button className="secondary-button" disabled={loading} onClick={() => onRefresh({})} type="button">
              {loading ? "Atualizando..." : "Atualizar leitura do MikroTik"}
            </button>
          )}
          <button className="primary-button" onClick={onGenerateReportPage} type="button">
            Ir para relatorio
          </button>
        </div>
      </section>

      {error ? <div className="error-banner">{error}</div> : null}

      <SummaryPanel analysis={bundle.analysis} session={bundle.session} snapshot={bundle.snapshot} />
      <DiagnosticsPanel diagnostics={bundle.analysis.diagnostics} onSelectIssue={onSelectIssue} selectedIssue={selectedIssue} />
      <ComparisonPanel comparison={bundle.comparison} />
    </div>
  );
}
