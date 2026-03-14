// Painel de comparacao antes/depois entre snapshots.
import type { ComparisonResult } from "../types/api";

export function ComparisonPanel({ comparison }: { comparison: ComparisonResult | null | undefined }) {
  if (!comparison) {
    return (
      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="panel-kicker">Comparacao</p>
            <h2>Antes e depois</h2>
          </div>
        </div>
        <p>Nenhum snapshot anterior disponivel para comparacao ainda.</p>
      </section>
    );
  }

  return (
    <section className="panel stack">
      <div className="panel-header">
        <div>
          <p className="panel-kicker">Comparacao</p>
          <h2>Antes e depois</h2>
        </div>
      </div>
      <ul className="compact-list">
        {comparison.summary.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
      {/* Cada card representa uma mudanca detectada pelo backend. */}
      <div className="change-list">
        {comparison.changes.map((change) => (
          <article className="change-card" key={`${change.category}-${change.item_key}`}>
            <div className="change-topline">
              <strong>{change.category}</strong>
              <span className={`risk-chip risk-${change.risk}`}>{change.risk}</span>
            </div>
            <p>{change.description}</p>
            <small>{change.probable_impact}</small>
          </article>
        ))}
      </div>
    </section>
  );
}
