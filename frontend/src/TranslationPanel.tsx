import React, { useCallback, useEffect, useState } from "react";

const API = "/extensions/leena-narang/content-translation";
const LOCALE = "fr";

type ContentType = "dashboard_title" | "chart_title";
type Item = { id: number; title: string };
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

async function listAssets(
  endpoint: string,
  titleField: string
): Promise<Item[]> {
  // Superset caps a page at 100 rows, so keep fetching until we have them all.
  const pageSize = 100;
  const items: Item[] = [];
  for (let page = 0; ; page += 1) {
    const q = encodeURIComponent(
      `(columns:!(id,${titleField}),order_column:${titleField},order_direction:asc,page:${page},page_size:${pageSize})`
    );
    // eslint-disable-next-line no-await-in-loop
    const res = await fetch(`/api/v1/${endpoint}/?q=${q}`, {
      credentials: "same-origin",
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    // eslint-disable-next-line no-await-in-loop
    const data = await res.json();
    const rows: Record<string, unknown>[] = data.result;
    items.push(
      ...rows.map((r) => ({
        id: r.id as number,
        title: (r[titleField] as string) ?? "",
      }))
    );
    if (rows.length === 0 || items.length >= data.count) break;
  }
  return items;
}

const cell: React.CSSProperties = {
  padding: "6px 10px",
  borderBottom: "1px solid #ddd",
  textAlign: "left",
  verticalAlign: "top",
};

type SectionProps = {
  heading: string;
  originalLabel: string;
  contentType: ContentType;
  loadItems: () => Promise<Item[]>;
};

function TranslationSection({
  heading,
  originalLabel,
  contentType,
  loadItems,
}: SectionProps) {
  const [items, setItems] = useState<Item[]>([]);
  const [rows, setRows] = useState<Record<number, RowState>>({});
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    loadItems()
      .then(setItems)
      .catch((e) => setLoadError(String(e)));
  }, [loadItems]);

  const translateOne = useCallback(
    async (id: number) => {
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
            content_type: contentType,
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
    },
    [contentType]
  );

  const translateAll = async () => {
    for (const item of items) {
      // One at a time: the first call loads the translation model.
      // eslint-disable-next-line no-await-in-loop
      await translateOne(item.id);
    }
  };

  return (
    <section style={{ marginBottom: 32 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <strong>{heading}</strong>
        <button onClick={translateAll} disabled={items.length === 0}>
          Translate all
        </button>
      </div>
      {loadError && (
        <div style={{ paddingTop: 8 }}>Could not load list: {loadError}</div>
      )}
      <table style={{ borderCollapse: "collapse", marginTop: 12, width: "100%" }}>
        <thead>
          <tr>
            <th style={cell}>ID</th>
            <th style={cell}>{originalLabel}</th>
            <th style={cell}>French</th>
            <th style={cell}>Status</th>
            <th style={cell} />
          </tr>
        </thead>
        <tbody>
          {items.map((item) => {
            const row = rows[item.id] || { status: "idle" };
            return (
              <tr key={item.id}>
                <td style={cell}>{item.id}</td>
                <td style={cell}>{item.title}</td>
                <td style={cell}>{row.text ?? ""}</td>
                <td style={cell}>
                  {row.status === "loading" && "Translating..."}
                  {row.status === "done" &&
                    (row.cached ? "From cache" : "Translated now")}
                  {row.status === "error" && `Error: ${row.error}`}
                </td>
                <td style={cell}>
                  <button
                    onClick={() => translateOne(item.id)}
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
    </section>
  );
}

// Defined once, outside the component, so the sections don't reload on render.
const loadDashboards = () => listAssets("dashboard", "dashboard_title");
const loadCharts = () => listAssets("chart", "slice_name");

export default function TranslationPanel() {
  return (
    <div style={{ padding: 16, overflow: "auto", height: "100%" }}>
      <TranslationSection
        heading="Dashboard titles: English to French"
        originalLabel="Original"
        contentType="dashboard_title"
        loadItems={loadDashboards}
      />
      <TranslationSection
        heading="Chart titles: English to French"
        originalLabel="Original"
        contentType="chart_title"
        loadItems={loadCharts}
      />
    </div>
  );
}
