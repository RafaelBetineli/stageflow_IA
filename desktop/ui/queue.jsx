import React, { useState } from "react";
import { Button, dateLabel, Empty, formatSearch, Icon, money, PageTitle } from "./shared";

import { DashboardAside, EmptyQueue, LinePattern } from "./dashboard";

function deadline(o) {
  if (o.status === "concluido") return dateLabel(o.data_entrega_prevista);
  const n = o.dias_restantes;
  return n < 0
    ? Math.abs(n) + (n === -1 ? " dia de atraso" : " dias de atraso")
    : n === 0
      ? "Hoje"
      : n === 1
        ? "Amanhã"
        : dateLabel(o.data_entrega_prevista);
}

export function Queue({ orders, open, start, meta, run, finance }) {
  const [saving, setSaving] = useState(false);
  async function change(order, patch, message) {
    if (saving) return;
    setSaving(true);
    try {
      await run("order-action", { id: order.id, ...patch }, message);
    } finally {
      setSaving(false);
    }
  }
  function payment(o) {
    const amount = o.valor == null ? "" : " de " + money.format(o.valor);
    const question = o.pago
      ? "Marcar como pendente e remover a data do recebimento" + amount + " de " + o.aluno + "?"
      : "Confirmar hoje o recebimento" + amount + " de " + o.aluno + "?";
    if (window.confirm(question))
      change(o, { pago: !o.pago }, o.pago ? "Pagamento pendente" : "Recebimento registrado");
  }
  return (
    <div className="table-viewport">
      <table>
        <thead>
          <tr>
            <th>Aluno e serviço</th>
            <th>Entrega</th>
            <th>Produção</th>
            <th>Pagamento</th>
            <th>
              <span className="full-heading">Documentos</span>
              <span className="short-heading">Docs</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {orders.map((o) => (
            <tr key={o.id}>
              <td>
                <div className="identity">
                  <span aria-hidden="true" className="initials" data-tone={o.id % 5}>
                    {o.aluno
                      .split(/\s+/)
                      .filter((_, i, words) => i === 0 || i === words.length - 1)
                      .map((word) => word[0])
                      .join("")
                      .toLocaleUpperCase("pt-BR")}
                  </span>
                  <div>
                    <button className="name-button" onClick={() => open(o)}>
                      {o.aluno}
                    </button>
                    <span>
                      {o.curso} · {o.servico}
                    </span>
                  </div>
                </div>
              </td>
              <td>
                <span
                  title={dateLabel(o.data_entrega_prevista)}
                  className={
                    "date-value " +
                    (o.atrasado ? "late" : o.dias_restantes < 2 && o.status !== "concluido" ? "soon" : "")
                  }
                >
                  {deadline(o)}
                </span>
              </td>
              <td>
                <label className={"quick-status badge " + o.status}>
                  <span>{o.status_label}</span>
                  <select
                    aria-label={"Produção de " + o.aluno}
                    disabled={saving}
                    value={o.status}
                    onChange={(e) => change(o, { status: e.target.value }, "Status atualizado")}
                  >
                    {Object.entries(meta.statuses).map(([key, label]) => (
                      <option key={key} value={key}>
                        {label}
                      </option>
                    ))}
                  </select>
                </label>
              </td>
              <td>
                <button
                  className={"payment " + (o.pago ? "paid" : "unpaid")}
                  disabled={saving}
                  title={o.pago ? "Marcar como pendente" : "Confirmar recebimento hoje"}
                  aria-label={
                    (o.pago ? "Marcar como pendente para " : "Confirmar recebimento de ") + o.aluno
                  }
                  onClick={() => payment(o)}
                >
                  <span className="payment-state">
                    <Icon name={o.pago ? "paid" : "clock"} size={14} />
                    {o.pago ? "Pago" : "Pendente"}
                  </span>
                  {o.valor !== null && <small className="amount">{money.format(o.valor)}</small>}
                </button>
                {finance && o.pago && (
                  <small className="amount">
                    {meta.payments[o.id] ? dateLabel(meta.payments[o.id]) : "Sem data"}
                  </small>
                )}
              </td>
              <td>
                <button
                  className="doc-link"
                  title={"Documentos de " + o.aluno}
                  onClick={() => start(o)}
                  aria-label={"Documentos de " + o.aluno}
                >
                  <Icon name="brand" size={16} />
                  <span>Abrir</span>
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Orders({ run, meta, open, create, start, home, go, filter, setFilter }) {
  const [day, setDay] = useState("");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("all");
  const orders = [...meta.orders].sort(
    (a, b) =>
      Number(a.status === "concluido") - Number(b.status === "concluido") ||
      a.dias_restantes - b.dias_restantes,
  );
  const groups = [
    ["open", "Em aberto", "tray", (o) => o.status !== "concluido"],
    ["late", "Atrasados", "clock", (o) => o.atrasado],
    ["dueToday", "Para hoje", "orders", (o) => o.dias_restantes === 0 && o.status !== "concluido"],
    ["pending", "A receber", "cash", (o) => !o.pago],
  ];
  const chosen = groups.find((g) => g[0] === filter);
  const visible = orders.filter((o) =>
    home
      ? o.status !== "concluido"
      : (!chosen || chosen[3](o)) &&
        (status === "all" || o.status === status) &&
        formatSearch([o.aluno, o.curso, o.servico, "#" + o.id].join(" ")).includes(
          formatSearch(search.trim()),
        ),
  );
  const selectedDay = day >= meta.today ? day : "";
  const deliveries = selectedDay
    ? visible.filter((o) => o.data_entrega_prevista === selectedDay)
    : visible.slice(0, 7);
  function showOrders() {
    setSearch("");
    setStatus("all");
    setFilter("all");
    go("orders");
  }
  const today = new Intl.DateTimeFormat("pt-BR", {
    weekday: "long",
    day: "numeric",
    month: "long",
    timeZone: "UTC",
  }).format(new Date(meta.today + "T12:00Z"));
  return (
    <>
      <PageTitle
        title={home ? "Visão geral" : "Pedidos"}
        summary={home ? today : "Organize os prazos, os documentos e os pagamentos."}
      >
        <div className="title-actions">
          {home && (
            <button
              className="jump-search"
              onClick={() => {
                showOrders();
                requestAnimationFrame(() => document.querySelector(".search input")?.focus());
              }}
            >
              <Icon name="search" size={17} />
              Buscar pedidos <kbd>Ctrl K</kbd>
            </button>
          )}
          <Button icon="plus" kind="primary" onClick={create}>
            Novo pedido
          </Button>
        </div>
      </PageTitle>
      <div className="metrics">
        {groups.map(([key, label, icon, match]) => {
          const entries = orders.filter(match);
          return (
            <button
              key={key}
              className={"metric " + key}
              aria-pressed={!home && filter === key}
              onClick={() => {
                setSearch("");
                setStatus("all");
                setFilter(!home && filter === key ? "all" : key);
                go("orders");
              }}
            >
              {key === "pending" && <LinePattern />}
              <span className="metric-top">
                <span className="metric-icon">
                  <Icon name={icon} size={18} />
                </span>
                {label}
              </span>
              <strong>
                {key === "pending"
                  ? money.format(entries.reduce((sum, o) => sum + (o.valor || 0), 0))
                  : entries.length}
              </strong>
              <Icon name="upRight" size={16} />
            </button>
          );
        })}
      </div>
      <div className={home ? "dashboard" : ""}>
        <section className="surface queue">
          {home ? (
            <div className="bar">
              <h2>{selectedDay ? "Entregas de " + dateLabel(selectedDay) : "Próximas entregas"}</h2>
              {selectedDay ? (
                <Button kind="text" onClick={() => setDay("")}>
                  Limpar data <Icon name="close" size={15} />
                </Button>
              ) : (
                <Button kind="text" onClick={showOrders}>
                  Ver todos <Icon name="arrow" size={15} />
                </Button>
              )}
            </div>
          ) : (
            <div className="filters">
              <label className="search">
                <Icon name="search" size={17} />
                <input
                  type="search"
                  aria-label="Buscar pedidos"
                  placeholder="Buscar aluno, curso ou serviço"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </label>
              <select
                aria-label="Status"
                value={status}
                onChange={(e) => {
                  setStatus(e.target.value);
                  setFilter("all");
                }}
              >
                <option value="all">Todos os status</option>
                {Object.entries(meta.statuses).map(([v, l]) => (
                  <option key={v} value={v}>
                    {l}
                  </option>
                ))}
              </select>
              <Button
                kind="text"
                onClick={() => {
                  setSearch("");
                  setFilter("all");
                  setStatus("all");
                }}
              >
                {chosen ? chosen[1] + " ×" : "Limpar"}
              </Button>
            </div>
          )}
          {home && selectedDay && !deliveries.length ? (
            <Empty
              title="Nenhuma entrega em aberto"
              content="Selecione outro dia ou limpe a data para ver a fila."
            />
          ) : home && !orders.length ? (
            <EmptyQueue create={create} />
          ) : home && !visible.length ? (
            <Empty icon="paid" title="Tudo entregue" content="Todos os pedidos estão concluídos." />
          ) : visible.length ? (
            <Queue run={run} meta={meta} orders={home ? deliveries : visible} open={open} start={start} />
          ) : (
            <Empty
              title={orders.length ? "Nenhum pedido nesta seleção" : "Sua fila está vazia"}
              content={
                orders.length
                  ? "Consulte todos os pedidos ou altere os filtros."
                  : "Cadastre um pedido para começar a acompanhar as entregas."
              }
            />
          )}
        </section>
        {home && (
          <DashboardAside
            meta={meta}
            orders={visible}
            day={selectedDay}
            setDay={setDay}
            go={go}
            start={start}
          />
        )}
      </div>
    </>
  );
}
