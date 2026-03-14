"""Renderizacao dos relatorios finais em multiplos formatos.

O renderizador transforma um mesmo conjunto de dados em JSON, Markdown e HTML,
sempre sem depender de servicos externos.
"""

from __future__ import annotations

from html import escape
from json import dumps

from backend.app.models.domain import AnalysisResult, ComparisonResult, DeviceSnapshot, SessionRecord


class ReportRenderer:
    """Converte sessoes analisadas em formatos de relatorio prontos para uso."""

    def render_markdown(
        self,
        session: SessionRecord,
        snapshot: DeviceSnapshot,
        analysis: AnalysisResult,
        comparison: ComparisonResult | None,
        actions_applied: list[str],
    ) -> str:
        """Gera uma versao Markdown amigavel para anexos e historico tecnico."""
        lines: list[str] = [
            f"# Relatorio Tecnico - {session.device_label}",
            "",
            f"- Sessao: `{session.session_id}`",
            f"- Modo: `{session.mode.value}`",
            f"- Data: `{analysis.generated_at.isoformat()}`",
            f"- Origem: `{snapshot.source_name or session.host or 'local'}`",
            "",
            "## Resumo humano",
            "",
        ]
        # O resumo humano vem primeiro para acelerar a leitura do tecnico.
        lines.extend(f"- {item}" for item in analysis.human_summary)
        lines.extend(["", "## Avaliacao funcional", ""])
        lines.extend(f"- {item}" for item in analysis.functional_assessment)
        lines.extend(["", "## Problemas encontrados", ""])
        if not analysis.diagnostics:
            lines.append("- Nenhum problema critico encontrado no snapshot.")
        # Em seguida detalhamos cada problema com evidencias e proximos passos.
        for issue in analysis.diagnostics:
            lines.extend(
                [
                    f"### {issue.title} [{issue.severity.value}]",
                    "",
                    f"- Codigo: `{issue.code}`",
                    f"- Explicacao tecnica: {issue.technical_explanation}",
                    f"- Explicacao simples: {issue.simple_explanation}",
                    f"- Impacto: {issue.probable_impact}",
                    "- Evidencias:",
                ]
            )
            lines.extend(f"  - {item}" for item in issue.evidence)
            lines.append("- Passos sugeridos:")
            lines.extend(f"  - {item}" for item in issue.suggested_steps)
            lines.append("")

        lines.extend(["## Acoes aplicadas", ""])
        if actions_applied:
            lines.extend(f"- {item}" for item in actions_applied)
        else:
            lines.append("- Nenhuma alteracao aplicada pelo MVP.")

        if comparison:
            lines.extend(["", "## Comparacao antes/depois", ""])
            if comparison.changes:
                for change in comparison.changes:
                    lines.append(
                        f"- [{change.risk.value}] {change.category}: {change.description} Impacto: {change.probable_impact}"
                    )
            else:
                lines.append("- Nenhuma mudanca detectada entre os snapshots comparados.")

        return "\n".join(lines)

    def render_html(
        self,
        session: SessionRecord,
        snapshot: DeviceSnapshot,
        analysis: AnalysisResult,
        comparison: ComparisonResult | None,
        actions_applied: list[str],
    ) -> str:
        """Gera uma versao HTML simples para abertura local em navegador."""
        issue_cards = []
        # Cada diagnostico vira um card para facilitar leitura visual no navegador.
        for issue in analysis.diagnostics:
            evidence = "".join(f"<li>{escape(item)}</li>" for item in issue.evidence)
            steps = "".join(f"<li>{escape(item)}</li>" for item in issue.suggested_steps)
            issue_cards.append(
                f"""
                <article class="card">
                  <h3>{escape(issue.title)} <span class="severity">{escape(issue.severity.value)}</span></h3>
                  <p><strong>Tecnico:</strong> {escape(issue.technical_explanation)}</p>
                  <p><strong>Simples:</strong> {escape(issue.simple_explanation)}</p>
                  <p><strong>Impacto:</strong> {escape(issue.probable_impact)}</p>
                  <h4>Evidencias</h4>
                  <ul>{evidence}</ul>
                  <h4>Passos sugeridos</h4>
                  <ul>{steps}</ul>
                </article>
                """
            )

        comparison_block = "<p>Nenhuma comparacao disponivel.</p>"
        if comparison:
            if comparison.changes:
                items = "".join(
                    f"<li><strong>{escape(change.category)}</strong>: {escape(change.description)} ({escape(change.risk.value)})</li>"
                    for change in comparison.changes
                )
                comparison_block = f"<ul>{items}</ul>"
            else:
                comparison_block = "<p>Nenhuma mudanca detectada entre os snapshots.</p>"

        actions_block = "".join(f"<li>{escape(item)}</li>" for item in actions_applied) or "<li>Nenhuma alteracao aplicada.</li>"
        summary_block = "".join(f"<li>{escape(item)}</li>" for item in analysis.human_summary)

        return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <title>Relatorio - {escape(session.device_label)}</title>
  <style>
    body {{ font-family: 'Bahnschrift', 'Segoe UI', sans-serif; margin: 2rem; color: #13324d; background: linear-gradient(180deg, #0a436e, #0d5f96); }}
    h1, h2, h3 {{ color: #0b5f97; }}
    .grid {{ display: grid; gap: 1rem; }}
    .card {{ background: rgba(255, 255, 255, 0.96); border: 1px solid rgba(190, 227, 246, 0.24); border-radius: 18px; padding: 1rem 1.2rem; box-shadow: 0 16px 40px rgba(0, 25, 42, 0.18); }}
    .severity {{ background: #dff2fb; color: #0b5f97; border-radius: 999px; font-size: 0.8rem; padding: 0.15rem 0.6rem; }}
    .meta {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 0.8rem; }}
    .hero {{ margin-bottom: 1rem; background: linear-gradient(135deg, rgba(7, 63, 101, 0.98), rgba(11, 95, 151, 0.96)); color: #f4fcff; }}
    .hero h1 {{ color: #ffffff; }}
    .hero p {{ color: rgba(236, 249, 255, 0.86); }}
  </style>
</head>
<body>
  <section class="card hero">
    <h1>Relatorio Tecnico - {escape(session.device_label)}</h1>
    <p>Diagnostico local com identidade visual alinhada a empresa e sem dependencia de servicos externos.</p>
  </section>
  <section class="card meta">
    <div><strong>Sessao:</strong> {escape(session.session_id)}</div>
    <div><strong>Modo:</strong> {escape(session.mode.value)}</div>
    <div><strong>Data:</strong> {escape(analysis.generated_at.isoformat())}</div>
    <div><strong>Origem:</strong> {escape(snapshot.source_name or session.host or 'local')}</div>
  </section>
  <section class="card">
    <h2>Resumo humano</h2>
    <ul>{summary_block}</ul>
  </section>
  <section class="grid">
    {''.join(issue_cards) or '<article class="card"><p>Nenhum problema critico detectado.</p></article>'}
  </section>
  <section class="card">
    <h2>Acoes aplicadas</h2>
    <ul>{actions_block}</ul>
  </section>
  <section class="card">
    <h2>Comparacao antes/depois</h2>
    {comparison_block}
  </section>
</body>
</html>
"""

    def render_json(
        self,
        session: SessionRecord,
        snapshot: DeviceSnapshot,
        analysis: AnalysisResult,
        comparison: ComparisonResult | None,
        actions_applied: list[str],
    ) -> str:
        """Gera uma serializacao JSON completa, util para integracoes futuras."""
        document = {
            "session": session.model_dump(mode="json"),
            "snapshot": snapshot.model_dump(mode="json"),
            "analysis": analysis.model_dump(mode="json"),
            "comparison": comparison.model_dump(mode="json") if comparison else None,
            "actions_applied": actions_applied,
        }
        return dumps(document, ensure_ascii=False, indent=2)
