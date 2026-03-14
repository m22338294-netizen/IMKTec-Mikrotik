// Painel de resumo da analise atual.
import type { AnalysisResult, DeviceSnapshot, SessionRecord } from "../types/api";

interface SummaryPanelProps {
  analysis: AnalysisResult;
  session: SessionRecord;
  snapshot: DeviceSnapshot;
}

export function SummaryPanel({ analysis, session, snapshot }: SummaryPanelProps) {
  return (
    <section className="panel stack">
      <div className="panel-header">
        <div>
          <p className="panel-kicker">Leitura atual</p>
          <h2>{session.device_label}</h2>
        </div>
        <div className="snapshot-meta">
          <span>{snapshot.system.model ?? "Modelo nao informado"}</span>
          <span>{snapshot.system.version ?? "Versao nao informada"}</span>
          <span>{new Date(analysis.generated_at).toLocaleString("pt-BR")}</span>
        </div>
      </div>

      {/* Bloco de leitura rapida para o tecnico entender a gravidade do caso. */}
      <div className="stat-grid">
        <article className="stat-card">
          <strong>{analysis.stats.total}</strong>
          <span>Diagnosticos</span>
        </article>
        <article className="stat-card">
          <strong>{analysis.stats.high + analysis.stats.critical}</strong>
          <span>Alta prioridade</span>
        </article>
        <article className="stat-card">
          <strong>{analysis.stats.medium}</strong>
          <span>Media prioridade</span>
        </article>
        <article className="stat-card">
          <strong>{analysis.positive_observations.length}</strong>
          <span>Sinais positivos</span>
        </article>
      </div>

      {/* O resumo textual usa a linguagem produzida pelo motor de diagnostico. */}
      <div className="summary-grid">
        <article>
          <h3>Resumo humano</h3>
          <ul className="compact-list">
            {analysis.human_summary.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </article>
        <article>
          <h3>Avaliacao funcional</h3>
          <ul className="compact-list">
            {analysis.functional_assessment.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </article>
        <article>
          <h3>Sinais positivos</h3>
          <ul className="compact-list">
            {analysis.positive_observations.length > 0 ? (
              analysis.positive_observations.map((item) => <li key={item}>{item}</li>)
            ) : (
              <li>Nenhuma observacao positiva destacada neste snapshot.</li>
            )}
          </ul>
        </article>
      </div>
    </section>
  );
}
