import React, { useEffect, useRef, useState } from "react";
import {
  api,
  Button,
  dateLabel,
  Empty,
  ErrorMessage,
  Field,
  formatSearch,
  Icon,
  money,
  PageTitle,
} from "./shared";
import { createRoot } from "react-dom/client";
import { Orders } from "./queue";
import { OrderDialog } from "./orders";
import { Documents, fresh } from "./documents";
import { Schedule, Catalog, Files, Settings } from "./management";
import "./theme.css";
import "./operations.css";
import "./dashboard.css";

function Drafts({ meta, resume, start, run, copy }) {
  const [archive, setArchive] = useState(false);
  const rows = meta.drafts.filter((d) => d.stage !== "done" && d.archived === archive);
  return (
    <>
      <PageTitle title="Rascunhos" summary="O progresso considera os campos obrigatórios de preenchimento.">
        <Button kind="primary" icon="plus" onClick={start}>
          Nova demanda
        </Button>
      </PageTitle>
      <section className="surface">
        <div className="bar">
          <h2>
            {archive ? "Arquivados" : "Em andamento"} · {rows.length}
          </h2>
          <Button onClick={() => setArchive(!archive)}>{archive ? "Ver ativos" : "Ver arquivados"}</Button>
        </div>
        {rows.map((d) => (
          <div className="draft-row" key={d.id}>
            <div className="grow">
              <strong>{d.title}</strong>
              <p>
                {d.course} {d.semester && "· " + d.semester} ·{" "}
                {{ input: "Mensagem", review: "Conferência", complete: "Planejamento" }[d.stage]}{" "}
                {d.module && "· " + d.module}
              </p>
              <small>
                {dateLabel(d.updated_at.slice(0, 10))} às {d.updated_at.slice(11, 16)}{" "}
                {d.order_id ? " · Pedido #" + d.order_id : ""}
              </small>
            </div>
            <div className="draft-progress">
              <small>{d.progress}% dos dados</small>
              <progress aria-label={"Dados de " + d.title} value={d.progress} max="100" />
            </div>
            <div className="actions">
              <Button onClick={() => copy(d.id)}>Duplicar</Button>
              <Button
                onClick={() =>
                  run(
                    "draft-action",
                    { id: d.id, action: archive ? "restore" : "archive" },
                    archive ? "Restaurado" : "Arquivado",
                  )
                }
              >
                {archive ? "Restaurar" : "Arquivar"}
              </Button>
              {archive ? (
                <Button
                  kind="danger"
                  onClick={() => {
                    if (window.confirm("Excluir definitivamente o rascunho de " + d.title + "?"))
                      run("draft-action", { id: d.id, action: "delete" }, "Excluído");
                  }}
                >
                  Excluir
                </Button>
              ) : (
                <Button kind="primary" onClick={() => resume(d.id)}>
                  Abrir
                </Button>
              )}
            </div>
          </div>
        ))}
        {!rows.length && (
          <Empty
            title="Nenhum rascunho nesta lista"
            content="Os documentos finalizados ficam no Histórico."
            icon="drafts"
          />
        )}
      </section>
    </>
  );
}

const groups = [
  [
    "Principal",
    ["home", "Visão geral", "home"],
    ["orders", "Pedidos", "tray"],
    ["calendar", "Calendário", "orders"],
  ],
  [
    "Produção",
    ["documents", "Documentos", "brand"],
    ["drafts", "Rascunhos", "drafts"],
    ["history", "Histórico", "history"],
  ],
  [
    "Cadastros",
    ["student", "Alunos", "user"],
    ["company", "Empresas", "company"],
    ["activity", "Atividades", "library"],
  ],
  ["Gestão", ["finance", "Financeiro", "cash"], ["settings", "Configurações", "settings"]],
];

