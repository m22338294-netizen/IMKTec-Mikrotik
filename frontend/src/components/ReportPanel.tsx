// Painel final de geracao e visualizacao de relatorios locais.
import { useState } from "react";

import { apiBaseUrl } from "../services/api";
import type { GeneratedReport, ReportPayload, SessionBundle } from "../types/api";

interface ReportPanelProps {
  bundle: SessionBundle;
  loading: boolean;
  onGenerateReport: (payload: ReportPayload) => Promise<void> | void;
  report: GeneratedReport | null;
}

export function ReportPanel({ bundle, loading, onGenerateReport, report }: ReportPanelProps) {
  // Campo livre para registrar o que foi efetivamente alterado no atendimento.
  const [actionsText, setActionsText] = useState("");

  async function handleGenerate() {
    // Cada linha vira uma acao aplicada no relatorio final.
    const actions_applied = actionsText
      .split("\n")
      .map((item) => item.trim())
      .filter(Boolean);

    await onGenerateReport({
      formats: ["json", "md", "html"],
      actions_applied,
    });
  }

  return (
    <section className="report-grid">
      <article className="panel stack">
        <div className="panel-header">
          <div>
            <p className="panel-kicker">Relatorio</p>
            <h2>Geracao local</h2>
          </div>
        </div>
        <p>
          O relatorio consolida equipamento, diagnosticos, impacto provavel, acoes aplicadas e comparacao de snapshots. Todos os arquivos sao gravados localmente.
        </p>
        <label className="field">
          <span>Acoes aplicadas nesta intervencao</span>
          <textarea
            placeholder={"Exemplo:\nAjustado gateway do DHCP\nCriada regra srcnat mascarade"}
            rows={6}
            value={actionsText}
            onChange={(event) => setActionsText(event.target.value)}
          />
        </label>
        <button className="primary-button" disabled={loading} onClick={handleGenerate} type="button">
          {loading ? "Gerando relatorio..." : "Gerar relatorio local"}
        </button>
      </article>

      <article className="panel stack">
        <div className="panel-header">
          <div>
            <p className="panel-kicker">Saida</p>
            <h2>Arquivos e visualizacao</h2>
          </div>
        </div>
        {report ? (
          <>
            {/* Links diretos para abrir os artefatos gerados pelo backend local. */}
            <div className="report-files">
              {report.files.map((file) => (
                <a
                  className="report-link"
                  href={file.public_url ? new URL(file.public_url, apiBaseUrl).toString() : undefined}
                  key={`${file.format}-${file.path}`}
                  rel="noreferrer"
                  target="_blank"
                >
                  <strong>{file.format.toUpperCase()}</strong>
                  <span>{file.path}</span>
                </a>
              ))}
            </div>
            {/* Preview simples do Markdown para revisao imediata na tela. */}
            <article className="preview-box">
              <h3>Preview Markdown</h3>
              <pre>{report.preview_markdown ?? "Nenhum preview disponivel."}</pre>
            </article>
          </>
        ) : (
          <p>Nenhum relatorio gerado nesta sessao ainda.</p>
        )}

        <div className="session-footnote">
          <strong>Sessao atual:</strong> {bundle.session.session_id}
        </div>
      </article>
    </section>
  );
}
