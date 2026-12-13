import React, { useEffect, useRef, useState } from "react";
import { api, Button, dateLabel, Empty, ErrorMessage, Field, formatSearch, Icon, money, PageTitle } from "./shared";
export function OrderDialog({ order, meta, onClose, onSave, onDocuments }) {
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

export function Orders({ meta, open, create }) {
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
