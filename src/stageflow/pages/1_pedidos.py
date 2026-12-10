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


def _deadline_badge(order: Order) -> tuple[str, str]:
    if order.status == "concluido":
        return "", ""
    days = order.dias_restantes
    if days < 0:
        overdue = abs(days)
        return "late", f"{overdue} dia em atraso" if overdue == 1 else f"{overdue} dias em atraso"
    if days == 0:
        return "soon", "Vence hoje"
    if days <= 2:
        return "soon", f"Vence em {days} dia" if days == 1 else f"Vence em {days} dias"
    return "", ""


def _order_details(order: Order, repository: OrdersRepository) -> None:
    with st.expander("Detalhes e edição", key=f"order_details_{order.id}"):
        st.caption(f"Início em {order.data_inicio:%d/%m/%Y}")
        if order.observacoes:
            st.text(order.observacoes)
        production, payment = st.columns(2, vertical_alignment="bottom")
        novo_status = production.selectbox(
            "Status do pedido",
            STATUSES,
            index=STATUSES.index(order.status),
            format_func=STATUS_LABELS.__getitem__,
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

        with st.popover("Excluir pedido"):
            st.text(f"Excluir o pedido de {order.aluno}?")
            if st.button("Confirmar exclusão", key=f"del_{order.id}"):
                repository.delete(order.id)
                st.rerun()


def _render_order(order: Order, repository: OrdersRepository) -> None:
    state, urgency = _deadline_badge(order)
    badge = f'<span class="sf-order-status {state}">{escape(urgency)}</span>' if urgency else ""
    payment = "Pagamento confirmado" if order.pago else "Pagamento pendente"
    due = order.data_entrega_prevista
    with st.container(key=f"sf_order_row_{order.id}"):
        st.markdown(
            '<div class="sf-order-summary">'
            f'<div><h3>{escape(order.aluno)}</h3>'
            f'<p>{escape(order.curso)} · {escape(order.servico)}</p></div>'
            f'<div><strong>Entrega <time datetime="{due.isoformat()}">{due:%d/%m/%Y}</time></strong>'
            f'{badge}</div>'
            f'<div><strong>{escape(order.status_label)}</strong><p>{payment}</p></div>'
            '</div>',
            unsafe_allow_html=True,
        )
        if st.button("Abrir demanda", key=f"open_{order.id}"):
            st.session_state.sf_requested_order = order.id
            st.switch_page("ui.py")
        _order_details(order, repository)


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
        st.caption("Preencha os campos marcados com * para cadastrar o pedido.")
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
        "Nenhum pedido encontrado. Ajuste os filtros de aluno, status ou atraso."
        if busca_aluno.strip() or filtro_status != "todos" or somente_atrasados
        else "Você ainda não tem pedidos. Abra Novo pedido para cadastrar o primeiro."
    )
else:
    st.header("Fila de entregas", anchor=False)
    metric_col1, metric_col2, metric_col3 = st.container(key="sf_order_metrics").columns(3)
    metric_col1.metric("Pedidos exibidos", len(pedidos))
    metric_col2.metric("Atrasados", sum(item.atrasado for item in pedidos))
    metric_col3.metric("Pagamento pendente", sum(not item.pago for item in pedidos))

for order in pedidos:
    _render_order(order, repository)
