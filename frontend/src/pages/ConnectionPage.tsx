// Tela inicial da aplicacao.
import { ConnectionForm } from "../components/ConnectionForm";
import type { ConnectPayload, DemoDatasetInfo } from "../types/api";

interface ConnectionPageProps {
  datasets: DemoDatasetInfo[];
  error: string | null;
  loading: boolean;
  onConnect: (payload: ConnectPayload) => Promise<void> | void;
}

export function ConnectionPage({ datasets, error, loading, onConnect }: ConnectionPageProps) {
  return (
    <section className="page-grid">
      <article className="panel stack">
        <div className="panel-header">
          <div>
            <p className="panel-kicker">Entrada</p>
            <h2>Conectar ou iniciar em modo demo</h2>
          </div>
        </div>
        <ConnectionForm datasets={datasets} loading={loading} onSubmit={onConnect} />
        {error ? <div className="error-banner">{error}</div> : null}
      </article>

      {/* A coluna lateral contextualiza o produto e os datasets disponiveis. */}
      <aside className="stack">
        <article className="panel">
          <h3>Garantias do MVP</h3>
          <ul className="compact-list">
            <li>Execucao 100% local, sem cloud obrigatoria.</li>
            <li>Credenciais do MikroTik nao sao gravadas em disco.</li>
            <li>Backups, snapshots e relatorios ficam na maquina do tecnico.</li>
          </ul>
        </article>
        <article className="panel">
          <h3>Datasets demo</h3>
          <div className="dataset-list">
            {datasets.map((dataset) => (
              <article className="dataset-card" key={dataset.name}>
                <strong>{dataset.label}</strong>
                <p>{dataset.description}</p>
                <small>{dataset.recommended_for}</small>
              </article>
            ))}
          </div>
        </article>
      </aside>
    </section>
  );
}
