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
import { SectionLink, PlanningLinks, activityTitles } from "./progress";
import { Attendance } from "./attendance";
import { useAutosave } from "./autosave";
const steps = [
  ["input", "Mensagem"],
  ["review", "Conferência"],
  ["complete", "Planejamento"],
  ["done", "Arquivos"],
];

export function fresh(meta, order) {
  const course =
    Object.keys(meta.courses).find((c) => formatSearch(c) === formatSearch(order?.curso || "")) ||
    "Farmácia";
  return {
    stage: "input",
    order_id: order?.id || null,
    message: "",
    fields: order ? { NOME_ALUNO: order.aluno, CURSO: course } : {},
    activities: "",
    hours: {},
    manual_hours: false,
    analysis: null,
    plan: {
      course,
      area: meta.courses[course].areas[0],
      kind: "Regular",
      module: "",
      start: meta.today,
      start_time: "08:00",
      end_time: "14:00",
      weekdays: [0, 1, 2, 3, 4],
      exclusions: "",
    },
  };
}

function EditFields({ fields, draft, setField, showEvidence, issues = [] }) {
  return (
    <div className="form-grid">
      {fields.map((field) => {
        const issue = issues.find((i) => i.key === field.key);
        const origin = draft.analysis?.extraction.evidence[field.key];
        return (
          <Field key={field.key} label={field.label + (field.required ? " *" : "")}>
            {field.key === "DEPENDENCIA" ? (
              <select
                aria-invalid={issue?.severity === "erro"}
                aria-describedby={issue ? "error-" + field.key : undefined}
                value={draft.fields.DEPENDENCIA || ""}
                onChange={(e) => setField(field.key, e.target.value)}
              >
                <option value="">Não informado</option>
                <option>Sim</option>
                <option>Não</option>
              </select>
            ) : (
              <input
                aria-invalid={issue?.severity === "erro"}
                data-empty={!draft.fields[field.key]}
                aria-describedby={issue ? "error-" + field.key : undefined}
                value={draft.fields[field.key] || ""}
                onChange={(e) => setField(field.key, e.target.value)}
              />
            )}
            {issue && (
              <small className={draft.fields[field.key] ? "issue" : "missing"} id={"error-" + field.key}>
                {issue.message.startsWith("Campo obrigatório")
                  ? "Preenchimento obrigatório"
                  : issue.message}
              </small>
            )}
            {showEvidence && !origin && draft.fields[field.key] && !issue && (
              <small>Preenchido na revisão</small>
            )}
            {showEvidence && origin && !issue && (
              <small title={origin.source}>
                {draft.fields[field.key] !== origin.value
                  ? "Editado manualmente"
                  : origin.method === "manual"
                    ? "Do pedido"
                    : "Extraído da mensagem"}
              </small>
            )}
          </Field>
        );
      })}
    </div>
  );
}

