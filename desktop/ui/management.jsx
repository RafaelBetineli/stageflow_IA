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

import { LinePattern } from "./dashboard";
import { Queue } from "./queue";

export function Schedule({ meta, open, start, finance, run }) {
  const [month, setMonth] = useState(meta.today.slice(0, 7));
  const [day, setDay] = useState("");
  const [year, m] = month.split("-").map(Number);
  const first = new Date(year, m - 1, 1);
  const days = new Date(year, m, 0).getDate();
  const due = meta.orders.filter((o) => o.data_entrega_prevista.startsWith(month));
  const paid = meta.orders.filter((o) => o.pago && meta.payments[o.id]?.startsWith(month));
  const undated = meta.orders.filter((o) => o.pago && !meta.payments[o.id]);
  const unpaid = due.filter((o) => !o.pago);
  const total = (list) => money.format(list.reduce((s, o) => s + (o.valor || 0), 0));
  const [view, setView] = useState("due");
  useEffect(() => {
    if (view === "undated" && !undated.length) setView("due");
  }, [view, undated.length]);
  const rows = finance
    ? view === "undated" && undated.length
      ? undated
      : view === "paid"
        ? paid
        : view === "pending"
          ? unpaid
          : due
    : due.filter((o) => !day || o.data_entrega_prevista === day);
  return (
    <>
      <PageTitle
        title={finance ? "Financeiro" : "Calendário"}
        summary={
          finance
            ? "Valores dos serviços e pagamentos registrados."
            : "Selecione um dia para consultar as entregas."
        }
      >
        <input
          type="month"
          aria-label="Mês"
          value={month}
          onChange={(e) => {
            if (e.target.value) {
              setMonth(e.target.value);
              setDay("");
            }
          }}
        />
      </PageTitle>
      {finance ? (
        <>
          <div className="metrics finance">
            {[
              ["due", "Entregas do mês", due],
              ["paid", "Recebido no mês", paid],
              ["pending", "A receber por entrega", unpaid],
            ].map(([key, label, list]) => (
              <button
                className={"metric " + key}
                key={key}
                aria-pressed={view === key}
                onClick={() => setView(key)}
              >
                {key === "pending" && <LinePattern />}
                <span className="metric-top">
                  <span className="metric-icon">
                    <Icon name={{ due: "orders", paid: "paid", pending: "cash" }[key]} size={18} />
                  </span>
                  {label} · {list.length}
                </span>
                <strong>{total(list)}</strong>
              </button>
            ))}
          </div>
          <p className="hint">
            Recebimentos usam a data registrada no pedido. Entregas e pendências usam o prazo do pedido.
            Valores em branco ficam fora das somas.
          </p>
          {undated.length > 0 && (
            <p className="notice">
              Pagamentos sem data ficam fora dos totais mensais. Abra o pedido pelo nome para informar a
              data.
              <Button kind="text" onClick={() => setView(view === "undated" ? "due" : "undated")}>
                {view === "undated" ? "Voltar ao mês" : "Ver sem data (" + undated.length + ")"}
              </Button>
            </p>
          )}
        </>
      ) : (
        <section className="surface calendar">
          {["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"].map((n) => (
            <strong key={n}>{n}</strong>
          ))}
          {Array.from({ length: first.getDay() }, (_, i) => (
            <span key={"blank" + i} />
          ))}
          {Array.from({ length: days }, (_, i) => {
            const date = month + "-" + String(i + 1).padStart(2, "0");
            const list = due.filter((o) => o.data_entrega_prevista === date);
            return (
              <button
                key={date}
                onClick={() => setDay(day === date ? "" : date)}
                aria-pressed={date === day}
                aria-label={dateLabel(date) + " · " + list.length + " entregas"}
                className={date === meta.today ? "today-date" : ""}
              >
                <b>{i + 1}</b>
                {list.length > 0 && (
                  <small className={list.some((o) => o.atrasado) ? "issue" : ""}>
                    {list.length} {list.length === 1 ? "entrega" : "entregas"}
                  </small>
                )}
              </button>
            );
          })}
        </section>
      )}
      <section className="surface queue">
        <div className="bar">
          <h2>
            {view === "undated" && undated.length
              ? "Recebimentos sem data"
              : day
                ? dateLabel(day)
                : view === "paid"
                  ? "Recebimentos do mês"
                  : view === "pending"
                    ? "Entregas a receber"
                    : "Pedidos do mês"}{" "}
            · {rows.length}
          </h2>
          {day && <Button onClick={() => setDay("")}>Ver mês</Button>}
        </div>
        {rows.length ? (
          <Queue run={run} meta={meta} finance={finance} orders={rows} open={open} start={start} />
        ) : (
          <Empty title="Nenhum pedido neste período" content="Escolha outro período para consultar." />
        )}
      </section>
    </>
  );
}

