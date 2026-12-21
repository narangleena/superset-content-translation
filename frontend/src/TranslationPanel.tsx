import React, { useCallback, useEffect, useState } from "react";

const API = "/extensions/leena-narang/content-translation";
const LOCALE = "fr";

type Dashboard = { id: number; dashboard_title: string };
type RowState = {
  status: "idle" | "loading" | "done" | "error";
  text?: string;
  cached?: boolean;
  error?: string;
};

async function csrfToken(): Promise<string> {
  const res = await fetch("/api/v1/security/csrf_token/", {
    credentials: "same-origin",
  });
  return (await res.json()).result;
}

const cell: React.CSSProperties = {
  padding: "6px 10px",
  borderBottom: "1px solid #ddd",
  textAlign: "left",
  verticalAlign: "top",
};

export default function TranslationPanel() {
  const [dashboards, setDashboards] = useState<Dashboard[]>([]);
  const [rows, setRows] = useState<Record<number, RowState>>({});
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    const q = encodeURIComponent(
      "(columns:!(id,dashboard_title),order_column:dashboard_title,order_direction:asc,page_size:25)"
    );
    fetch(`/api/v1/dashboard/?q=${q}`, { credentials: "same-origin" })
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((data) => setDashboards(data.result))
      .catch((e) => setLoadError(String(e)));
  }, []);

  const translateOne = useCallback(async (id: number) => {
    setRows((prev) => ({ ...prev, [id]: { status: "loading" } }));
    try {
      const token = await csrfToken();
      const res = await fetch(`${API}/translate`, {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": token,
        },
        body: JSON.stringify({
          content_type: "dashboard_title",
          content_id: id,
          locale: LOCALE,
        }),
      });
      const body = await res.json();
      if (!res.ok) throw new Error(body.message || `HTTP ${res.status}`);
      setRows((prev) => ({
        ...prev,
        [id]: {
          status: "done",
          text: body.result.text,
          cached: body.result.cached,
        },
      }));
    } catch (e) {
      setRows((prev) => ({
        ...prev,
        [id]: { status: "error", error: String(e) },
      }));
    }
  }, []);

  const translateAll = async () => {
    for (const d of dashboards) {
      // One at a time: the first call loads the translation model.
      // eslint-disable-next-line no-await-in-loop
      await translateOne(d.id);
    }
  };

  if (loadError) {
    return <div style={{ padding: 16 }}>Could not load dashboards: {loadError}</div>;
  }

  return (
    <div style={{ padding: 16, overflow: "auto", height: "100%" }}>
      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <strong>Dashboard titles: English to French</strong>
        <button onClick={translateAll} disabled={dashboards.length === 0}>
          Translate all
        </button>
      </div>
      <table style={{ borderCollapse: "collapse", marginTop: 12, width: "100%" }}>
        <thead>
          <tr>
            <th style={cell}>ID</th>
            <th style={cell}>Original</th>
            <th style={cell}>French</th>
            <th style={cell}>Status</th>
            <th style={cell} />
          </tr>
        </thead>
        <tbody>
          {dashboards.map((d) => {
            const row = rows[d.id] || { status: "idle" };
            return (
              <tr key={d.id}>
                <td style={cell}>{d.id}</td>
                <td style={cell}>{d.dashboard_title}</td>
                <td style={cell}>{row.text ?? ""}</td>
                <td style={cell}>
                  {row.status === "loading" && "Translating..."}
                  {row.status === "done" &&
                    (row.cached ? "From cache" : "Translated now")}
                  {row.status === "error" && `Error: ${row.error}`}
                </td>
                <td style={cell}>
                  <button
                    onClick={() => translateOne(d.id)}
                    disabled={row.status === "loading"}
                  >
                    Translate
                  </button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
