import React from "react";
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
export const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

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
