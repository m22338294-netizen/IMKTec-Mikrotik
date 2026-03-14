// Formulario de conexao do assistente.
// O mesmo componente atende tanto o modo demo quanto a conexao real com MikroTik.
import { useEffect, useState, type FormEvent } from "react";

import type { ConnectPayload, ConnectionMode, DemoDatasetInfo } from "../types/api";

interface ConnectionFormProps {
  datasets: DemoDatasetInfo[];
  loading: boolean;
  onSubmit: (payload: ConnectPayload) => Promise<void> | void;
}

export function ConnectionForm({ datasets, loading, onSubmit }: ConnectionFormProps) {
  // Campos comuns ao fluxo de conexao.
  const [mode, setMode] = useState<ConnectionMode>("demo");
  const [demoDataset, setDemoDataset] = useState<string>("");
  const [host, setHost] = useState("");
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("");
  const [port, setPort] = useState("8728");
  const [useSsl, setUseSsl] = useState(false);
  const [verifySsl, setVerifySsl] = useState(false);

  useEffect(() => {
    // Quando os datasets chegam da API, escolhemos automaticamente o primeiro.
    if (!demoDataset && datasets.length > 0) {
      setDemoDataset(datasets[0].name);
    }
  }, [datasets, demoDataset]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    // O payload final respeita o contrato HTTP do backend.
    await onSubmit({
      mode,
      demo_dataset: mode === "demo" ? demoDataset : undefined,
      host: mode === "device" ? host : undefined,
      username: mode === "device" ? username : undefined,
      password: mode === "device" ? password : undefined,
      port: mode === "device" ? Number(port) : undefined,
      use_ssl: mode === "device" ? useSsl : false,
      verify_ssl: mode === "device" ? verifySsl : false,
    });
  }

  return (
    <form className="panel form-grid" onSubmit={handleSubmit}>
      <div className="field">
        <label htmlFor="mode">Modo</label>
        <select id="mode" value={mode} onChange={(event) => setMode(event.target.value as ConnectionMode)}>
          <option value="demo">Demo local</option>
          <option value="device">MikroTik real</option>
        </select>
      </div>

      {/* No modo demo o tecnico apenas escolhe um dataset local. */}
      {mode === "demo" ? (
        <div className="field field-span-2">
          <label htmlFor="dataset">Dataset demo</label>
          <select id="dataset" value={demoDataset} onChange={(event) => setDemoDataset(event.target.value)}>
            {datasets.map((dataset) => (
              <option key={dataset.name} value={dataset.name}>
                {dataset.label}
              </option>
            ))}
          </select>
        </div>
      ) : (
        // No modo device exibimos os campos de acesso ao RouterOS API.
        <>
          <div className="field">
            <label htmlFor="host">Host</label>
            <input id="host" placeholder="192.168.88.1" value={host} onChange={(event) => setHost(event.target.value)} />
          </div>
          <div className="field">
            <label htmlFor="username">Usuario</label>
            <input id="username" value={username} onChange={(event) => setUsername(event.target.value)} />
          </div>
          <div className="field">
            <label htmlFor="password">Senha</label>
            <input id="password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} />
          </div>
          <div className="field">
            <label htmlFor="port">Porta da API</label>
            <input id="port" value={port} onChange={(event) => setPort(event.target.value)} />
          </div>
          <label className="checkbox">
            <input checked={useSsl} type="checkbox" onChange={(event) => setUseSsl(event.target.checked)} />
            Usar SSL
          </label>
          <label className="checkbox">
            <input checked={verifySsl} type="checkbox" onChange={(event) => setVerifySsl(event.target.checked)} />
            Validar certificado
          </label>
        </>
      )}

      <div className="field-span-2 form-actions">
        <button className="primary-button" disabled={loading} type="submit">
          {loading ? "Processando..." : mode === "demo" ? "Abrir modo demo" : "Conectar ao MikroTik"}
        </button>
      </div>
    </form>
  );
}