function PlanFields({ meta, draft, setPlan, setField, update, lookup, busy, issues }) {
  const plan = draft.plan;
  const course = meta.courses[plan.course];
  return (
    <div className="field-groups">
      <section id="section-empresa" className="surface doc-panel">
        <h2>Empresa</h2>
        <EditFields
          fields={meta.fields.filter((f) => f.group === "empresa")}
          issues={issues}
          showEvidence
          draft={draft}
          setField={setField}
        />
        <Button disabled={busy || !draft.fields.CNPJ} onClick={lookup}>
          Buscar empresa cadastrada
        </Button>
      </section>
      <section id="section-curso" className="surface doc-panel">
        <h2>Curso e calendário</h2>
        <div className="form-grid">
          <Field label="Curso">
            <select value={plan.course} onChange={(e) => setPlan("course", e.target.value)}>
              {Object.keys(meta.courses).map((name) => (
                <option key={name}>{name}</option>
              ))}
            </select>
          </Field>
          <Field label="Área">
            <select value={plan.area} onChange={(e) => setPlan("area", e.target.value)}>
              {course.areas.map((area) => (
                <option key={area}>{area}</option>
              ))}
            </select>
          </Field>
          <Field label="Situação">
            <select value={plan.kind} onChange={(e) => setPlan("kind", e.target.value)}>
              <option>Regular</option>
              <option value="DP">Dependência (DP)</option>
            </select>
          </Field>
          {plan.kind === "DP" && (
            <Field label="Módulo">
              <select value={plan.module} onChange={(e) => setPlan("module", e.target.value)}>
                <option value="">Selecione o módulo</option>
                {course.modules.map((m) => (
                  <option key={m.module}>{m.module}</option>
                ))}
              </select>
            </Field>
          )}
          <Field label="Data inicial">
            <input type="date" value={plan.start} onChange={(e) => setPlan("start", e.target.value)} />
          </Field>
        </div>
        <details className="settings">
          <summary>Ajustar horários e dias trabalhados</summary>
          <div className="form-grid">
            <Field label="Horário inicial">
              <input
                type="time"
                value={plan.start_time.slice(0, 5)}
                onChange={(e) => setPlan("start_time", e.target.value)}
              />
            </Field>
            <Field label="Horário final">
              <input
                type="time"
                value={plan.end_time.slice(0, 5)}
                onChange={(e) => setPlan("end_time", e.target.value)}
              />
            </Field>
            <fieldset className="full weekdays">
              <legend>Dias trabalhados</legend>
              {["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"].map((name, index) => (
                <label className="check" key={name}>
                  <input
                    type="checkbox"
                    checked={plan.weekdays.includes(index)}
                    onChange={(e) =>
                      setPlan(
                        "weekdays",
                        e.target.checked
                          ? [...plan.weekdays, index]
                          : plan.weekdays.filter((day) => day !== index),
                      )
                    }
                  />
                  {name}
                </label>
              ))}
            </fieldset>
            <Field label="Outras datas sem expediente" full>
              <textarea
                rows="3"
                placeholder="DD/MM/AAAA - Motivo"
                value={plan.exclusions}
                onChange={(e) => setPlan("exclusions", e.target.value)}
              />
            </Field>
          </div>
        </details>
      </section>
      <section id="section-atividades" className="surface doc-panel">
        <h2>Atividades realizadas</h2>
        <small className={activityTitles(draft).size > 10 ? "issue" : ""}>
          {activityTitles(draft).size} de 10 atividades distintas · mínimo de 3
        </small>
        {!!meta.activities[plan.area]?.length && (
          <Field label="Biblioteca da área">
            <select
              value=""
              onChange={(e) =>
                update({
                  activities: [...new Set([...draft.activities.split("\n"), e.target.value])]
                    .filter(Boolean)
                    .join("\n"),
                  hours: {},
                })
              }
            >
              <option value="">Adicionar atividade</option>
              {meta.activities[plan.area].map((a) => (
                <option key={a}>{a}</option>
              ))}
            </select>
          </Field>
        )}
        <Field label="Uma atividade por linha">
          <textarea
            rows="5"
            value={draft.activities}
            onChange={(e) => update({ activities: e.target.value, hours: {} })}
          />
        </Field>
        <Field label="Observações para o plano">
          <textarea
            rows="2"
            value={draft.fields.OBSERVACOES_PLANO || ""}
            onChange={(e) => setField("OBSERVACOES_PLANO", e.target.value)}
          />
        </Field>
      </section>
    </div>
  );
}

