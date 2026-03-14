// Bootstrap minimo da aplicacao React.
// Este arquivo apenas monta o componente raiz e importa os estilos globais.
import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./styles.css";

// StrictMode ajuda a detectar efeitos colaterais e padroes inseguros durante o desenvolvimento.
ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
