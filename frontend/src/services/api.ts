// Cliente HTTP extremamente simples para falar com o backend local.
import type {
  ConnectPayload,
  DemoDatasetInfo,
  DiagnosticIssue,
  GeneratedReport,
  RefreshPayload,
  ReportPayload,
  SessionBundle,
} from "../types/api";

export const apiBaseUrl =
  import.meta.env.VITE_API_BASE_URL ?? (import.meta.env.DEV ? "http://127.0.0.1:8000" : "");

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  // Sempre trabalhamos com JSON entre frontend e backend neste MVP.
  const headers = new Headers(init?.headers);
  headers.set("Content-Type", "application/json");

  const response = await fetch(`${apiBaseUrl}${path}`, {
    ...init,
    headers,
  });

  // Em erro, tentamos reaproveitar a mensagem padronizada do backend.
  if (!response.ok) {
    let message = `Falha na requisicao (${response.status})`;
    try {
      const data = (await response.json()) as { detail?: string };
      if (data.detail) {
        message = data.detail;
      }
    } catch {
      message = response.statusText || message;
    }
    throw new Error(message);
  }

  return (await response.json()) as T;
}

export const api = {
  // Catalogo dos datasets demo.
  listDatasets() {
    return requestJson<DemoDatasetInfo[]>("/api/sessions/datasets");
  },
  // Abertura de uma nova sessao.
  createSession(payload: ConnectPayload) {
    return requestJson<SessionBundle>("/api/sessions", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  // Leitura da sessao persistida.
  getSession(sessionId: string) {
    return requestJson<SessionBundle>(`/api/sessions/${sessionId}`);
  },
  // Refresh de snapshot atual.
  refreshSession(sessionId: string, payload: RefreshPayload) {
    return requestJson<SessionBundle>(`/api/sessions/${sessionId}/refresh`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  // Leitura de um diagnostico especifico.
  getDiagnostic(sessionId: string, issueId: string) {
    return requestJson<DiagnosticIssue>(`/api/sessions/${sessionId}/diagnostics/${issueId}`);
  },
  // Geracao de relatorios locais.
  generateReport(sessionId: string, payload: ReportPayload) {
    return requestJson<GeneratedReport>(`/api/sessions/${sessionId}/reports`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
};
