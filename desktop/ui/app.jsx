import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./theme.css";

const paths = {
  brand: "M5 4h9l5 5v11H5z M14 4v5h5 M8 12h8 M8 16h8",
  orders: "M4 6h16v14H4z M8 3v5 M16 3v5 M4 10h16 M8 14h8",
  drafts: "M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z",
  plus: "M12 5v14 M5 12h14",
  search: "M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13z M16 16l4 4",
  arrow: "M5 12h14 M13 6l6 6-6 6",
  back: "M19 12H5 M11 6l-6 6 6 6",
  close: "M6 6l12 12 M18 6 6 18",
  check: "M5 12l4 4L19 6",
  download: "M12 3v12 M7 10l5 5 5-5 M5 17v4h14v-4",
  clock: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z M12 7v5l3 2",
  cash: "M3 6h18v12H3z M3 10h18 M7 14h3",
};
export function Icon({ name, size = 20 }) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name]} /></svg>;
}
export async function api(path, body) {
  const response = await fetch("/api/" + path, body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || "Não foi possível concluir a ação.");
  return payload;
}
export const formatSearch = (v) => v.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLocaleLowerCase("pt-BR");
export const dateLabel = (v) => v ? new Intl.DateTimeFormat("pt-BR", { timeZone: "UTC" }).format(new Date(v + "T12:00:00Z")) : "—";
const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

export function Button({ children, icon, kind = "secondary", type = "button", ...props }) {
  return <button className={"button " + kind} type={type} {...props}>{icon && <Icon name={icon} size={18} />}{children}</button>;
}
export function ErrorMessage({ text }) {
  return text ? <div role="alert" className="notice error">{text}</div> : null;
}
export function Field({ label, children, full = false }) {
  return <label className={full ? "field full" : "field"}><span>{label}</span>{children}</label>;
}
export function PageTitle({ title, summary, children }) {
  return <header className="page-title"><div><h1>{title}</h1><p>{summary}</p></div>{children}</header>;
}
export function Empty({ title, content, icon = "orders", children }) {
  return <div className="empty"><div className="empty-icon"><Icon name={icon} size={27} /></div>
    <h3>{title}</h3><p>{content}</p>{children}</div>;
}

