// Hook central do frontend.
// Aqui fica a orquestracao do fluxo do assistente: datasets, conexao, refresh e relatorio.
import { useEffect, useState } from "react";

import { api } from "../services/api";
import type {
  ConnectPayload,
  DemoDatasetInfo,
  DiagnosticIssue,
  GeneratedReport,
  RefreshPayload,
  ReportPayload,
  SessionBundle,
} from "../types/api";

export type AssistantView = "connection" | "analysis" | "report";

export function useAssistant() {
  // Catalogo de datasets demo disponiveis para demonstracao offline.
  const [datasets, setDatasets] = useState<DemoDatasetInfo[]>([]);
  // Bundle completo da sessao retornado pelo backend.
  const [bundle, setBundle] = useState<SessionBundle | null>(null);
  // Diagnostico selecionado para a coluna de detalhes.
  const [selectedIssue, setSelectedIssue] = useState<DiagnosticIssue | null>(null);
  // Ultimo relatorio gerado na sessao atual.
  const [report, setReport] = useState<GeneratedReport | null>(null);
  // Controle de navegacao local entre as tres telas do MVP.
  const [activeView, setActiveView] = useState<AssistantView>("connection");
  // Estados genericos de UX.
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let ignore = false;

    async function loadDatasets() {
      try {
        const nextDatasets = await api.listDatasets();
        if (!ignore) {
          setDatasets(nextDatasets);
        }
      } catch (nextError) {
        if (!ignore) {
          setError(nextError instanceof Error ? nextError.message : "Falha ao carregar os datasets demo.");
        }
      }
    }

    // O frontend tenta carregar o catalogo demo assim que sobe.
    void loadDatasets();
    return () => {
      // Evita setState depois que o componente desmontar.
      ignore = true;
    };
  }, []);

  async function connect(payload: ConnectPayload) {
    // Abre sessao nova e encaminha o usuario direto para a analise.
    setLoading(true);
    setError(null);
    try {
      const nextBundle = await api.createSession(payload);
      applyBundle(nextBundle);
      setActiveView("analysis");
    } catch (nextError) {
      setError(nextError instanceof Error ? nextError.message : "Falha ao conectar.");
    } finally {
      setLoading(false);
    }
  }

  async function refresh(payload: RefreshPayload) {
    // Rele a sessao atual; no modo demo isso tambem pode trocar o dataset base.
    if (!bundle) {
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const nextBundle = await api.refreshSession(bundle.session.session_id, payload);
      applyBundle(nextBundle);
      setActiveView("analysis");
    } catch (nextError) {
      setError(nextError instanceof Error ? nextError.message : "Falha ao atualizar o snapshot.");
    } finally {
      setLoading(false);
    }
  }

  async function generateReport(payload: ReportPayload) {
    // Gera os artefatos locais de relatorio e navega para a tela final.
    if (!bundle) {
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const nextReport = await api.generateReport(bundle.session.session_id, payload);
      setReport(nextReport);
      setBundle((current) => (current ? { ...current, latest_report: nextReport } : current));
      setActiveView("report");
    } catch (nextError) {
      setError(nextError instanceof Error ? nextError.message : "Falha ao gerar relatorio.");
    } finally {
      setLoading(false);
    }
  }

  function applyBundle(nextBundle: SessionBundle) {
    // Atualiza os estados derivados sempre a partir do bundle completo.
    setBundle(nextBundle);
    setReport(nextBundle.latest_report ?? null);
    const firstIssue = nextBundle.analysis?.diagnostics[0] ?? null;
    setSelectedIssue(firstIssue);
  }

  function pickIssue(issue: DiagnosticIssue) {
    // Troca o diagnostico ativo na coluna de detalhes.
    setSelectedIssue(issue);
  }

  return {
    datasets,
    bundle,
    selectedIssue,
    report,
    activeView,
    loading,
    error,
    connect,
    refresh,
    generateReport,
    pickIssue,
    setActiveView,
  };
}
