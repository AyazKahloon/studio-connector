import { useState } from "react";
import { useApp, useHostStyles } from "@modelcontextprotocol/ext-apps/react";
import { readGreeting, type Greeting } from "./greeting";

export function App() {
  const [greeting, setGreeting] = useState<Greeting | null>(null);
  const [busy, setBusy] = useState(false);

  const { app, isConnected, error } = useApp({
    appInfo: { name: "studio-connector", version: "0.1.0" },
    capabilities: {},
    // Register before connect() so the initial tool result isn't missed.
    onAppCreated: (a) => {
      a.ontoolresult = (result) => setGreeting(readGreeting(result));
    },
  });
  useHostStyles(app, app?.getHostContext());

  const host = app?.getHostVersion()?.name ?? "unknown host";
  const theme = app?.getHostContext()?.theme ?? "light";

  async function callAgain() {
    if (!app) return;
    setBusy(true);
    try {
      // Widget -> host -> our server: proves the round trip works in each host.
      const result = await app.callServerTool({ name: "hello", arguments: { name: "again" } });
      setGreeting(readGreeting(result));
    } finally {
      setBusy(false);
    }
  }

  if (error) return <div className="card error">Couldn't connect to the host: {error.message}</div>;

  return (
    <div className="card" data-theme={theme}>
      <div className="eyebrow">Studio Connector · hello widget</div>
      <h1>{greeting?.message ?? (isConnected ? "Waiting for tool result…" : "Connecting…")}</h1>
      <p className="meta">
        Rendered in <b>{host}</b> · theme {theme}
        {greeting?.served_at ? <> · served {new Date(greeting.served_at).toLocaleTimeString()}</> : null}
      </p>
      <button onClick={callAgain} disabled={!isConnected || busy}>
        {busy ? "Calling…" : "Call the server again"}
      </button>
    </div>
  );
}
