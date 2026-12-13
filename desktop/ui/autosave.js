import { useEffect, useRef, useState } from "react";
import { api } from "./shared";

export function useAutosave(draft, setDraft, reload, guard, busy) {
  const latest = useRef(draft);
  const last = useRef(draft);
  const id = useRef(draft.id);
  const queue = useRef(Promise.resolve());
  const [status, setStatus] = useState(draft.id ? "Salvo" : "");
  const [failure, setFailure] = useState("");
  latest.current = draft;

  function save(data, force = false) {
    const task = queue.current.then(async () => {
      if (last.current === data && !force) return;
      setStatus("Salvando…");
      const result = await api("drafts", { ...data, id: id.current });
      id.current = result.id;
      last.current = data;
      if (latest.current === data && !data.id) {
        const next = { ...data, id: result.id };
        last.current = next;
        setDraft(next);
      }
      setFailure("");
      setStatus("Salvo às " + new Date().toLocaleTimeString("pt-BR"));
      await reload();
    });
    queue.current = task.catch((err) => {
      setFailure(err.message);
      setStatus("Não salvo");
    });
    return task;
  }

  useEffect(() => {
    if (draft.stage === "done" || last.current === draft) return;
    setStatus("Alterações pendentes");
    const timer = setTimeout(() => save(draft), 550);
    const prevent = (event) => {
      if (latest.current !== last.current) {
        event.preventDefault();
        event.returnValue = true;
      }
    };
    window.addEventListener("beforeunload", prevent);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("beforeunload", prevent);
    };
  }, [draft]);

  async function flush() {
    if (draft.stage !== "done") await save(draft);
    return { ...draft, id: id.current };
  }
  useEffect(() => {
    guard.current = async () => {
      if (busy) throw new Error("Aguarde a operação terminar.");
      await flush();
    };
    return () => {
      guard.current = null;
    };
  });
  return { status, failure, save, flush };
}
