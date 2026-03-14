// Badge visual de severidade para reutilizacao nos cards de diagnostico.
import type { Severity } from "../types/api";

export function SeverityBadge({ severity }: { severity: Severity }) {
  return <span className={`severity-badge severity-${severity}`}>{severity}</span>;
}
