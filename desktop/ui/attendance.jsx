import React, { useState } from "react";
import { Button, dateLabel } from "./shared";
import "./attendance.css";

const monthLabel = new Intl.DateTimeFormat("pt-BR", { month: "long", year: "numeric", timeZone: "UTC" });
const weekdays = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"];

function shifts(preview) {
  const entries = new Map();
  for (const row of preview.schedule) {
    const key = row.Data.split("/").reverse().join("-");
    const hours = row["Horas Cumpridas"];
    entries.set(key, {
      label: hours.replace(/ horas?$/, "h"),
      detail: row["Horário de Entrada"] + " às " + row["Horário de Saída"] + " · " + hours,
    });
  }
  for (const [day, reason] of preview.excluded)
    entries.set(day, { label: "Pausa", detail: reason, excluded: true });
  return entries;
}

export function Attendance({ preview }) {
  const entries = shifts(preview);
  const dates = [...entries.keys()].sort();
  const [chosen, setChosen] = useState(dates[0]);
  const day = entries.has(chosen) ? chosen : dates[0];
  const month = day.slice(0, 7);
  const months = [...new Set(dates.map((d) => d.slice(0, 7)))];
  const index = months.indexOf(month);
  const first = new Date(month + "-01T00:00:00Z");
  const days = new Date(Date.UTC(first.getUTCFullYear(), first.getUTCMonth() + 1, 0)).getUTCDate();
  const selected = entries.get(day);
  const jump = (offset) => setChosen(dates.find((d) => d.startsWith(months[index + offset])));
  return (
    <section className="attendance" aria-label="Calendário do estágio">
      <div className="attendance-month">
        <Button
          kind="text"
          icon="back"
          aria-label="Mês anterior"
          disabled={!index}
          onClick={() => jump(-1)}
        />
        <h3 aria-live="polite">{monthLabel.format(first)}</h3>
        <Button
          kind="text"
          icon="arrow"
          aria-label="Próximo mês"
          disabled={index === months.length - 1}
          onClick={() => jump(1)}
        />
      </div>
      <div className="attendance-grid">
        {weekdays.map((w) => (
          <span key={w}>{w}</span>
        ))}
        {Array.from({ length: first.getUTCDay() }, (_, i) => (
          <span key={"gap" + i} />
        ))}
        {Array.from({ length: days }, (_, i) => {
          const key = month + "-" + String(i + 1).padStart(2, "0");
          const item = entries.get(key);
          return item ? (
            <button
              key={key}
              type="button"
              className={item.excluded ? "pause" : "shift"}
              aria-label={dateLabel(key) + " · " + item.detail}
              aria-pressed={key === day}
              onClick={() => setChosen(key)}
            >
              {i + 1}
              <span>{item.label}</span>
            </button>
          ) : (
            <span key={key} className="day-off">
              {i + 1}
            </span>
          );
        })}
      </div>
      <div className="attendance-summary">
        <strong>Frequência prevista</strong>
        <p>{preview.schedule.length} dias de estágio</p>
        <p>
          {preview.excluded.length} {preview.excluded.length === 1 ? "dia excluído" : "dias excluídos"}
        </p>
        <div aria-live="polite">
          <strong>{dateLabel(day)}</strong>
          <p>{selected.detail}</p>
        </div>
        <small>Selecione um dia para conferir a jornada ou o motivo da pausa.</small>
      </div>
    </section>
  );
}
