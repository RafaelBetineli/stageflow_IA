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
export function OrderDialog({ order, meta, onClose, onSave, onDocuments }) {
  const dialog = useRef(null);
  useEffect(() => {
    dialog.current.showModal();
  }, []);
  const due = new Date(meta.today + "T12:00:00Z");
  due.setUTCDate(due.getUTCDate() + 7);
  const [form, setForm] = useState(
    order
      ? { ...order, paid_at: meta.payments[order.id] || "" }
      : {
          aluno: "",
          curso: "",
          servico: "",
          data_inicio: meta.today,
          data_entrega_prevista: due.toISOString().slice(0, 10),
          status: Object.keys(meta.statuses)[0],
          pago: false,
          valor: "",
          observacoes: "",
        },
  );
  const initial = useRef(form);
  const dirty = JSON.stringify(initial.current) !== JSON.stringify(form);
  const close = () => {
    if (!busy && (!dirty || window.confirm("Descartar alterações no pedido?"))) onClose();
  };
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [deleting, setDeleting] = useState(false);
  const value = (key) => ({
    value: form[key] ?? "",
    onChange: (e) => setForm({ ...form, [key]: e.target.value }),
  });

  async function perform(remove = false, documents = false) {
    setError("");
    setBusy(true);
    try {
      const base = order ? "orders/" + order.id : "orders";
      const saved = await api(remove ? base + "/delete" : base, remove ? {} : form);
      await onSave(remove ? "Pedido excluído" : order ? "Pedido atualizado" : "Pedido cadastrado");
      if (documents) onDocuments(saved);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <dialog
      className="drawer"
      ref={dialog}
      aria-labelledby="order-title"
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
    >
      <div className="drawer-head">
        <div>
          <h2 id="order-title">{order?.aluno || "Novo pedido"}</h2>
          <p>{order ? "Pedido #" + order.id + " · " + order.servico : "Cadastre um serviço de estágio."}</p>
        </div>
        <button autoFocus className="icon-button" aria-label="Fechar painel" onClick={close}>
          <Icon name="close" />
        </button>
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          perform();
        }}
      >
        <div className="drawer-body">
          {order && (
            <div className="drawer-shortcut">
              <div>
                <strong>Documentos do estágio</strong>
                <p>Abra ou retome o preenchimento deste pedido.</p>
              </div>
              <Button
                icon="arrow"
                disabled={busy}
                onClick={(e) => {
                  if (e.currentTarget.form.reportValidity())
                    dirty ? perform(false, true) : onDocuments(order);
                }}
              >
                {dirty ? "Salvar e abrir" : "Abrir"}
              </Button>
            </div>
          )}
          <div className="form-grid">
            <Field label="Aluno" full>
              <input list="students" required {...value("aluno")} />
              <datalist id="students">
                {meta.students.map((item) => (
                  <option key={item.RA_ALUNO} value={item.NOME_ALUNO}>
                    {item.RA_ALUNO}
                  </option>
                ))}
              </datalist>
            </Field>
            <Field label="Curso">
              <input required list="course-list" {...value("curso")} />
              <datalist id="course-list">
                {Object.keys(meta.courses).map((c) => (
                  <option key={c}>{c}</option>
                ))}
              </datalist>
            </Field>
            <Field label="Serviço">
              <input required placeholder="Ex. Relatório, plano e termo" {...value("servico")} />
            </Field>
            <Field label="Data de início">
              <input required type="date" {...value("data_inicio")} />
            </Field>
            <Field label="Entrega prevista">
              <input required type="date" {...value("data_entrega_prevista")} />
            </Field>
            <Field label="Status do pedido">
              <select {...value("status")}>
                {Object.entries(meta.statuses).map(([key, name]) => (
                  <option key={key} value={key}>
                    {name}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Valor (R$)">
              <input min="0" step="0.01" type="number" {...value("valor")} />
            </Field>
            <label className="check full">
              <input
                type="checkbox"
                checked={form.pago}
                onChange={(e) =>
                  setForm({ ...form, pago: e.target.checked, paid_at: form.paid_at || meta.today })
                }
              />
              Pagamento confirmado
            </label>
            {form.pago && (
              <Field label="Recebido em" full>
                <input
                  type="date"
                  max={meta.today}
                  required={!order?.pago || !!meta.payments[order.id]}
                  {...value("paid_at")}
                />
                {!form.paid_at && <small>Sem data, este pagamento fica fora dos totais mensais.</small>}
              </Field>
            )}
            <Field label="Observações" full>
              <textarea rows="4" {...value("observacoes")} />
            </Field>
          </div>
          <ErrorMessage text={error} />
          {deleting && (
            <div className="notice error">
              <p>Excluir o pedido de {order.aluno}?</p>
              <div className="actions">
                <Button disabled={busy} onClick={() => setDeleting(false)}>
                  Cancelar
                </Button>
                <Button kind="danger" disabled={busy} onClick={() => perform(true)}>
                  Confirmar exclusão
                </Button>
              </div>
            </div>
          )}
        </div>
        <div className="drawer-footer">
          {order && (
            <Button kind="text danger-text" onClick={() => setDeleting(true)}>
              Excluir pedido
            </Button>
          )}
          <Button kind="primary" type="submit" icon="check" disabled={busy}>
            {busy ? "Salvando…" : "Salvar pedido"}
          </Button>
        </div>
      </form>
    </dialog>
  );
}
