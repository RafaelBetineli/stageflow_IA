import React from "react";
import { Button, dateLabel, Icon } from "./shared";

const weekDay = new Intl.DateTimeFormat("pt-BR", { weekday: "short", timeZone: "UTC" });

function upcoming(today, orders) {
  const days = Array.from({ length: 7 }, (_, index) => {
    const date = new Date(today + "T12:00Z");
    date.setUTCDate(date.getUTCDate() + index);
    const key = date.toISOString().slice(0, 10);
    return { key, label: weekDay.format(date).replace(".", ""), count: 0 };
  });
  for (const order of orders) {
    const day = days.find((d) => d.key === order.data_entrega_prevista);
    if (day) day.count++;
  }
  return days;
}

export function DashboardAside({ meta, orders, day, setDay, go, start }) {
  const days = upcoming(meta.today, orders);
  const max = Math.max(1, ...days.map((d) => d.count));
  const drafts = meta.drafts.filter((d) => !d.archived && d.stage !== "done");
  return (
    <aside className="dashboard-aside">
      <section className="surface week">
        <div className="aside-head">
          <h2>Próximos 7 dias</h2>
          <button
            className="icon-button"
            onClick={() => go("calendar")}
            aria-label="Abrir calendário"
            title="Abrir calendário"
          >
            <Icon name="orders" size={18} />
          </button>
        </div>
        <p>
          {days[0].key.slice(8)}/{days[0].key.slice(5, 7)} a {dateLabel(days[6].key).slice(0, 5)} · entregas
          em aberto
        </p>
        <div className="week-chart" role="group" aria-label="Filtrar entregas por data">
          {days.map(({ key, label, count }) => {
            const detail = dateLabel(key) + " · " + count + (count === 1 ? " entrega" : " entregas");
            return (
              <button
                key={key}
                title={detail}
                aria-label={detail}
                aria-pressed={day === key}
                onClick={() => setDay(day === key ? "" : key)}
              >
                <span className="week-track">
                  <span style={{ height: (100 * count) / max + "%" }}>
                    <b>{count}</b>
                  </span>
                </span>
                <span>{key === meta.today ? "Hoje" : label}</span>
              </button>
            );
          })}
        </div>
      </section>
      <section className="surface resume">
        <div className="aside-head">
          <h2>Continuar trabalho</h2>
          <button
            className="icon-button"
            aria-label="Ver rascunhos"
            title="Ver rascunhos"
            onClick={() => go("drafts")}
          >
            <Icon name="arrow" size={17} />
          </button>
        </div>
        {drafts.slice(0, 3).map((d) => (
          <button className="resume-draft" key={d.id} onClick={() => go("resume", d.id)}>
            <strong>{d.title}</strong>
            <small>
              {[d.course, d.module].filter(Boolean).join(" · ")} <b>{d.progress}%</b>
            </small>
            <progress aria-label="Dados preenchidos" value={d.progress} max="100" />
          </button>
        ))}
        {!drafts.length && <p>Seus rascunhos em andamento aparecerão aqui.</p>}
        <Button icon="plus" onClick={() => start()}>
          Nova demanda
        </Button>
      </section>
    </aside>
  );
}

export function LinePattern() {
  return (
    <svg
      className="line-pattern"
      viewBox="0 0 200 130"
      fill="none"
      aria-hidden="true"
      preserveAspectRatio="none"
    >
      {Array.from({ length: 20 }, (_, n) => (
        <path
          key={n}
          d={
            "M " +
            (-22 + n * 5) +
            " 156 C 136 " +
            (100 + n * 4) +
            " " +
            (77 + n * 7) +
            " " +
            (27 - n * 4) +
            " 220 " +
            (9 + n * 5)
          }
          stroke="currentColor"
          strokeWidth=".85"
        />
      ))}
    </svg>
  );
}

export function EmptyQueue({ create }) {
  return (
    <div className="empty empty-queue">
      <svg width="142" height="106" viewBox="0 0 142 106" aria-hidden="true" fill="none">
        <ellipse cx="71" cy="92" rx="48" ry="7" fill="#e8f1ee" />
        <path d="M24 37q0-6 6-6h24l8 8h48q6 0 6 6v38H24z" fill="#226b59" />
        <g transform="rotate(9 72 42)">
          <rect x="46" y="12" width="56" height="72" rx="6" fill="white" stroke="#a3bcb2" />
          <path d="M56 26H74M56 34H91M56 42H84" stroke="#75a392" strokeWidth="3" strokeLinecap="round" />
        </g>
        <path d="M17 56q-1-6 5-6h94q6 0 5 6l-7 31q-1 5-6 5H30q-5 0-6-5z" fill="#bce5cd" stroke="#84bda2" />
        <circle cx="102" cy="77" r="17" fill="#164e40" stroke="white" strokeWidth="3" />
        <path d="M95 77h14m-7-7v14" stroke="#d3f494" strokeWidth="2.5" strokeLinecap="round" />
        <path
          d="M121 15v14m-7-7h14M24 15v8m-4-4h8"
          stroke="#78af94"
          strokeLinecap="round"
          strokeWidth="2"
        />
      </svg>
      <h3>Seu primeiro pedido</h3>
      <p>Cadastre o aluno e o prazo para acompanhar a entrega e preparar os documentos.</p>
      <Button kind="primary" icon="plus" onClick={create}>
        Cadastrar pedido
      </Button>
    </div>
  );
}