export function Catalog({ meta, type, run }) {
  const student = type === "student",
    activity = type === "activity";
  const title = student ? "Alunos" : activity ? "Atividades" : "Empresas";
  const [query, setQuery] = useState("");
  const [area, setArea] = useState(Object.values(meta.courses)[0].areas[0]);
  const [form, setForm] = useState(null);
  const [editing, setEditing] = useState(false);
  const [error, setError] = useState("");
  const id = student ? "RA_ALUNO" : "CNPJ",
    name = student ? "NOME_ALUNO" : "EMPRESA";
  const fields = meta.fields.filter((f) =>
    student
      ? ["aluno", "academico"].includes(f.group) &&
        !["MODULO_ESTAGIO", "DEPENDENCIA", "HISTORICO_MODULOS"].includes(f.key)
      : f.group === "empresa",
  );
  const items = activity
    ? meta.activities[area].map((t) => ({ [name]: t, [id]: t }))
    : student
      ? meta.students
      : meta.companies;
  const results = items.filter((i) =>
    formatSearch(i[name] + " " + i[id]).includes(formatSearch(query.trim())),
  );
  function edit(item) {
    setForm(item || {});
    setEditing(!!item);
    setError("");
  }
  return (
    <>
      <PageTitle
        title={title}
        summary={
          activity
            ? "Reutilize atividades durante o planejamento."
            : "Consulte e atualize os dados salvos neste computador."
        }
      >
        <Button kind="primary" icon="plus" onClick={() => edit(null)}>
          {student ? "Novo aluno" : activity ? "Nova atividade" : "Nova empresa"}
        </Button>
      </PageTitle>
      {activity && (
        <Field label="Área de estágio">
          <select value={area} onChange={(e) => setArea(e.target.value)}>
            {Object.entries(meta.courses).map(([c, info]) => (
              <optgroup label={c} key={c}>
                {info.areas.map((a) => (
                  <option key={a}>{a}</option>
                ))}
              </optgroup>
            ))}
          </select>
        </Field>
      )}
      {form && (
        <form
          className="surface doc-panel spaced"
          onSubmit={async (e) => {
            e.preventDefault();
            if (
              !editing &&
              !activity &&
              items.some((i) => i[id].replace(/\W/g, "") === form[id]?.replace(/\W/g, ""))
            ) {
              setError("Cadastro existente. Abra o registro para editar.");
              return;
            }
            if (await run("catalog", { fields: form, type, title: form[name], area }, "Cadastro salvo"))
              setForm(null);
          }}
        >
          <h2>{editing ? "Editar cadastro" : "Adicionar ao cadastro"}</h2>
          {activity ? (
            <Field label="Título da atividade">
              <input
                required
                value={form[name] || ""}
                onChange={(e) => setForm({ [name]: e.target.value })}
              />
            </Field>
          ) : (
            <div className="form-grid">
              {fields.map((f) => (
                <Field key={f.key} label={f.label + ([name, id].includes(f.key) ? " *" : "")}>
                  <input
                    required={[name, id].includes(f.key)}
                    readOnly={editing && f.key === id}
                    value={form[f.key] || ""}
                    onChange={(e) => setForm({ ...form, [f.key]: e.target.value })}
                  />
                </Field>
              ))}
            </div>
          )}
          <ErrorMessage text={error} />
          <div className="actions">
            <Button kind="primary" type="submit">
              Salvar cadastro
            </Button>
            <Button onClick={() => setForm(null)}>Cancelar</Button>
          </div>
        </form>
      )}
      <section className="surface spaced">
        <div className="bar">
          <input
            type="search"
            value={query}
            placeholder={"Buscar " + title.toLowerCase()}
            aria-label={"Buscar " + title.toLowerCase()}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
        {results.map((item) => (
          <div className="draft-row" key={item[id]}>
            <span className="catalog-icon">
              <Icon name={activity ? "list" : student ? "user" : "company"} size={18} />
            </span>
            <strong className="grow">{item[name]}</strong>
            {!activity && (
              <>
                <small>{item[id]}</small>
                <Button onClick={() => edit(item)}>Editar</Button>
              </>
            )}
          </div>
        ))}
        {!!items.length && !results.length && (
          <Empty icon="search" title="Nenhum resultado" content="Tente outro termo ou limpe a busca.">
            <Button onClick={() => setQuery("")}>Limpar busca</Button>
          </Empty>
        )}
        {!items.length && (
          <Empty title="Nenhum registro ainda" content="Use o botão acima para adicionar o primeiro." />
        )}
      </section>
    </>
  );
}