function App() {
  const [meta, setMeta] = useState(null);
  const [page, setPage] = useState("home");
  const [compact, setCompact] = useState(false);
  const [filter, setFilter] = useState("all");
  const [dialog, setDialog] = useState(null);
  const [draft, setDraft] = useState(null);
  const [documentKey, setDocumentKey] = useState(0);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const timer = useRef(null);
  const guard = useRef(null);
  async function navigate(id) {
    try {
      await guard.current?.();
      setPage(id);
      setFilter("all");
      setError("");
      return true;
    } catch (err) {
      setError(err.message);
      window.scrollTo(0, 0);
    }
  }

  async function reload() {
    const data = await api("workspace");
    setMeta(data);
    setDraft((previous) => previous || fresh(data));
  }

  useEffect(() => {
    const refresh = () => reload().catch((err) => setError(err.message));
    refresh();
    const interval = setInterval(refresh, 60000);
    return () => clearInterval(interval);
  }, []);
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [page]);

  useEffect(() => {
    async function shortcut(e) {
      if (!meta || dialog || !e.ctrlKey) return;
      if (e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (await navigate("orders"))
          requestAnimationFrame(() => document.querySelector(".search input")?.focus());
      } else if (e.altKey && e.key.toLowerCase() === "n") {
        e.preventDefault();
        if (await navigate("orders")) setDialog({ order: null });
      }
    }
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  }, [meta, dialog]);
  async function run(path, body, message) {
    try {
      setError("");
      await api(path, body);
      if (path === "restore" || (path === "draft-action" && draft?.id === body.id)) setDraft(fresh(meta));
      await reload();
      notify(message);
      return true;
    } catch (err) {
      setError(err.message);
      window.scrollTo(0, 0);
      return false;
    }
  }
  async function copy(id) {
    try {
      const data = await api("drafts/" + id);
      const saved = await api("drafts", { ...data, id: null, order_id: null });
      await reload();
      openDocument(saved);
      notify("Cópia independente criada");
    } catch (err) {
      setError(err.message);
    }
  }

  function notify(text) {
    clearTimeout(timer.current);
    setNotice(text);
    timer.current = setTimeout(() => setNotice(""), 4500);
  }

  function openDocument(data) {
    setDraft(data);
    setDocumentKey((key) => key + 1);
    setPage("documents");
    setDialog(null);
  }

  async function resume(id) {
    try {
      setError("");
      const data = await api("drafts/" + id);
      if (!meta.courses[data.plan.course]) data.plan = fresh(meta).plan;
      openDocument(data);
    } catch (err) {
      setError(err.message);
    }
  }

  function start(order) {
    const existing = order && meta.drafts.find((item) => item.order_id === order.id);
    if (existing?.archived) {
      if (window.confirm("Restaurar o rascunho arquivado deste pedido?"))
        run("draft-action", { id: existing.id, action: "restore" }, "Rascunho restaurado").then((ok) => {
          if (ok) resume(existing.id);
        });
    } else if (existing) resume(existing.id);
    else openDocument(fresh(meta, order));
  }

  async function saved(message) {
    if (dialog?.order?.id === draft?.order_id) setDraft(fresh(meta));
    await reload();
    setDialog(null);
    notify(message);
  }

  const counts = {
    orders: meta?.orders.filter((o) => o.status !== "concluido").length,
    drafts: meta?.drafts.filter((d) => !d.archived && d.stage !== "done").length,
  };
  return (
    <div className={"shell" + (compact ? " compact" : "")}>
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">
            <svg width="32" height="32" viewBox="0 0 32 32" fill="currentColor" aria-hidden="true">
              <path d="M3 12l6-8a4 4 0 0 1 3.2-1.6H31l-6.7 8.4a3.4 3.4 0 0 1-2.7 1.2Z" />
              <path d="M29 20l-6 8a4 4 0 0 1-3.2 1.6H1l6.7-8.4a3.4 3.4 0 0 1 2.7-1.2Z" />
              <path opacity=".65" d="M3 12h14l12 8H15z" />
            </svg>
          </span>
          <span>StageFlow</span>
          <button aria-label="Alternar menu" className="collapse" onClick={() => setCompact(!compact)}>
            <Icon name="panel" size={17} />
          </button>
        </div>
        <nav aria-label="Área de trabalho">
          {groups.map(([section, ...items]) => (
            <React.Fragment key={section}>
              <small>{section}</small>
              {items.map(([id, label, icon]) => (
                <button
                  key={id}
                  title={label}
                  aria-label={label}
                  className={page === id ? "selected" : ""}
                  aria-current={page === id ? "page" : undefined}
                  onClick={() => navigate(id)}
                >
                  <Icon name={icon} size={18} />
                  <span>{label}</span>
                  {counts[id] > 0 && <span className="nav-count">{counts[id]}</span>}
                </button>
              ))}
            </React.Fragment>
          ))}
        </nav>
        <div className="local-indicator">
          <span />
          Dados locais
        </div>
      </aside>
      <div className="workspace">
        <main className="main">
          <ErrorMessage text={error} />
          {!meta && !error && (
            <p role="status" className="notice">
              Abrindo área de trabalho…
            </p>
          )}
          {meta && ["home", "orders"].includes(page) && (
            <Orders
              key={page}
              run={run}
              filter={filter}
              setFilter={setFilter}
              home={page === "home"}
              start={start}
              go={(p, id) => (p === "resume" ? resume(id) : setPage(p))}
              meta={meta}
              create={() => setDialog({ order: null })}
              open={(order) => setDialog({ order })}
            />
          )}
          {meta && page === "documents" && draft && (
            <Documents
              start={start}
              guard={guard}
              key={documentKey}
              meta={meta}
              draft={draft}
              setDraft={setDraft}
              reload={reload}
              notify={notify}
            />
          )}
          {meta && page === "drafts" && (
            <Drafts run={run} copy={copy} meta={meta} resume={resume} start={() => start()} />
          )}
          {meta && ["calendar", "finance"].includes(page) && (
            <Schedule
              run={run}
              key={page}
              meta={meta}
              open={(order) => setDialog({ order })}
              start={start}
              finance={page === "finance"}
            />
          )}
          {meta && ["student", "company", "activity"].includes(page) && (
            <Catalog key={page} type={page} meta={meta} run={run} />
          )}
          {meta && page === "history" && <Files meta={meta} run={run} resume={resume} />}
          {meta && page === "settings" && <Settings meta={meta} run={run} />}
        </main>
      </div>
      {dialog && meta && (
        <OrderDialog
          order={dialog.order}
          meta={meta}
          onClose={() => setDialog(null)}
          onSave={saved}
          onDocuments={start}
        />
      )}
      <div className={"toast " + (notice ? "visible" : "")} role="status">
        {notice && (
          <>
            <Icon name="check" size={18} />
            {notice}
          </>
        )}
      </div>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
