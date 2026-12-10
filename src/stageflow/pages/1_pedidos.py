"""Painel de controle de pedidos: consulta rápida de aluno, pagamento e prazo."""

from __future__ import annotations

from datetime import date, timedelta
from html import escape
import os

import streamlit as st

from stageflow.orders import STATUS_LABELS, STATUSES, Order, OrdersRepository
from stageflow.repository import DEFAULT_DATABASE
from stageflow.ui_chrome import apply_workspace_style, workspace_header

st.set_page_config(page_title="Pedidos · StageFlow", page_icon="🗂️", layout="wide")
apply_workspace_style()


@st.cache_resource
def _repository(database: str) -> OrdersRepository:
    return OrdersRepository(database)


def _status_badge(order: Order) -> tuple[str, str]:
    if order.atrasado:
        return "late", f"Atrasado há {abs(order.dias_restantes)} d"
    if order.status == "concluido":
        return "complete", "Concluído"
    if order.dias_restantes == 0:
        return "soon", "Vence hoje"
    if 0 < order.dias_restantes <= 2:
        return "soon", f"Vence em {order.dias_restantes} d"
    return "open", order.status_label


workspace_header("Pedidos de estágio", "Acompanhe prazos e pagamentos ou abra uma demanda para continuar o trabalho.")

database = os.getenv("STAGEFLOW_DATABASE", str(DEFAULT_DATABASE))
repository = _repository(database)
if st.session_state.pop("order_created", False):
    st.success("Pedido cadastrado.")

filtro_col1, filtro_col2, filtro_col3 = st.container(key="sf_order_filters").columns(
    [2, 1.25, 1], vertical_alignment="bottom",
)
busca_aluno = filtro_col1.text_input("Buscar aluno", placeholder="Nome do aluno")
filtro_status = filtro_col2.selectbox(
    "Status",
    ("todos",) + STATUSES,
    format_func=lambda item: "Todos" if item == "todos" else STATUS_LABELS[item],
)
somente_atrasados = filtro_col3.checkbox("Só atrasados")

pedidos = repository.list(
    status=None if filtro_status == "todos" else filtro_status,
    aluno=busca_aluno or None,
    somente_atrasados=somente_atrasados,
)

form_generation = st.session_state.get("order_form_generation", 0)
with st.expander("Novo pedido"):
    with st.form(f"novo_pedido_{form_generation}"):
        col1, col2 = st.columns(2)
        aluno = col1.text_input("Aluno *")
        curso = col2.text_input("Curso *")
        servico = st.text_input("Serviço solicitado *", placeholder="Relatório + plano + termo")
        col3, col4 = st.columns(2)
        data_inicio = col3.date_input("Data de início", value=date.today(), format="DD/MM/YYYY")
        data_entrega = col4.date_input(
            "Entrega prevista", value=date.today() + timedelta(days=7), format="DD/MM/YYYY",
        )
        col5, col6 = st.columns(2)
        status = col5.selectbox(
            "Status", STATUSES, format_func=lambda item: STATUS_LABELS[item],
        )
        pago = col6.checkbox("Pagamento confirmado")
        valor = st.number_input("Valor (opcional)", min_value=0.0, step=10.0, format="%.2f")
        observacoes = st.text_area("Observações", height=80)
        enviado = st.form_submit_button("Salvar pedido", type="primary")
        if enviado:
            if not aluno.strip() or not curso.strip() or not servico.strip():
                st.error("Preencha aluno, curso e serviço.")
            elif data_entrega < data_inicio:
                st.error("A entrega prevista não pode ser antes do início.")
            else:
                repository.create(
                    Order(
                        id=None,
                        aluno=aluno,
                        curso=curso,
                        servico=servico,
                        data_inicio=data_inicio,
                        data_entrega_prevista=data_entrega,
                        status=status,
                        pago=pago,
                        valor=valor or None,
                        observacoes=observacoes,
                    )
                )
                st.session_state.order_created = True
                st.session_state.order_form_generation = form_generation + 1
                st.rerun()

if not pedidos:
    st.info(
        "Nenhum pedido corresponde a esses filtros. Ajuste a busca ou o status."
        if busca_aluno.strip() or filtro_status != "todos" or somente_atrasados
        else "Você ainda não tem pedidos. Abra Novo pedido para cadastrar o primeiro."
    )
else:
    metric_col1, metric_col2, metric_col3 = st.container(key="sf_order_metrics").columns(3)
    metric_col1.metric("Pedidos exibidos", len(pedidos))
    metric_col2.metric("Atrasados", sum(item.atrasado for item in pedidos))
    metric_col3.metric("Aguardando pagamento", sum(not item.pago for item in pedidos))

for order in pedidos:
    with st.container(border=True, key=f"sf_order_card_{order.id}"):
        head_col, status_col = st.columns([3, 2])
        with head_col:
            st.markdown(f'<strong class="sf-order-title">{escape(order.aluno)}</strong>', unsafe_allow_html=True)
            st.caption(f"{order.curso} · {order.servico}")
        with status_col:
            state, badge = _status_badge(order)
            st.markdown(f'<span class="sf-order-status {state}">{escape(badge)}</span>', unsafe_allow_html=True)
            st.caption(f"Entrega: {order.data_entrega_prevista:%d/%m/%Y} · Início: {order.data_inicio:%d/%m/%Y}")

        production, payment = st.columns(2)
        novo_status = production.selectbox(
            "Status do pedido",
            STATUSES,
            index=STATUSES.index(order.status),
            format_func=lambda item: STATUS_LABELS[item],
            key=f"status_{order.id}",
        )
        if novo_status != order.status:
            repository.set_status(order.id, novo_status)
            st.rerun()

        pago_novo = payment.checkbox("Pagamento confirmado", value=order.pago, key=f"pago_{order.id}")
        if pago_novo != order.pago:
            repository.set_paid(order.id, pago_novo)
            st.rerun()
        if order.valor is not None:
            value = f"{order.valor:,.2f}".translate(str.maketrans(",.", ".,"))
            payment.caption(f"Valor: R$ {value}")
        if order.observacoes:
            st.caption(f"Observações: {order.observacoes}")

        open_col, more_col = st.columns([3, 2])
        if open_col.button("Abrir demanda e documentos", key=f"open_{order.id}", type="primary"):
            st.session_state.sf_requested_order = order.id
            st.switch_page("ui.py")
        with more_col.popover("Mais ações"):
            st.text(f"Excluir o pedido de {order.aluno}?")
            if st.button("Confirmar exclusão", key=f"del_{order.id}"):
                repository.delete(order.id)
                st.rerun()
