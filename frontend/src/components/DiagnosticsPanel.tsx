// Lista de diagnosticos e painel lateral de detalhes.
import type { DiagnosticIssue } from "../types/api";
import { SeverityBadge } from "./SeverityBadge";

interface DiagnosticsPanelProps {
  diagnostics: DiagnosticIssue[];
  selectedIssue: DiagnosticIssue | null;
  onSelectIssue: (issue: DiagnosticIssue) => void;
}

export function DiagnosticsPanel({ diagnostics, selectedIssue, onSelectIssue }: DiagnosticsPanelProps) {
  return (
    <section className="split-panel">
      <div className="panel">
        <div className="panel-header">
          <div>
            <p className="panel-kicker">Diagnosticos</p>
            <h2>Lista de problemas detectados</h2>
          </div>
        </div>
        {/* A lista permite navegar rapidamente entre problemas encontrados. */}
        <div className="diagnostic-list">
          {diagnostics.map((issue) => (
            <button
              className={selectedIssue?.issue_id === issue.issue_id ? "diagnostic-card selected" : "diagnostic-card"}
              key={issue.issue_id}
              onClick={() => onSelectIssue(issue)}
              type="button"
            >
              <div className="diagnostic-title-row">
                <strong>{issue.title}</strong>
                <SeverityBadge severity={issue.severity} />
              </div>
              <span>{issue.simple_explanation}</span>
            </button>
          ))}
        </div>
      </div>

      <div className="panel">
        <div className="panel-header">
          <div>
            <p className="panel-kicker">Detalhe</p>
            <h2>{selectedIssue?.title ?? "Selecione um diagnostico"}</h2>
          </div>
        </div>
        {/* O painel de detalhe expande o diagnostico atualmente selecionado. */}
        {selectedIssue ? (
          <div className="stack">
            <p>{selectedIssue.technical_explanation}</p>
            <article>
              <h3>Explicacao simples</h3>
              <p>{selectedIssue.simple_explanation}</p>
            </article>
            <article>
              <h3>Impacto provavel</h3>
              <p>{selectedIssue.probable_impact}</p>
            </article>
            <article>
              <h3>Evidencias</h3>
              <ul className="compact-list">
                {selectedIssue.evidence.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </article>
            <article>
              <h3>Passos sugeridos</h3>
              <ul className="compact-list">
                {selectedIssue.suggested_steps.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </article>
          </div>
        ) : (
          <p>Nenhum diagnostico selecionado.</p>
        )}
      </div>
    </section>
  );
}