export function Files({ meta, run, resume }) {
  const [query, setQuery] = useState("");
  const search = formatSearch(query.trim());
  const entries = meta.versions.filter((v) => formatSearch(v.key.replace(/[_/]/g, " ")).includes(search));
  const completed = meta.drafts.filter(
    (d) => d.stage === "done" && formatSearch([d.title, d.course, d.module].join(" ")).includes(search),
  );
  const modules = Object.values(meta.courses).flatMap((c) => c.modules);
  return (
    <>
      <PageTitle title="Histórico" summary="Arquivos gerados neste computador, por aluno e versão." />
      <section className="surface">
        <div className="bar">
          <input
            type="search"
            aria-label="Buscar versão"
            placeholder="Buscar aluno, RA ou módulo"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
        {entries.map((v) => {
          const [student, folder, version] = v.key.split("/");
          const name = student.replace(/_ra_(.+)$/, " · RA $1").replaceAll("_", " ");
          const module = modules.find(
            (m) => formatSearch(m.course + " " + m.module) === folder.replaceAll("_", " "),
          );
          const label = module ? module.course + " · " + module.module : folder.replaceAll("_", " ");
          return (
            <div className="draft-row" key={v.key}>
              <Icon name="brand" />
              <div className="grow">
                <strong className="capitalize">{name}</strong>
                <p>
                  {label} · Versão {Number(version.slice(1))} · {dateLabel(v.updated.slice(0, 10))}
                </p>
                <details>
                  <summary>
                    {v.names.length} {v.names.length === 1 ? "arquivo" : "arquivos"}
                  </summary>
                  {v.names.map((n) => (
                    <small key={n}>
                      {n}
                      <br />
                    </small>
                  ))}
                </details>
              </div>
              <Button onClick={() => run("open-folder", { key: v.key }, "Pasta aberta")}>
                Abrir pasta
              </Button>
              <a className="button primary" href={"/api/versions/" + v.key} download>
                Baixar ZIP
              </a>
            </div>
          );
        })}
        {!entries.length && (
          <Empty
            title="Nenhuma versão encontrada"
            content={
              search
                ? "Confira a busca ou apague o filtro."
                : "As versões dos documentos ficam disponíveis após a geração."
            }
          />
        )}
      </section>
      {completed.length > 0 && <h2 className="spaced">Demandas concluídas · {completed.length}</h2>}
      {completed.map((d) => (
        <div className="draft-row" key={d.id}>
          <div className="grow">
            <strong>{d.title}</strong>
            <p>{[d.course, d.module, dateLabel(d.updated_at.slice(0, 10))].filter(Boolean).join(" · ")}</p>
          </div>
          <Button onClick={() => resume(d.id)}>Consultar</Button>
        </div>
      ))}
    </>
  );
}

export function Settings({ meta, run }) {
  return (
    <>
      <PageTitle title="Configurações" summary="Modelos e cópias locais do StageFlow." />
      <div className="settings-layout">
        <section className="surface doc-panel templates">
          <h2>
            <Icon name="brand" size={20} />
            Modelos de estágio
          </h2>
          <p>
            {meta.documents_ready ? "Geração DOCX disponível" : "Dependências DOCX ausentes"} ·{" "}
            {meta.calendar_ready ? "Calendário disponível" : "Feriados indisponíveis"}
          </p>
          <div>
            {meta.templates.map((t) => {
              const parts = t.name.match(
                /^modelo_(relatorio|termo|plano)_(farmacia|biomedicina)_automatizado\.docx$/i,
              );
              const title = parts
                ? { relatorio: "Relatório", termo: "Termo", plano: "Plano" }[parts[1].toLowerCase()] +
                  " · " +
                  (parts[2].toLowerCase() === "farmacia" ? "Farmácia" : "Biomedicina")
                : t.name;
              return (
                <div className="model" key={t.name}>
                  <div>
                    <strong>{title}</strong>
                    {parts && <small>{t.name}</small>}
                  </div>
                  <span className={t.available ? "available" : "issue"}>
                    <Icon name={t.available ? "paid" : "close"} size={15} />
                    {t.available ? "Disponível" : "Ausente"}
                  </span>
                </div>
              );
            })}
          </div>
        </section>
        <section className="surface doc-panel">
          <h2>
            <Icon name="drafts" size={20} />
            Backup do banco local
          </h2>
          <p>
            Inclui pedidos, pagamentos, cadastros e rascunhos. Guarde os modelos e documentos Word
            separadamente. As cópias ficam na pasta backups ao lado do banco e contêm dados pessoais.
          </p>
          <Button icon="plus" kind="primary" onClick={() => run("backup", {}, "Cópia criada")}>
            Criar cópia
          </Button>
          {meta.backups.map((key) => (
            <div className="model" key={key}>
              <strong>
                {key.replace(/(\d{4})(\d{2})(\d{2})-(\d{2})(\d{2})(\d{2})-/, "$3/$2/$1 · $4:$5:$6 · ")}
              </strong>
              <Button
                onClick={() => {
                  if (
                    window.confirm(
                      "Substituir os dados atuais por esta cópia? Uma cópia do estado atual será criada antes.",
                    )
                  )
                    run("restore", { key, confirmed: true }, "Banco restaurado");
                }}
              >
                Restaurar
              </Button>
            </div>
          ))}
        </section>
        <section className="surface doc-panel">
          <h2>Atalhos</h2>
          <div className="model">
            Buscar pedidos <kbd>Ctrl + K</kbd>
          </div>
          <div className="model">
            Novo pedido <kbd>Ctrl + Alt + N</kbd>
          </div>
        </section>
      </div>
    </>
  );
}
