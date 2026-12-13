import React, { useEffect, useRef, useState } from "react";
import { api, Button, dateLabel, Empty, ErrorMessage, Field, formatSearch, Icon, money, PageTitle } from "./shared";
import { createRoot } from "react-dom/client";
import { Orders } from "./queue";
import { OrderDialog } from "./orders";
import { Documents, fresh } from "./documents";
import "./theme.css";
import "./operations.css";

function Drafts({ meta, resume, start }) {
  return <>
    <PageTitle title="Rascunhos" summary="Retome o preenchimento ou baixe os arquivos de uma demanda concluída.">
      <Button kind="primary" icon="plus" onClick={start}>Nova demanda</Button>
    </PageTitle>
    <section className="surface draft-list">
      {meta.drafts.length ? meta.drafts.map((draft) => <div className="draft-row" key={draft.id}>
        <span className="summary-icon"><Icon name="drafts" /></span>
        <div><strong>{draft.title}</strong><p>Atualizado em {dateLabel(draft.updated_at.slice(0, 10))}{draft.order_id ? " · Pedido #" + draft.order_id : ""}</p></div>
        <Button icon="arrow" onClick={() => resume(draft.id)}>Abrir</Button>
      </div>) : <Empty title="Nenhum rascunho salvo" content="Ao salvar uma demanda, ela ficará disponível aqui." icon="drafts" />}
    </section>
  </>;
}

function App() {
  const [meta, setMeta] = useState(null);
  const [page, setPage] = useState("home");
  const [compact,setCompact]=useState(false);
  const [filter,setFilter]=useState("all");
  const [dialog, setDialog] = useState(null);
  const [draft, setDraft] = useState(null);
  const [documentKey, setDocumentKey] = useState(0);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const timer = useRef(null);
  const guard=useRef(null);
  async function navigate(id) {
    try {
      await guard.current?.();
      setPage(id); setFilter("all"); setError("");
    } catch (err) {setError(err.message);window.scrollTo(0,0);}
  }

  async function reload() {
    const data = await api("workspace");
    setMeta(data);
    setDraft((previous) => previous || fresh(data));
  }

  useEffect(() => { reload().catch((err) => setError(err.message)); }, []);
  useEffect(() => { window.scrollTo(0, 0); }, [page]);

  function notify(text) {
    clearTimeout(timer.current);
    setNotice(text);
    timer.current = setTimeout(() => setNotice(""), 4500);
  }

  function openDocument(data) {
    setDraft(data); setDocumentKey((key) => key + 1); setPage("documents"); setDialog(null);
  }

  async function resume(id) {
    try {
      setError("");
      const data = await api("drafts/" + id);
      if (!meta.courses[data.plan.course]) data.plan = fresh(meta).plan;
      openDocument(data);
    } catch (err) { setError(err.message); }
  }

  function start(order) {
    const existing = order && meta.drafts.find((item) => item.order_id === order.id);
    if (existing) resume(existing.id);
    else openDocument(fresh(meta, order));
  }

  async function saved(message) {
    await reload(); setDialog(null); notify(message);
  }

  return <div className={"shell"+(compact?" compact":"")}>
    <aside className="sidebar">
      <div className="brand"><span className="brand-mark"><Icon name="brand" size={22} /></span><span>StageFlow</span><button aria-label="Alternar menu" className="collapse" onClick={()=>setCompact(!compact)}><Icon name="panel" size={17}/></button></div>
      <nav aria-label="Área de trabalho">
        {[["home","Visão geral","home"],["orders", "Pedidos", "orders"], ["documents", "Documentos", "brand"], ["drafts", "Rascunhos", "drafts"]].map(([id, label, icon]) =>
          <button className={page === id ? "selected" : ""} aria-current={page === id ? "page" : undefined}
            title={label} aria-label={label} onClick={() => navigate(id)} key={id}><Icon name={icon} /><span>{label}</span></button>)}
      </nav>
      <div className="local-indicator"><span />Dados neste computador</div>
    </aside>
    <div className="workspace">
      <main className="main">
        <ErrorMessage text={error} />
        {!meta && !error && <p role="status" className="notice">Abrindo área de trabalho…</p>}
        {meta && ["home","orders"].includes(page) && <Orders filter={filter} setFilter={setFilter} home={page==="home"} start={start} go={(p,id)=>p==="resume"?resume(id):setPage(p)} meta={meta} create={() => setDialog({ order: null })} open={(order) => setDialog({ order })} />}
        {meta && page === "documents" && draft && <Documents start={start} guard={guard} key={documentKey} meta={meta} draft={draft} setDraft={setDraft} reload={reload} notify={notify} />}
        {meta && page === "drafts" && <Drafts meta={meta} resume={resume} start={() => start()} />}
      </main>
    </div>
    {dialog && meta && <OrderDialog order={dialog.order} meta={meta} onClose={() => setDialog(null)}
      onSave={saved} onDocuments={start} />}
    <div className={"toast " + (notice ? "visible" : "")} role="status">{notice && <><Icon name="check" size={18} />{notice}</>}</div>
  </div>;
}

createRoot(document.getElementById("root")).render(<App />);
