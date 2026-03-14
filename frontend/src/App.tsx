// App principal do frontend.
// Ele conecta o estado central do hook com as tres telas do MVP.
import companyLogo from "./assets/imktec-logo.svg";
import { useAssistant } from "./hooks/useAssistant";
import { AnalysisPage } from "./pages/AnalysisPage";
import { ConnectionPage } from "./pages/ConnectionPage";
import { ReportPage } from "./pages/ReportPage";

function App() {
  // O hook centraliza o estado da sessao, diagnosticos, relatorio e navegacao.
  const assistant = useAssistant();
  const { bundle, activeView, setActiveView } = assistant;
  const currentContext = bundle
    ? `${bundle.session.device_label} - ${bundle.session.mode === "demo" ? bundle.session.dataset_name ?? "demo" : bundle.session.host ?? "device"}`
    : "Fluxo 100% local e offline";

  return (
    <div className="app-shell">
      {/* Bloco de marca centralizado para reforcar a identidade visual da empresa. */}
      <section className="brand-banner" aria-label="Identidade visual da empresa">
        <div className="brand-frame">
          <img alt="Logo da empresa IMKTEC" className="brand-logo" src={companyLogo} />
        </div>
      </section>

      <header className="hero">
        <div>
          <p className="eyebrow">MikroTik Troubleshooting Assistant</p>
          <h1>Diagnostico tecnico explicavel para ambientes MikroTik</h1>
          <p className="hero-copy">
            Leitura local, diagnostico automatizado, traducao para linguagem humana, backup e relatorio sem depender de cloud.
          </p>
        </div>

        <div className="hero-status">
          <span className="status-label">Contexto atual</span>
          <strong>{currentContext}</strong>
          <span className="status-subtitle">Backend FastAPI local - Frontend React local - Dados e relatorios locais</span>
        </div>
      </header>

      {/* Navegacao simples do MVP.
          Mantemos tudo em uma unica SPA para o tecnico alternar rapidamente entre telas. */}
      <nav className="main-nav">
        <button
          className={activeView === "connection" ? "nav-pill active" : "nav-pill"}
          onClick={() => setActiveView("connection")}
          type="button"
        >
          Conexao
        </button>
        <button
          className={activeView === "analysis" ? "nav-pill active" : "nav-pill"}
          disabled={!bundle}
          onClick={() => setActiveView("analysis")}
          type="button"
        >
          Diagnosticos
        </button>
        <button
          className={activeView === "report" ? "nav-pill active" : "nav-pill"}
          disabled={!bundle}
          onClick={() => setActiveView("report")}
          type="button"
        >
          Relatorio
        </button>
      </nav>

      <main className="page-container">
        {/* Tela inicial: abre sessao demo ou real. */}
        {activeView === "connection" && (
          <ConnectionPage
            datasets={assistant.datasets}
            error={assistant.error}
            loading={assistant.loading}
            onConnect={assistant.connect}
          />
        )}

        {/* Tela principal de diagnostico e comparacao. */}
        {activeView === "analysis" && bundle && (
          <AnalysisPage
            bundle={bundle}
            datasets={assistant.datasets}
            error={assistant.error}
            loading={assistant.loading}
            onGenerateReportPage={() => setActiveView("report")}
            onRefresh={assistant.refresh}
            onSelectIssue={assistant.pickIssue}
            selectedIssue={assistant.selectedIssue}
          />
        )}

        {/* Tela de fechamento e geracao de relatorio local. */}
        {activeView === "report" && bundle && (
          <ReportPage
            bundle={bundle}
            error={assistant.error}
            loading={assistant.loading}
            onBackToAnalysis={() => setActiveView("analysis")}
            onGenerateReport={assistant.generateReport}
            report={assistant.report}
          />
        )}
      </main>
    </div>
  );
}

export default App;
