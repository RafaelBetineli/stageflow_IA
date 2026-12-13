import React from "react";

export function activityTitles(draft) {
  return new Set(
    draft.activities
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean),
  );
}

function ProgressLink({ anchor, title, completed, total, warning }) {
  return (
    <a className="section-link" href={"#section-" + anchor}>
      {title}
      <strong className={warning ? "needs-review" : ""}>
        {warning && "!"} {completed}/{total}
      </strong>
      <progress aria-label={title} value={Math.min(completed, total)} max={total} />
    </a>
  );
}

export function SectionLink({ anchor, title, fields, draft, issues }) {
  const required = fields.filter((f) => f.required);
  const invalid = new Set(issues.filter((i) => i.severity === "erro").map((i) => i.key));
  const completed = required.filter((f) => draft.fields[f.key]?.trim() && !invalid.has(f.key)).length;
  const warning = fields.some((f) => invalid.has(f.key) && draft.fields[f.key]?.trim());
  return <ProgressLink {...{ anchor, title, completed, warning }} total={required.length} />;
}

export function PlanningLinks({ meta, draft, issues }) {
  const { plan } = draft;
  const filled = [plan.course, plan.area, plan.start, plan.start_time, plan.end_time, plan.weekdays.length];
  if (plan.kind === "DP") filled.push(plan.module);
  const count = activityTitles(draft).size;
  return (
    <>
      <SectionLink
        anchor="empresa"
        title="Empresa"
        fields={meta.fields.filter((f) => f.group === "empresa")}
        draft={draft}
        issues={issues}
      />
      <ProgressLink
        anchor="curso"
        title="Curso e calendário"
        completed={filled.filter(Boolean).length}
        total={filled.length}
      />
      <ProgressLink
        anchor="atividades"
        title="Atividades"
        completed={count}
        total={Math.max(3, count)}
        warning={count > 10}
      />
    </>
  );
}