function OrderDialog({ order, meta, onClose, onSave, onDocuments }) {
  const dialog = useRef(null);
  useEffect(() => { dialog.current.showModal(); }, []);
  const due = new Date(meta.today + "T12:00:00Z");
  due.setUTCDate(due.getUTCDate() + 7);
  const [form, setForm] = useState(order || {
    aluno: "", curso: "", servico: "", data_inicio: meta.today,
    data_entrega_prevista: due.toISOString().slice(0, 10), status: Object.keys(meta.statuses)[0],
    pago: false, valor: "", observacoes: "",
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [deleting, setDeleting] = useState(false);
  const value = (key) => ({ value: form[key] ?? "", onChange: (e) => setForm({ ...form, [key]: e.target.value }) });

  async function perform(remove = false) {
    setError(""); setBusy(true);
    try {
      const base = order ? "orders/" + order.id : "orders";
      await api(remove ? base + "/delete" : base, remove ? {} : form);
      await onSave(remove ? "Pedido excluído" : order ? "Pedido atualizado" : "Pedido cadastrado");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  return <dialog className="drawer" ref={dialog} aria-labelledby="order-title"
    onCancel={(e) => { e.preventDefault(); onClose(); }}>
    <div className="drawer-head"><div><h2 id="order-title">{order?.aluno || "Novo pedido"}</h2>
      <p>{order ? "Pedido #" + order.id + " · " + order.servico : "Cadastre um serviço de estágio."}</p></div>
      <button autoFocus className="icon-button" aria-label="Fechar painel" onClick={onClose}><Icon name="close" /></button></div>
    <form onSubmit={(e) => { e.preventDefault(); perform(); }}>
      <div className="drawer-body">
        {order && <div className="drawer-shortcut"><div><strong>Documentos do estágio</strong>
          <p>Abra ou retome o preenchimento deste pedido.</p></div>
          <Button icon="arrow" onClick={() => onDocuments(order)}>Abrir</Button></div>}
        <div className="form-grid">
          <Field label="Aluno" full><input required {...value("aluno")} /></Field>
          <Field label="Curso"><input required list="course-list" {...value("curso")} />
            <datalist id="course-list">{Object.keys(meta.courses).map((c) => <option key={c}>{c}</option>)}</datalist></Field>
          <Field label="Serviço"><input required placeholder="Ex. Relatório, plano e termo" {...value("servico")} /></Field>
          <Field label="Data de início"><input required type="date" {...value("data_inicio")} /></Field>
          <Field label="Entrega prevista"><input required type="date" {...value("data_entrega_prevista")} /></Field>
          <Field label="Status do pedido"><select {...value("status")}>
            {Object.entries(meta.statuses).map(([key, name]) => <option key={key} value={key}>{name}</option>)}</select></Field>
          <Field label="Valor (R$)"><input min="0" step="0.01" type="number" {...value("valor")} /></Field>
          <label className="check full"><input type="checkbox" checked={form.pago} onChange={(e) => setForm({ ...form, pago: e.target.checked })} />Pagamento confirmado</label>
          <Field label="Observações" full><textarea rows="4" {...value("observacoes")} /></Field>
        </div>
        <ErrorMessage text={error} />
        {deleting && <div className="notice error">
          <p>Excluir o pedido de {order.aluno}?</p>
          <div className="actions"><Button disabled={busy} onClick={() => setDeleting(false)}>Cancelar</Button>
            <Button kind="danger" disabled={busy} onClick={() => perform(true)}>Confirmar exclusão</Button></div>
        </div>}
      </div>
      <div className="drawer-footer">{order && <Button kind="text danger-text" onClick={() => setDeleting(true)}>Excluir pedido</Button>}
        <Button kind="primary" type="submit" icon="check" disabled={busy}>{busy ? "Salvando…" : "Salvar pedido"}</Button></div>
    </form>
  </dialog>;
}

function OrderRow({ order, open }) {
  const due = order.dias_restantes;
  const urgency = order.atrasado ? Math.abs(due) + " d em atraso"
    : order.status !== "concluido" && due <= 2 ? (due ? "Em " + due + " d" : "Vence hoje") : "";
  const initials = order.aluno.trim().split(/\s+/).slice(0, 2).map((s) => s[0]).join("");
  return <tr>
    <td><div className="identity"><span className="initials" aria-hidden="true">{initials}</span><div>
      <button className="name-button" onClick={() => open(order)}>{order.aluno}</button>
      <span>{order.curso} · {order.servico}</span></div></div></td>
    <td><span className="date-value">{dateLabel(order.data_entrega_prevista)}</span>
      {urgency && <span className={"urgency " + (order.atrasado ? "late" : "soon")}>{urgency}</span>}</td>
    <td><span className={"badge " + order.status}>{order.status_label}</span></td>
    <td><span className={order.pago ? "paid" : "unpaid"}>{order.pago ? "Confirmado" : "Pendente"}</span>
      {order.valor !== null && <small className="amount">{money.format(order.valor)}</small>}</td>
    <td><button onClick={() => open(order)} aria-label={"Abrir pedido de " + order.aluno} className="icon-button"><Icon name="arrow" size={18} /></button></td>
  </tr>;
}

function Orders({ meta, open, create }) {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("all");
  const [overdue, setOverdue] = useState(false);
  const orders = meta.orders;
  const late = orders.filter((o) => o.atrasado).length;
  const visible = orders.filter((o) => (status === "all" || o.status === status) && (!overdue || o.atrasado)
    && formatSearch([o.aluno, o.curso, o.servico].join(" ")).includes(formatSearch(search.trim())));
  const stats = [["orders", orders.filter((o) => o.status !== "concluido").length, "Em aberto"],
    ["clock", late, "Atrasados"], ["cash", orders.filter((o) => !o.pago).length, "Pagamentos pendentes"]];
  return <>
    <PageTitle title="Pedidos de estágio" summary="Acompanhe as entregas e retome os documentos de cada aluno.">
      <Button icon="plus" kind="primary" onClick={create}>Novo pedido</Button>
    </PageTitle>
    <div className="summary-grid" aria-label="Resumo dos pedidos">{stats.map(([icon, count, label]) =>
      <div key={icon} className={"summary " + (icon === "clock" && count ? "late" : "")}>
        <span className="summary-icon"><Icon name={icon} /></span><div><strong>{count}</strong><span>{label}</span></div>
      </div>)}</div>
    <section className="surface queue">
      <div className="section-head"><div><h2>Fila de entregas</h2><p>{visible.length} {visible.length === 1 ? "pedido exibido" : "pedidos exibidos"}</p></div></div>
      <div className="filters">
        <label className="search"><Icon name="search" size={18} /><input aria-label="Buscar pedidos" placeholder="Buscar aluno ou serviço" value={search} onChange={(e) => setSearch(e.target.value)} /></label>
        <select aria-label="Filtrar por status" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="all">Todos os status</option>{Object.entries(meta.statuses).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
        <button className="filter-toggle" aria-pressed={overdue} onClick={() => setOverdue(!overdue)}><Icon name="clock" size={16} />Só atrasados</button>
      </div>
      {visible.length ? <div className="table-viewport"><table>
        <thead><tr><th>Aluno e serviço</th><th>Entrega</th><th>Produção</th><th>Pagamento</th><th><span className="sr-only">Abrir</span></th></tr></thead>
        <tbody>{visible.map((order) => <OrderRow key={order.id} order={order} open={open} />)}</tbody>
      </table></div> : <Empty title={orders.length ? "Nenhum pedido encontrado" : "Sua fila está vazia"}
        content={orders.length ? "Ajuste a busca ou os filtros." : "Cadastre o primeiro pedido para acompanhar o prazo e preparar os documentos."}>
        {!orders.length && <Button icon="plus" onClick={create}>Cadastrar primeiro pedido</Button>}
      </Empty>}
    </section>
  </>;
}

const steps = [["input", "Mensagem"], ["review", "Conferência"], ["complete", "Planejamento"], ["done", "Arquivos"]];

function fresh(meta, order) {
  const course = Object.keys(meta.courses).find((c) => formatSearch(c) === formatSearch(order?.curso || "")) || "Farmácia";
  return {
    stage: "input", order_id: order?.id || null, message: "",
    fields: order ? { NOME_ALUNO: order.aluno, CURSO: course } : {},
    activities: "", hours: {}, manual_hours: false, analysis: null,
    plan: { course, area: meta.courses[course].areas[0], kind: "Regular", module: "Módulo I",
      start: meta.today, start_time: "08:00", end_time: "14:00", weekdays: [0, 1, 2, 3, 4], exclusions: "" },
  };
}

function EditFields({ fields, draft, setField, showEvidence }) {
  return <div className="form-grid">{fields.map((field) => {
    const origin = draft.analysis?.extraction.evidence[field.key];
    return <Field key={field.key} label={field.label + (field.required ? " *" : "")}>
      <input value={draft.fields[field.key] || ""} onChange={(e) => setField(field.key, e.target.value)} />
      {showEvidence && origin && <small title={origin.source}>{origin.source}</small>}
    </Field>;
  })}</div>;
}

function PlanFields({ meta, draft, setPlan, setField, update, lookup, busy }) {
  const plan = draft.plan;
  const course = meta.courses[plan.course];
  return <div className="field-groups">
    <section className="surface doc-panel">
      <h2>Empresa</h2>
      <EditFields fields={meta.fields.filter((f) => f.group === "empresa")} draft={draft} setField={setField} />
      <Button disabled={busy || !draft.fields.CNPJ} onClick={lookup}>Buscar empresa cadastrada</Button>
    </section>
    <section className="surface doc-panel">
      <h2>Curso e calendário</h2>
      <div className="form-grid">
        <Field label="Curso"><select value={plan.course} onChange={(e) => setPlan("course", e.target.value)}>
          {Object.keys(meta.courses).map((name) => <option key={name}>{name}</option>)}</select></Field>
        <Field label="Área"><select value={plan.area} onChange={(e) => setPlan("area", e.target.value)}>
          {course.areas.map((area) => <option key={area}>{area}</option>)}</select></Field>
        <Field label="Situação"><select value={plan.kind} onChange={(e) => setPlan("kind", e.target.value)}>
          <option>Regular</option><option value="DP">Dependência (DP)</option></select></Field>
        {plan.kind === "DP" && <Field label="Módulo"><select value={plan.module} onChange={(e) => setPlan("module", e.target.value)}>
          {course.modules.map((m) => <option key={m.module}>{m.module}</option>)}</select></Field>}
        <Field label="Data inicial"><input type="date" value={plan.start} onChange={(e) => setPlan("start", e.target.value)} /></Field>
      </div>
      <details className="settings"><summary>Ajustar horários e dias trabalhados</summary>
        <div className="form-grid">
          <Field label="Horário inicial"><input type="time" value={plan.start_time.slice(0, 5)} onChange={(e) => setPlan("start_time", e.target.value)} /></Field>
          <Field label="Horário final"><input type="time" value={plan.end_time.slice(0, 5)} onChange={(e) => setPlan("end_time", e.target.value)} /></Field>
          <fieldset className="full weekdays"><legend>Dias trabalhados</legend>
            {["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"].map((name, index) => <label className="check" key={name}>
              <input type="checkbox" checked={plan.weekdays.includes(index)} onChange={(e) => setPlan("weekdays", e.target.checked
                ? [...plan.weekdays, index] : plan.weekdays.filter((day) => day !== index))} />{name}</label>)}
          </fieldset>
          <Field label="Outras datas sem expediente" full><textarea rows="3" placeholder="DD/MM/AAAA - Motivo" value={plan.exclusions}
            onChange={(e) => setPlan("exclusions", e.target.value)} /></Field>
        </div>
      </details>
    </section>
    <section className="surface doc-panel">
      <h2>Atividades realizadas</h2>
      <Field label="Uma atividade por linha"><textarea rows="5" value={draft.activities} onChange={(e) => update({ activities: e.target.value })} /></Field>
      <Field label="Observações para o plano"><textarea rows="2" value={draft.fields.OBSERVACOES_PLANO || ""}
        onChange={(e) => setField("OBSERVACOES_PLANO", e.target.value)} /></Field>
    </section>
  </div>;
}

function ReviewPlan({ preview, draft, setDraft, calculate, generate, busy, available, error }) {
  const [confirmed, setConfirmed] = useState(false);
  const [overwrite, setOverwrite] = useState(false);
  const [recalculate, setRecalculate] = useState(false);
  const blocked = preview.activity_error || preview.issues.some((i) => i.severity === "erro");
  return <section className="surface doc-panel results">
    <h2>Revisão do estágio</h2>
    <p>{preview.fields.MODULO_ESTAGIO} · {preview.fields.CARGA_HORARIA} · {preview.fields.DATA_INICIO_ESTAGIO} a {preview.fields.DATA_FIM_ESTAGIO}</p>
    <details className="settings"><summary>Calendário · {preview.schedule.length} dias</summary>
      <div className="schedule-table"><table>
        <thead><tr>{Object.keys(preview.schedule[0]).map((key) => <th key={key}>{key}</th>)}</tr></thead>
        <tbody>{preview.schedule.map((row) => <tr key={row.Data}>{Object.values(row).map((v, i) => <td key={i}>{v}</td>)}</tr>)}</tbody>
      </table></div>
    </details>
    {!!preview.allocations.length && <div>
      <h3>Distribuição das horas</h3>
      <label className="check"><input type="checkbox" checked={draft.manual_hours} onChange={(e) => {
        const next = { ...draft, manual_hours: e.target.checked };
        setDraft(next); setConfirmed(false); calculate(next);
      }} />Ajustar horas manualmente</label>
      {preview.allocations.map((item, index) => <div className="allocation" key={item.title}>
        <span>{item.title}</span>{draft.manual_hours ? <input aria-label={"Horas de " + item.title} min="0" type="number"
          value={draft.hours[index + 1] ?? item.hours} onChange={(e) => {
            setDraft({ ...draft, hours: { ...draft.hours, [index + 1]: e.target.value } });
            setRecalculate(true); setConfirmed(false);
          }} /> : <strong>{item.hours} h</strong>}
      </div>)}
      {draft.manual_hours && <Button disabled={busy} onClick={async () => {
        if (await calculate(draft)) setRecalculate(false);
      }}>Revisar distribuição</Button>}
    </div>}
    <ErrorMessage text={preview.activity_error} />
    {!!preview.issues.length && <ul className="issue-list">{preview.issues.map((issue, i) => <li key={i} className={issue.severity}>{issue.message}</li>)}</ul>}
    {!available && <p className="notice">A geração DOCX requer o executável completo, com as dependências de documentos.</p>}
    <label className="check"><input type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} />Revisei os dados e os cálculos.</label>
    <label className="check"><input type="checkbox" checked={overwrite} onChange={(e) => setOverwrite(e.target.checked)} />Substituir a última versão gerada.</label>
    <Button kind="primary" icon="brand" disabled={busy || !available || !confirmed || Boolean(blocked) || recalculate}
      onClick={() => generate(confirmed, overwrite)}>Gerar documentos</Button>
    <ErrorMessage text={error} />
  </section>;
}

function Documents({ meta, draft, setDraft, reload, notify }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [useAI, setUseAI] = useState(false);
  const [preview, setPreview] = useState(null);
  const active = steps.findIndex(([key]) => key === draft.stage);
  const order = meta.orders.find((item) => item.id === draft.order_id);
  const titles = ["Preparar documentos", "Conferir os dados", "Planejar o estágio", "Documentos gerados"];
  const descriptions = ["Use a mensagem do aluno para preparar o relatório, o plano e o termo.",
    "Revise os dados extraídos antes de planejar o estágio.", "Complete o cadastro, calcule a carga horária e revise os arquivos.",
    "Baixe os arquivos para concluir a redação e a revisão no Word."];
  const update = (values) => { setDraft({ ...draft, ...values }); setPreview(null); };
  const setField = (key, value) => update({ fields: { ...draft.fields, [key]: value } });
  const setPlan = (key, value) => update({ plan: { ...draft.plan, [key]: value, ...(key === "course"
    ? { area: meta.courses[value].areas[0], module: "Módulo I" } : {}) } });

  async function perform(action) {
    setError(""); setBusy(true);
    try { await action(); return true; }
    catch (err) { setError(err.message); return false; }
    finally { setBusy(false); }
  }

  async function save(d) {
    setDraft(await api("drafts", d));
    await reload();
  }

  function next(stage) {
    const data = { ...draft, stage };
    setPreview(null);
    if (draft.id || draft.order_id) perform(() => save(data));
    else setDraft(data);
  }

  function analyze() {
    perform(async () => {
      const analysis = await api("analyze", { message: draft.message, order_id: draft.order_id, use_ai: useAI });
      const fields = analysis.extraction.fields;
      const course = Object.keys(meta.courses).find((c) => formatSearch(c) === formatSearch(fields.CURSO || "")) || draft.plan.course;
      const data = { ...draft, analysis, fields, stage: "review",
        plan: { ...draft.plan, course, area: meta.courses[course].areas[0] } };
      if (draft.id || draft.order_id) await save(data);
      else setDraft(data);
    });
  }

  return <>
    <PageTitle title={titles[active]} summary={descriptions[active]}>
      {active < 3 && <Button icon="drafts" disabled={busy} onClick={() => perform(async () => {
        await save(draft); notify("Rascunho salvo");
      })}>Salvar rascunho</Button>}
    </PageTitle>
    {order && <div className="order-context"><Icon name="orders" size={18} /><strong>{order.aluno}</strong><span>Pedido #{order.id} · {order.servico}</span></div>}
    <ol className="steps" aria-label="Etapas dos documentos">{steps.map(([key, label], index) =>
      <li key={key} aria-current={active === index ? "step" : undefined} className={active >= index ? "reached" : ""}>
        <span className="step-number">{index < active ? <Icon name="check" size={15} /> : index + 1}</span>{label}</li>)}</ol>
    <ErrorMessage text={preview ? "" : error} />
    {active === 0 && <div className="doc-intake">
      <section className="surface doc-panel">
        <h2>Mensagem do aluno</h2>
        <textarea aria-label="Mensagem do aluno" className="message-input" rows="9" value={draft.message}
          placeholder={"Cole a mensagem recebida no WhatsApp.\n\nNome do aluno: …\nRA: …\nSemestre: …"} onChange={(e) => update({ message: e.target.value })} />
        <div className="form-footer">
          <label className="check"><input type="checkbox" checked={useAI} onChange={(e) => setUseAI(e.target.checked)} />Usar IA local (Ollama)</label>
          <Button kind="primary" icon="arrow" disabled={busy || !draft.message.trim()} onClick={analyze}>{busy ? "Identificando dados…" : "Extrair dados"}</Button>
        </div>
      </section>
      <aside className="document-guide"><h2>Arquivos de saída</h2>
        {[["Relatório de estágio", "Dados do aluno e ficha de frequência"], ["Plano de estágio", "Atividades e carga horária"],
          ["Termo de compromisso", "Partes e período do estágio"]].map(([name, text]) =>
          <div className="guide-row" key={name}><span><Icon name="brand" size={18} /></span>
            <div><strong>{name}</strong><p>{text}</p></div></div>)}
      </aside>
    </div>}
    {active === 1 && <>
      {draft.analysis?.extraction.ai_error && <p className="notice">A IA local não respondeu. Confira os dados identificados pelas regras locais.</p>}
      {!!draft.analysis?.extraction.unrecognized_lines?.length && <details className="notice">
        <summary>Trechos não reconhecidos</summary><ul>{draft.analysis.extraction.unrecognized_lines.map((line, i) => <li key={i}>{line}</li>)}</ul>
      </details>}
      <div className="field-groups">{meta.groups.map(([key, title]) => {
        const fields = meta.fields.filter((f) => f.group === key && f.origin === "aluno");
        return fields.length ? <section className="surface doc-panel" key={key}><h2>{title}</h2>
          <EditFields fields={fields} draft={draft} setField={setField} showEvidence /></section> : null;
      })}</div>
      <div className="form-footer"><Button icon="back" disabled={busy} onClick={() => next("input")}>Voltar à mensagem</Button>
        <Button kind="primary" icon="arrow" disabled={busy} onClick={() => next("complete")}>Continuar para planejamento</Button></div>
    </>}
    {active === 2 && <>
      <PlanFields meta={meta} draft={draft} setPlan={setPlan} setField={setField} update={update} busy={busy}
        lookup={() => perform(async () => {
          const company = await api("company", { cnpj: draft.fields.CNPJ });
          if (!company) throw new Error("Esse CNPJ ainda não está no cadastro local.");
          update({ fields: { ...draft.fields, ...company } }); notify("Cadastro da empresa carregado");
        })} />
      <div className="form-footer"><Button icon="back" disabled={busy} onClick={() => next("review")}>Voltar aos dados</Button>
        <Button kind="primary" icon="orders" disabled={busy} onClick={() => perform(async () => setPreview(await api("plan", draft)))}>
          {busy ? "Processando…" : "Calcular e revisar"}</Button></div>
      {preview && <ReviewPlan preview={preview} draft={draft} setDraft={setDraft} busy={busy} error={error} available={meta.documents_ready}
        calculate={(current) => perform(async () => setPreview(await api("plan", current)))}
        generate={(confirmed, overwrite) => perform(async () => {
          const saved = await api("generate", { ...draft, confirmed, overwrite });
          setDraft(saved); setPreview(null); await reload(); notify(saved.notice || "Documentos gerados");
        })} />}
    </>}
    {active === 3 && <section className="surface doc-panel results"><h2>Arquivos desta demanda</h2>
      {draft.generated?.length ? <>
        <ul className="file-list">{draft.generated.map((name) => <li key={name}><Icon name="brand" size={18} />{name}</li>)}</ul>
        <a className="button primary" href={"/api/drafts/" + draft.id + "/download"} download><Icon name="download" size={18} />Baixar documentos em ZIP</a>
      </> : <p>Os arquivos não foram encontrados na pasta de saída local.</p>}
      <Button onClick={() => setDraft(fresh(meta))}>Iniciar nova demanda</Button>
    </section>}
  </>;
}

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
  const [page, setPage] = useState("orders");
  const [dialog, setDialog] = useState(null);
  const [draft, setDraft] = useState(null);
  const [documentKey, setDocumentKey] = useState(0);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const timer = useRef(null);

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

  const todayLabel = meta && new Intl.DateTimeFormat("pt-BR", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" })
    .format(new Date(meta.today + "T12:00:00Z"));
  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><span className="brand-mark"><Icon name="brand" size={22} /></span><span>StageFlow</span></div>
      <nav aria-label="Área de trabalho">
        {[["orders", "Pedidos", "orders"], ["documents", "Documentos", "brand"], ["drafts", "Rascunhos", "drafts"]].map(([id, label, icon]) =>
          <button className={page === id ? "selected" : ""} aria-current={page === id ? "page" : undefined}
            onClick={() => { setPage(id); setError(""); }} key={id}><Icon name={icon} />{label}</button>)}
      </nav>
      <div className="local-indicator"><span />Dados neste computador</div>
    </aside>
    <div className="workspace">
      <header className="topbar"><span>Área de trabalho</span>{todayLabel && <span className="today"><Icon name="orders" size={16} />{todayLabel}</span>}</header>
      <main className="main">
        <ErrorMessage text={error} />
        {!meta && !error && <p role="status" className="notice">Abrindo área de trabalho…</p>}
        {meta && page === "orders" && <Orders meta={meta} create={() => setDialog({ order: null })} open={(order) => setDialog({ order })} />}
        {meta && page === "documents" && draft && <Documents key={documentKey} meta={meta} draft={draft} setDraft={setDraft} reload={reload} notify={notify} />}
        {meta && page === "drafts" && <Drafts meta={meta} resume={resume} start={() => start()} />}
      </main>
    </div>
    {dialog && meta && <OrderDialog order={dialog.order} meta={meta} onClose={() => setDialog(null)}
      onSave={saved} onDocuments={start} />}
    <div className={"toast " + (notice ? "visible" : "")} role="status">{notice && <><Icon name="check" size={18} />{notice}</>}</div>
  </div>;
}

createRoot(document.getElementById("root")).render(<App />);