function ReviewPlan({ preview, draft, setDraft, calculate, generate, busy, available, error }) {
  const [confirmed, setConfirmed] = useState(false);
  const [overwrite, setOverwrite] = useState(false);
  const [recalculate, setRecalculate] = useState(false);
  const blocked = preview.activity_error || preview.issues.some((i) => i.severity === "erro");
  return (
    <section className="surface doc-panel results">
      <h2>Revisão do estágio</h2>
      <p>
        {preview.fields.MODULO_ESTAGIO} · {preview.fields.CARGA_HORARIA} ·{" "}
        {preview.fields.DATA_INICIO_ESTAGIO} a {preview.fields.DATA_FIM_ESTAGIO}
      </p>
      <Attendance preview={preview} />
      <details className="settings">
        <summary>Tabela de frequência · {preview.schedule.length} dias</summary>
        <div className="schedule-table">
          <table>
            <thead>
              <tr>
                {Object.keys(preview.schedule[0]).map((key) => (
                  <th key={key}>{key}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {preview.schedule.map((row) => (
                <tr key={row.Data}>
                  {Object.values(row).map((v, i) => (
                    <td key={i}>{v}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
      {!!preview.excluded.length && (
        <details>
          <summary>Feriados e pausas ({preview.excluded.length})</summary>
          {preview.excluded.map(([day, reason]) => (
            <p key={day}>
              {dateLabel(day)} · {reason}
            </p>
          ))}
        </details>
      )}
      {!!preview.allocations.length && (
        <div>
          <h3>Distribuição das horas</h3>
          <label className="check">
            <input
              type="checkbox"
              checked={draft.manual_hours}
              onChange={(e) => {
                const next = { ...draft, manual_hours: e.target.checked };
                setDraft(next);
                setConfirmed(false);
                setRecalculate(false);
                calculate(next);
              }}
            />
            Ajustar horas manualmente
          </label>
          {preview.allocations.map((item, index) => (
            <div className="allocation" key={item.title}>
              <span>{item.title}</span>
              {draft.manual_hours ? (
                <input
                  aria-label={"Horas de " + item.title}
                  min="1"
                  type="number"
                  value={draft.hours[index + 1] ?? item.hours}
                  onChange={(e) => {
                    setDraft({ ...draft, hours: { ...draft.hours, [index + 1]: e.target.value } });
                    setRecalculate(true);
                    setConfirmed(false);
                  }}
                />
              ) : (
                <strong>{item.hours} h</strong>
              )}
            </div>
          ))}
          {draft.manual_hours && (
            <Button
              disabled={busy}
              onClick={async () => {
                if (await calculate(draft)) setRecalculate(false);
              }}
            >
              Revisar distribuição
            </Button>
          )}
        </div>
      )}
      <ErrorMessage text={preview.activity_error} />
      {!!preview.issues.length && (
        <ul className="issue-list">
          {preview.issues.map((issue, i) => (
            <li key={i} className={issue.severity}>
              {issue.message}
            </li>
          ))}
        </ul>
      )}
      {!available && (
        <p className="notice">
          A geração DOCX requer o executável completo, com as dependências de documentos.
        </p>
      )}
      <label className="check">
        <input type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} />
        Revisei os dados e os cálculos.
      </label>
      <label className="check">
        <input type="checkbox" checked={overwrite} onChange={(e) => setOverwrite(e.target.checked)} />
        Substituir a última versão gerada.
      </label>
      <Button
        kind="primary"
        icon="brand"
        disabled={busy || !available || !confirmed || Boolean(blocked) || recalculate}
        onClick={() => generate(confirmed, overwrite)}
      >
        Gerar documentos
      </Button>
      <ErrorMessage text={error} />
    </section>
  );
}

export function Documents({ meta, draft, setDraft, reload, notify, guard, start }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [useAI, setUseAI] = useState(false);
  const [preview, setPreview] = useState(null);
  const auto = useAutosave(draft, setDraft, reload, guard, busy);
  const [issues, setIssues] = useState([]);
  useEffect(() => {
    let current = true;
    const timer = setTimeout(() => {
      if (["review", "complete"].includes(draft.stage))
        api("validate", { fields: draft.fields })
          .then((items) => {
            if (current) setIssues(items);
          })
          .catch((err) => {
            if (current) setError(err.message);
          });
    }, 240);
    return () => {
      clearTimeout(timer);
      current = false;
    };
  }, [draft.fields, draft.stage]);
  useEffect(() => {
    window.scrollTo(0, 0);
    setError("");
  }, [draft.stage]);
  useEffect(() => {
    if (preview) document.querySelector(".results")?.scrollIntoView({ block: "start" });
  }, [preview]);
  useEffect(() => {
    if (error) document.querySelector(".notice.error")?.scrollIntoView({ block: "center" });
  }, [error]);
  const active = steps.findIndex(([key]) => key === draft.stage);
  const order = meta.orders.find((item) => item.id === draft.order_id);
  const titles = ["Preparar documentos", "Conferir os dados", "Planejar o estágio", "Documentos gerados"];
  const descriptions = [
    "Use a mensagem do aluno para preparar o relatório, o plano e o termo.",
    "Revise os dados extraídos antes de planejar o estágio.",
    "Complete o cadastro, calcule a carga horária e revise os arquivos.",
    "Baixe os arquivos para concluir a redação e a revisão no Word.",
  ];
  const update = (values) => {
    setDraft({ ...draft, ...values });
    setPreview(null);
  };
  const setField = (key, value) =>
    update({
      fields: { ...draft.fields, [key]: value },
      ...(key === "DEPENDENCIA"
        ? { plan: { ...draft.plan, kind: value === "Sim" ? "DP" : "Regular", module: "" } }
        : {}),
    });
  const setPlan = (key, value) =>
    update({
      fields: {
        ...draft.fields,
        ...(key === "kind" ? { DEPENDENCIA: value === "DP" ? "Sim" : "Não" } : {}),
        ...(key === "course" ? { CURSO: value } : {}),
      },
      plan: {
        ...draft.plan,
        [key]: value,
        ...(key === "course" ? { area: meta.courses[value].areas[0], module: "" } : {}),
        ...(key === "kind" ? { module: "" } : {}),
      },
    });
  async function perform(action) {
    setError("");
    setBusy(true);
    try {
      await action();
      return true;
    } catch (err) {
      setError(err.message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  function next(stage) {
    update({ stage });
  }

  function analyze() {
    perform(async () => {
      const analysis = await api("analyze", {
        message: draft.message,
        order_id: draft.order_id,
        use_ai: useAI,
      });
      const fields = { ...analysis.extraction.fields };
      const dp = ["sim", "dp", "dependencia"].includes(formatSearch(fields.DEPENDENCIA || ""));
      if (dp) fields.DEPENDENCIA = "Sim";
      const course =
        Object.keys(meta.courses).find((c) => formatSearch(c) === formatSearch(fields.CURSO || "")) ||
        draft.plan.course;
      if (
        draft.analysis &&
        !window.confirm("Substituir os campos da conferência pelos dados desta mensagem?")
      )
        return;
      const data = {
        ...draft,
        analysis,
        fields,
        stage: "review",
        plan: {
          ...draft.plan,
          course,
          kind: dp ? "DP" : "Regular",
          module: "",
          area:
            meta.courses[course].areas.find(
              (a) => formatSearch(a) === formatSearch(fields.AREA_ESTAGIO || ""),
            ) || meta.courses[course].areas[0],
        },
      };
      setDraft(data);
    });
  }

  return (
    <>
      <PageTitle title={titles[active]} summary={descriptions[active]}>
        {active < 3 && (
          <Button
            icon="drafts"
            disabled={busy}
            onClick={() =>
              perform(async () => {
                await auto.save(draft, true);
                notify("Rascunho salvo");
              })
            }
          >
            Salvar rascunho
          </Button>
        )}
      </PageTitle>
      {auto.failure && (
        <div className="notice error" role="alert">
          {auto.failure}
          <div className="actions">
            <Button
              onClick={() => {
                if (window.confirm("Descartar as alterações não salvas e abrir uma nova demanda?")) start();
              }}
            >
              Descartar alterações não salvas
            </Button>
          </div>
        </div>
      )}
      {active < 3 && auto.status && (
        <small className="save-state" role="status">
          {auto.status}
        </small>
      )}
      {order && (
        <div className="order-context">
          <Icon name="orders" size={18} />
          <strong>{order.aluno}</strong>
          <span>
            Pedido #{order.id} · {order.servico}
          </span>
        </div>
      )}
      <ol className="steps" aria-label="Etapas dos documentos">
        {steps.map(([key, label], index) => (
          <li
            key={key}
            aria-current={active === index ? "step" : undefined}
            className={active >= index ? "reached" : ""}
          >
            <span className="step-number">
              {index < active ? <Icon name="check" size={15} /> : index + 1}
            </span>
            {label}
          </li>
        ))}
      </ol>
      <ErrorMessage text={preview ? "" : error} />
      <fieldset className="editor" disabled={busy}>
        {active === 0 && (
          <div className="doc-intake">
            <section className="surface doc-panel">
              <div className="intake-head">
                <h2>
                  <Icon name="message" size={20} />
                  Mensagem do aluno
                </h2>
                {draft.message.length ? (
                  <small>{draft.message.length.toLocaleString("pt-BR")} caracteres</small>
                ) : (
                  <kbd>Ctrl + V</kbd>
                )}
              </div>
              <textarea
                aria-label="Mensagem do aluno"
                className="message-input"
                rows="9"
                value={draft.message}
                placeholder={
                  "Cole a mensagem recebida no WhatsApp.\n\nNome do aluno: …\nRA: …\nSemestre: …"
                }
                onChange={(e) => update({ message: e.target.value })}
              />
              {draft.analysis && (
                <Button onClick={() => next("review")}>Retomar conferência sem substituir campos</Button>
              )}
              <div className="form-footer">
                <label className="check">
                  <input type="checkbox" checked={useAI} onChange={(e) => setUseAI(e.target.checked)} />
                  Usar IA local (Ollama)
                </label>
                <Button
                  kind="primary"
                  icon="arrow"
                  disabled={busy || !draft.message.trim()}
                  onClick={analyze}
                >
                  {busy ? "Identificando dados…" : "Extrair dados"}
                </Button>
              </div>
            </section>
            <aside className="surface document-guide">
              <div className="guide-cover">
                <h2>Documentos do estágio</h2>
                <p>3 arquivos Word · DOCX</p>
                <svg width="84" height="82" viewBox="0 0 84 82" fill="none" aria-hidden="true">
                  <rect
                    x="31"
                    y="13"
                    width="48"
                    height="66"
                    rx="5"
                    transform="rotate(16 31 13)"
                    fill="#c6ea9b"
                  />
                  <rect
                    x="14"
                    y="16"
                    width="50"
                    height="68"
                    rx="5"
                    transform="rotate(2 14 16)"
                    fill="#95cbb8"
                  />
                  <g transform="rotate(-10 31 55)">
                    <path d="M12 16h30l13 13v52H7V21a5 5 0 0 1 5-5" fill="#fff" />
                    <path d="M42 16v13h13" fill="#c3e1d5" />
                    <path
                      d="M16 32h16M16 40h29M16 47h21M16 54h24M16 61h30"
                      stroke="#5d9686"
                      strokeWidth="2.5"
                      strokeLinecap="round"
                    />
                  </g>
                </svg>
              </div>
              {[
                ["Relatório de estágio", "Dados do aluno e ficha de frequência", "brand"],
                ["Plano de estágio", "Atividades e carga horária", "list"],
                ["Termo de compromisso", "Partes e período do estágio", "sign"],
              ].map(([name, text, icon]) => (
                <div className="guide-row" key={name}>
                  <span>
                    <Icon name={icon} size={18} />
                  </span>
                  <div>
                    <strong>{name}</strong>
                    <p>{text}</p>
                  </div>
                </div>
              ))}
            </aside>
          </div>
        )}
        {active === 1 && (
          <>
            {draft.analysis?.extraction.ai_error && (
              <p className="notice">
                A IA local não respondeu. Confira os dados identificados pelas regras locais.
              </p>
            )}
            {!!draft.analysis?.extraction.unrecognized_lines?.length && (
              <details className="notice">
                <summary>Trechos não reconhecidos</summary>
                <ul>
                  {draft.analysis.extraction.unrecognized_lines.map((line, i) => (
                    <li key={i}>{line}</li>
                  ))}
                </ul>
              </details>
            )}
            <div className="review-layout">
              <aside className="surface review-index">
                <h2>Conferência</h2>
                <small>Campos obrigatórios conferidos</small>
                {meta.groups.map(([key, title]) => {
                  const group = meta.fields.filter((f) => f.group === key && f.origin === "aluno");
                  return group.length ? (
                    <SectionLink
                      key={key}
                      anchor={key}
                      title={title}
                      fields={group}
                      draft={draft}
                      issues={issues}
                    />
                  ) : null;
                })}
                {meta.students.some((s) => s.RA_ALUNO === draft.fields.RA_ALUNO) && (
                  <Button
                    onClick={() => {
                      const student = meta.students.find((s) => s.RA_ALUNO === draft.fields.RA_ALUNO);
                      if (
                        window.confirm(
                          "Preencher os campos vazios com o cadastro de " + student.NOME_ALUNO + "?",
                        )
                      )
                        update({
                          fields: {
                            ...student,
                            ...Object.fromEntries(Object.entries(draft.fields).filter(([, v]) => v)),
                          },
                        });
                    }}
                  >
                    Usar cadastro
                  </Button>
                )}
              </aside>
              <div className="field-groups">
                {meta.groups.map(([key, title]) => {
                  const fields = meta.fields.filter((f) => f.group === key && f.origin === "aluno");
                  return fields.length ? (
                    <section className="surface doc-panel" key={key} id={"section-" + key}>
                      <h2>{title}</h2>
                      <EditFields
                        fields={fields}
                        draft={draft}
                        setField={setField}
                        issues={issues}
                        showEvidence
                      />
                    </section>
                  ) : null;
                })}
              </div>
            </div>
            <div className="form-footer">
              <Button icon="back" disabled={busy} onClick={() => next("input")}>
                Voltar à mensagem
              </Button>
              <Button kind="primary" icon="arrow" disabled={busy} onClick={() => next("complete")}>
                Continuar para planejamento
              </Button>
            </div>
          </>
        )}
        {active === 2 && (
          <>
            <div className="review-layout">
              <aside className="surface review-index">
                <h2>Resumo do estágio</h2>
                <strong>{draft.fields.NOME_ALUNO}</strong>
                <small>
                  {draft.plan.course} · {draft.plan.area}
                </small>
                <span>
                  {draft.plan.kind === "DP" ? "Dependência" : "Regular"} · {draft.fields.SEMESTRE}
                </span>
                {preview && (
                  <>
                    <strong>
                      {preview.fields.MODULO_ESTAGIO} · {preview.fields.CARGA_HORARIA}
                    </strong>
                    <small>
                      {preview.fields.DATA_INICIO_ESTAGIO} a {preview.fields.DATA_FIM_ESTAGIO}
                    </small>
                  </>
                )}
                <PlanningLinks meta={meta} draft={draft} issues={issues} />
              </aside>
              <PlanFields
                issues={issues}
                meta={meta}
                draft={draft}
                setPlan={setPlan}
                setField={setField}
                update={update}
                busy={busy}
                lookup={() =>
                  perform(async () => {
                    const company = await api("company", { cnpj: draft.fields.CNPJ });
                    if (!company) throw new Error("Esse CNPJ ainda não está no cadastro local.");
                    update({ fields: { ...draft.fields, ...company } });
                    notify("Cadastro da empresa carregado");
                  })
                }
              />
            </div>
            <div className="form-footer">
              <Button icon="back" disabled={busy} onClick={() => next("review")}>
                Voltar aos dados
              </Button>
              <Button
                kind="primary"
                icon="orders"
                disabled={busy}
                onClick={() => perform(async () => setPreview(await api("plan", draft)))}
              >
                {busy ? "Processando…" : "Calcular e revisar"}
              </Button>
            </div>
            {preview && (
              <ReviewPlan
                preview={preview}
                draft={draft}
                setDraft={setDraft}
                busy={busy}
                error={error}
                available={meta.documents_ready}
                calculate={(current) => perform(async () => setPreview(await api("plan", current)))}
                generate={(confirmed, overwrite) =>
                  perform(async () => {
                    const saved = await api("generate", { ...(await auto.flush()), confirmed, overwrite });
                    setDraft(saved);
                    setPreview(null);
                    await reload();
                    notify(saved.notice || "Documentos gerados");
                  })
                }
              />
            )}
          </>
        )}
      </fieldset>
      {active === 3 && (
        <section className="surface doc-panel results">
          <h2>Arquivos desta demanda</h2>
          {draft.generated?.length ? (
            <>
              <ul className="file-list">
                {draft.generated.map((name) => (
                  <li key={name}>
                    <Icon name="brand" size={18} />
                    {name}
                  </li>
                ))}
              </ul>
              <a className="button primary" href={"/api/drafts/" + draft.id + "/download"} download>
                <Icon name="download" size={18} />
                Baixar documentos em ZIP
              </a>
            </>
          ) : (
            <p>Os arquivos não foram encontrados na pasta de saída local.</p>
          )}
          <div className="actions">
            <Button icon="back" onClick={() => next("complete")}>
              Preparar nova versão
            </Button>
            <Button onClick={() => start()}>Iniciar nova demanda</Button>
          </div>
        </section>
      )}
    </>
  );
}
