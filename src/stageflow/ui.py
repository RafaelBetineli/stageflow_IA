"""Interface local do StageFlow construída com Streamlit."""

from __future__ import annotations

import csv
from datetime import date, datetime, time
from html import escape
from io import BytesIO, StringIO
import os
from pathlib import Path
from urllib.parse import quote
from zipfile import ZIP_DEFLATED, ZipFile

import streamlit as st

from stageflow.academics import (
    AcademicRules,
    ModuleDefinition,
    max_activities,
    min_activities,
)
from stageflow.activity_suggestions import ActivitySuggestionService
from stageflow.activities import (
    ActivityAllocator,
    ActivityAllocation,
    activity_document_fields,
    build_activity_prompt,
)
from stageflow.documents import DEFAULT_OUTPUT
from stageflow.drafts import DraftRepository, STATE_KEYS, STATE_PREFIXES
from stageflow.extraction import OllamaClient, OllamaError
from stageflow.fields import (
    FIELD_BY_KEY,
    GROUPS,
    REQUIRED_FIELDS,
    FieldDefinition,
    fields_for_group,
)
from stageflow.models import AnalysisResult, FieldEvidence, ValidationIssue
from stageflow.orders import OrdersRepository
from stageflow.repository import (
    COMPANY_FIELDS,
    DEFAULT_DATABASE,
    LocalRepository,
    normalize_cnpj,
)
from stageflow.scheduling import (
    HolidayProvider,
    ScheduleCalculator,
    ScheduleResult,
    WEEKDAY_NAMES,
    attendance_rows,
    format_decimal_hours,
    schedule_fields,
)
from stageflow.ui_chrome import apply_workspace_style, workspace_header
from stageflow.workflow import StageFlow


st.set_page_config(
    page_title="StageFlow",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="collapsed",
)

apply_workspace_style()

ACADEMIC_RULES = AcademicRules()
SCHEDULE_CALCULATOR = ScheduleCalculator()
HOLIDAY_PROVIDER = HolidayProvider()
ACTIVITY_ALLOCATOR = ActivityAllocator()

AREA_OPTIONS = {
    "Farmácia": ("Drogaria", "Hospitalar", "Manipulação", "Controle de qualidade"),
    "Biomedicina": ("Estética",),
}


def _initialize() -> None:
    defaults = {
        "sf_stage": "input",
        "sf_message": "",
        "sf_analysis": None,
        "sf_data": {},
        "sf_manual_fields": set(),
        "sf_generated": (),
        "sf_pending_history": None,
        "sf_history_error": "",
        "sf_draft_id": None,
        "sf_order_id": None,
        "sf_order_context": {},
        "sf_confirmed": None,
        "sf_review_snapshot": None,
        "sf_overwrite": False,
        "sf_course": "Farmácia",
        "sf_kind": "Regular",
        "sf_dp_module": "Módulo I",
        "sf_area": "Drogaria",
        "sf_start_date": date.today(),
        "sf_manual_exclusions": "",
        "sf_activity_text": "",
        "sf_allocations": (),
        "sf_schedule": None,
        "sf_notice": "",
        "sf_selected_model": os.getenv("STAGEFLOW_OLLAMA_MODEL", "qwen3:8b"),
        "sf_ollama_busy": False,
        "sf_activity_request": None,
        "sf_activity_suggestions": (),
        "sf_activity_suggestion_context": None,
        "sf_activity_error": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _reset() -> None:
    for key in tuple(st.session_state):
        if key.startswith("sf_"):
            del st.session_state[key]
    _initialize()


@st.cache_data(ttl=10, show_spinner=False)
def _available_models(base_url: str) -> tuple[tuple[str, ...], str | None]:
    try:
        return OllamaClient(base_url=base_url, timeout_seconds=5).list_models(), None
    except OllamaError as error:
        return (), str(error)


@st.cache_resource(show_spinner=False)
def _local_repository(database_path: str) -> LocalRepository:
    return LocalRepository(database_path)


def _repository() -> LocalRepository:
    database = os.getenv("STAGEFLOW_DATABASE", str(DEFAULT_DATABASE))
    return _local_repository(database)


def _header() -> None:
    current = st.session_state.sf_stage
    heading, description = {
        "input": ("Documentos de estágio", "Use a mensagem do aluno para preparar o relatório, o plano e o termo em Word."),
        "review": ("Revisar dados do aluno", "Confira o que foi identificado e complete as informações que faltam."),
        "complete": ("Preparar documentos", "Complete empresa, calendário e atividades antes da revisão final."),
        "done": ("Documentos gerados", "Baixe os arquivos para revisar e concluir a redação acadêmica no Word."),
    }[current]
    workspace_header(heading, description, show_drafts=True)
    data = st.session_state.sf_data
    order_id = st.session_state.sf_order_id
    if current != "input" or order_id is not None:
        order = st.session_state.sf_order_context
        name = data.get("NOME_ALUNO") or order.get("NOME_ALUNO") or "Aluno ainda não identificado"
        course = data.get("CURSO") or order.get("CURSO") or st.session_state.sf_course
        context = [course]
        if current in ("complete", "done"):
            context[0] = st.session_state.sf_course
            try:
                if st.session_state.sf_kind == "DP":
                    module = st.session_state.get(
                        f"sf_dp_module_{context[0].casefold()}", "Módulo I",
                    )
                    definition = ACADEMIC_RULES.for_module(context[0], module)
                else:
                    definition = ACADEMIC_RULES.regular(context[0], data.get("SEMESTRE", ""))
                context.append(definition.module)
            except ValueError:
                pass
        elif data.get("SEMESTRE"):
            context.append(data["SEMESTRE"])
        if order_id is not None:
            context.append(f"Pedido #{order_id} · salvamento automático")
        st.markdown(
            f'<div class="sf-context"><strong>{escape(name)}</strong>'
            f'<span class="sf-context-meta">{escape(" · ".join(context))}</span></div>',
            unsafe_allow_html=True,
        )
    stages = (
        ("input", "Mensagem"),
        ("review", "Dados recebidos"),
        ("complete", "Complementação"),
        ("done", "Documentos"),
    )
    current_index = next(index for index, (key, _) in enumerate(stages) if key == current)
    steps = []
    for index, (key, label) in enumerate(stages):
        completed = index < current_index
        status = "active" if key == current else "complete" if completed else ""
        caption = "Etapa atual" if key == current else "Concluída" if completed else ""
        number = str(index + 1)
        aria = ' aria-current="step"' if key == current else ""
        steps.append(
            f'<li class="sf-step {status}"{aria}><span class="sf-step-number" aria-hidden="true">{number}</span>'
            f'<div><strong>{label}</strong>{f"<small>{caption}</small>" if caption else ""}</div></li>'
        )
    st.markdown(
        '<ol class="sf-steps" aria-label="Etapas do preenchimento">' + "".join(steps) + "</ol>",
        unsafe_allow_html=True,
    )


def _panel_title(title: str) -> None:
    st.markdown(f'<h4 class="sf-panel-title">{escape(title)}</h4>', unsafe_allow_html=True)


def _mark_manual(key: str) -> None:
    st.session_state.sf_manual_fields.add(key)
    widget = _widget_key(key)
    if widget in st.session_state:
        st.session_state.sf_data[key] = str(st.session_state[widget]).strip()


def _widget_key(field_key: str) -> str:
    return f"sf_field_{field_key}"


def _initialize_field_widgets(data: dict[str, str]) -> None:
    st.session_state.sf_data = {
        key: str(data.get(key, "")).strip() for key in FIELD_BY_KEY
    }
    for key in FIELD_BY_KEY:
        st.session_state[_widget_key(key)] = st.session_state.sf_data[key]


def _ensure_field_widget(key: str) -> None:
    widget = _widget_key(key)
    # `sf_data` é a fonte permanente. O Streamlit pode limpar chaves de widgets
    # que deixam de ser exibidos ao mudar de etapa; recriamos a chave sempre
    # antes de renderizar o campo.
    st.session_state[widget] = str(st.session_state.sf_data.get(key, ""))


def _set_field(key: str, value: object) -> None:
    formatted = str(value).strip()
    st.session_state.sf_data[key] = formatted
    widget = _widget_key(key)
    if widget in st.session_state:
        st.session_state[widget] = formatted


def _current_data() -> dict[str, str]:
    current = {
        key: str(st.session_state.sf_data.get(key, "")).strip()
        for key in FIELD_BY_KEY
    }
    st.session_state.sf_data = current
    return current


def _prepare_planner(data: dict[str, str]) -> None:
    course = str(data.get("CURSO", "")).strip()
    if course in ACADEMIC_RULES.COURSES:
        st.session_state.sf_course = course
    area = str(data.get("AREA_ESTAGIO", "")).strip()
    if area in AREA_OPTIONS[st.session_state.sf_course]:
        st.session_state.sf_area = area
    combined_dp = f"{data.get('DEPENDENCIA', '')} {data.get('SEMESTRE', '')}".casefold()
    if "dp" in combined_dp:
        st.session_state.sf_kind = "DP"
    informed_start = str(data.get("DATA_INICIO_ESTAGIO", "")).strip()
    try:
        st.session_state.sf_start_date = datetime.strptime(informed_start, "%d/%m/%Y").date()
    except ValueError:
        pass


def _issues_by_key(issues: tuple[ValidationIssue, ...]) -> dict[str, list[ValidationIssue]]:
    grouped: dict[str, list[ValidationIssue]] = {}
    for issue in issues:
        if issue.key:
            grouped.setdefault(issue.key, []).append(issue)
    return grouped


def _field_help(key: str, analysis: AnalysisResult) -> str | None:
    if key in st.session_state.sf_manual_fields:
        return "Editado manualmente nesta revisão."
    evidence = analysis.extraction.evidence.get(key)
    if not evidence:
        return None
    method = "regras" if evidence.method == "regra" else "IA local"
    return f"Identificado por {method}. Origem: {evidence.source}"


def _render_field(
    definition: FieldDefinition,
    analysis: AnalysisResult,
    issues_by_key,
    *,
    show_messages: bool = True,
) -> None:
    _ensure_field_widget(definition.key)
    field_issues = issues_by_key.get(definition.key, [])
    optional = " (opcional)" if not definition.required else ""
    st.text_input(
        f"{definition.label}{optional}",
        key=_widget_key(definition.key),
        help=_field_help(definition.key, analysis),
        on_change=_mark_manual,
        args=(definition.key,),
    )
    if show_messages:
        for issue in field_issues:
            if issue.severity == "erro":
                st.error(issue.message)
            else:
                st.warning(issue.message)


def _show_input() -> None:
    base_url = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    models, ollama_error = _available_models(base_url)
    with st.container(key="sf_intake_layout"):
        left, right = st.columns([2, 1], gap="medium")
    with left, st.container(border=True, key="sf_intake"):
        st.header("Importar mensagem", anchor=False)
        st.text_area(
            "Mensagem do aluno",
            key="sf_message",
            height=230,
            placeholder="Cole a mensagem como chegou no WhatsApp…",
        )
        if ollama_error or not models:
            st.caption("Ollama indisponível. Os dados serão identificados pelas regras locais.")
            use_ai = st.toggle("Usar IA local", value=False, disabled=True)
            model = "qwen3:8b"
        else:
            with st.expander("Configurar IA local"):
                use_ai = st.toggle("Usar IA local", value=True)
                default_index = models.index("qwen3:8b") if "qwen3:8b" in models else 0
                model = st.selectbox("Modelo", models, index=default_index, disabled=not use_ai)
        identify = st.button(
            "Identificar e organizar", type="primary", width="stretch",
            disabled=st.session_state.sf_ollama_busy,
        )
        feedback = st.empty()
    with right, st.container(key="sf_output_guide"):
        st.header("Arquivos gerados", anchor=False)
        st.markdown(
            '<ul class="sf-output-list">'
            '<li><strong>Relatório de estágio</strong><span>Dados do aluno e ficha de frequência</span></li>'
            '<li><strong>Plano de estágio</strong><span>Atividades e distribuição de horas</span></li>'
            '<li><strong>Termo de compromisso</strong><span>Dados das partes e período do estágio</span></li>'
            '</ul>',
            unsafe_allow_html=True,
        )
        st.caption("Dados e rascunhos ficam neste computador. Os três arquivos saem em formato .docx.")
    if identify:
        if not st.session_state.sf_message.strip():
            feedback.error("Cole a mensagem do aluno para continuar.")
            return
        with feedback.container(), st.spinner("Organizando as informações..."):
            analysis = StageFlow.ollama(model).analyze(
                st.session_state.sf_message,
                use_ai=use_ai,
                model=model,
            )
        for key, value in st.session_state.sf_order_context.items():
            if value and not analysis.extraction.fields.get(key):
                analysis.extraction.fields[key] = value
                analysis.extraction.evidence[key] = FieldEvidence(key, value, "Cadastro do pedido", "manual")
        st.session_state.sf_analysis = analysis
        st.session_state.sf_selected_model = model
        st.session_state.sf_data = analysis.extraction.fields.copy()
        st.session_state.sf_manual_fields = set()
        _initialize_field_widgets(st.session_state.sf_data)
        _prepare_planner(st.session_state.sf_data)
        st.session_state.sf_stage = "review"
        st.rerun()


def _show_review() -> None:
    analysis: AnalysisResult = st.session_state.sf_analysis
    current = _current_data()
    all_issues = StageFlow().validate(current)
    student_keys = {
        definition.key for definition in FIELD_BY_KEY.values() if definition.origin == "aluno"
    }
    issues = tuple(issue for issue in all_issues if issue.key in student_keys)
    grouped_issues = _issues_by_key(issues)
    student_required = tuple(
        definition
        for definition in FIELD_BY_KEY.values()
        if definition.origin == "aluno" and definition.required
    )
    missing = sum(
        not current.get(definition.key, "").strip()
        for definition in student_required
    )
    invalid_fields = {issue.key for issue in issues if issue.severity == "erro"}
    warning_fields = {issue.key for issue in issues if issue.severity == "atencao"}
    columns = st.container(key="sf_review_metrics").columns(3)
    columns[0].metric("Obrigatórios preenchidos", f"{len(student_required) - missing}/{len(student_required)}")
    columns[1].metric("Campos a corrigir", len(invalid_fields))
    columns[2].metric("Campos com avisos", len(warning_fields))
    extraction = analysis.extraction
    if extraction.ai_error:
        st.warning(f"A identificação por IA não foi concluída: {extraction.ai_error}")
    if extraction.duplicates:
        st.warning("Campos repetidos: " + ", ".join(extraction.duplicates) + ".")
    if extraction.ai_notes:
        with st.expander(f"Sugestões recusadas ({len(extraction.ai_notes)})"):
            for note in extraction.ai_notes:
                st.write(f"- {note}")
    if extraction.unrecognized_lines:
        with st.expander(f"Trechos não reconhecidos ({len(extraction.unrecognized_lines)})"):
            st.code("\n".join(extraction.unrecognized_lines), language=None)
    group_tabs = []
    for group_key, group_label in GROUPS:
        definitions = tuple(
            item for item in fields_for_group(group_key) if item.origin == "aluno"
        )
        if definitions:
            group_tabs.append((group_label, definitions))
    tab_labels = []
    for label, definitions in group_tabs:
        pending = sum(item.key in invalid_fields for item in definitions)
        tab_labels.append(f"{label} ({pending})" if pending else label)
    if invalid_fields:
        st.caption("O número ao lado de cada aba indica quantos campos precisam ser corrigidos.")
    tabs = st.tabs(tab_labels)
    for tab, (_, definitions) in zip(tabs, group_tabs):
        with tab:
            display_columns = st.columns(2, gap="large")
            for index, definition in enumerate(definitions):
                with display_columns[index % 2]:
                    _render_field(definition, analysis, grouped_issues)
    st.divider()
    left, right = st.columns([1, 1.7])
    with left:
        if st.button("Voltar à mensagem", width="stretch"):
            st.session_state.sf_stage = "input"
            st.rerun()
    with right:
        if st.button("Continuar para complementação", type="primary", width="stretch"):
            st.session_state.sf_data = _current_data()
            st.session_state.sf_stage = "complete"
            st.rerun()


def _company_section(analysis: AnalysisResult, repository: LocalRepository) -> None:
    st.subheader("1. Empresa pelo CNPJ")
    _ensure_field_widget("CNPJ")
    cnpj = st.text_input(
        "CNPJ da empresa",
        key=_widget_key("CNPJ"),
        on_change=_mark_manual,
        args=("CNPJ",),
    )
    digits = normalize_cnpj(cnpj)
    actions = st.columns([1, 1, 1.4])
    with actions[0]:
        load = st.button("Buscar no cadastro local", width="stretch")
    with actions[1]:
        url = (
            "https://solucoes.receita.fazenda.gov.br/Servicos/cnpjreva/"
            f"Cnpjreva_Solicitacao.asp?cnpj={quote(digits)}"
        )
        st.link_button("Abrir consulta oficial", url, width="stretch")
    with actions[2]:
        st.caption(f"CNPJ consultado: {digits}" if len(digits) == 14 else "Confira o CNPJ recebido antes de consultar.")
    if load:
        company = repository.company(cnpj)
        if company:
            for key, value in company.items():
                if key in FIELD_BY_KEY:
                    st.session_state.sf_data[key] = value
                    # O CNPJ já foi renderizado acima; alterar a chave do widget
                    # neste ponto causa erro no Streamlit. A consulta usa o mesmo
                    # CNPJ informado, então basta atualizar os demais campos.
                    if key != "CNPJ":
                        st.session_state[_widget_key(key)] = value
            st.session_state.sf_notice = "Empresa carregada do cadastro local."
            st.rerun()
        else:
            st.warning("Esse CNPJ ainda não está no cadastro local.")
    issues = _issues_by_key(StageFlow().validate(_current_data()))
    columns = st.columns(2, gap="large")
    definitions = tuple(FIELD_BY_KEY[key] for key in COMPANY_FIELDS)
    for index, definition in enumerate(definitions):
        with columns[index % 2]:
            _render_field(definition, analysis, issues, show_messages=False)
    if st.button("Salvar ou atualizar empresa", width="stretch"):
        try:
            repository.save_company(_current_data())
        except ValueError as error:
            st.error(str(error))
        else:
            st.success("Empresa salva localmente para os próximos estágios.")


def _academic_section() -> ModuleDefinition | None:
    st.subheader("2. Curso, módulo e área")
    columns = st.columns(3, gap="large")
    with columns[0]:
        course = st.selectbox("Curso", ACADEMIC_RULES.COURSES, key="sf_course")
    with columns[1]:
        kind = st.radio("Situação", ("Regular", "DP"), horizontal=True, key="sf_kind")
    with columns[2]:
        _ensure_field_widget("SEMESTRE")
        semester = st.text_input(
            "Semestre informado pelo aluno",
            key=_widget_key("SEMESTRE"),
            on_change=_mark_manual,
            args=("SEMESTRE",),
        )
    options = AREA_OPTIONS[course]
    if st.session_state.sf_area not in options:
        st.session_state.sf_area = options[0]
    area = st.selectbox("Área do estágio", options, key="sf_area")
    definition: ModuleDefinition | None = None
    if kind == "Regular":
        try:
            definition = ACADEMIC_RULES.regular(course, semester)
        except ValueError as error:
            st.warning(str(error))
            st.caption("Se for uma dependência, selecione DP e informe o módulo correto.")
        if definition:
            st.text_input(
                "Módulo calculado",
                value=definition.module,
                disabled=True,
                help="Definido automaticamente pelo curso e semestre.",
            )
    else:
        modules = ACADEMIC_RULES.modules_for_course(course)
        module_names = tuple(item.module for item in modules)
        module_state_key = f"sf_dp_module_{course.casefold()}"
        if (
            module_state_key not in st.session_state
            or st.session_state[module_state_key] not in module_names
        ):
            st.session_state[module_state_key] = module_names[0]
        selected = st.selectbox(
            "Módulo da DP",
            module_names,
            key=module_state_key,
            help="Escolha o módulo da dependência, independentemente do semestre atual.",
        )
        definition = ACADEMIC_RULES.for_module(course, selected)
    _set_field("CURSO", course)
    _set_field("AREA_ESTAGIO", area)
    _set_field("DEPENDENCIA", "Sim" if kind == "DP" else "Não")
    role = (
        "Biomédico responsável técnico"
        if course == "Biomedicina"
        else "Farmacêutico responsável técnico"
    )
    _set_field("CARGO_REPRESENTANTE", role)
    st.text_input(
        "Cargo do responsável técnico (calculado)",
        value=role,
        disabled=True,
        help="Preenchido automaticamente pelo curso e atualizado quando você muda o curso.",
    )
    _set_field("MODULO_ESTAGIO", definition.module if definition else "")
    _set_field("CARGA_HORARIA", f"{definition.hours} horas" if definition else "")
    metrics = st.container(key="sf_academic_metrics").columns(3)
    metrics[0].metric("Módulo", definition.module if definition else "—")
    metrics[1].metric("Carga obrigatória", f"{definition.hours}h" if definition else "—")
    metrics[2].metric("Tipo", kind)
    return definition


def _parse_manual_exclusions(value: str) -> tuple[dict[date, str], tuple[str, ...]]:
    exclusions: dict[date, str] = {}
    errors: list[str] = []
    for line_number, raw_line in enumerate(value.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        raw_date, separator, raw_reason = line.partition("-")
        try:
            day = datetime.strptime(raw_date.strip(), "%d/%m/%Y").date()
        except ValueError:
            errors.append(f"Linha {line_number}: use DD/MM/AAAA - motivo.")
            continue
        exclusions[day] = raw_reason.strip() if separator and raw_reason.strip() else "Exclusão manual"
    return exclusions, tuple(errors)

def _invalidate_schedule() -> None:
    st.session_state.sf_schedule = None
    st.session_state.sf_confirmed = False
    st.session_state.sf_review_snapshot = None

    for key in (
        "DATA_INICIO_ESTAGIO",
        "DATA_FIM_ESTAGIO",
        "CARGA_HORARIA",
        "CARGA_SEMANAL",
        "DIAS_ESTAGIO",
        "HORARIO_ESTAGIO",
        "QTD_DIAS",
    ):
        _set_field(key, "")


def _schedule_section(definition: ModuleDefinition | None) -> ScheduleResult | None:
    st.subheader("3. Calendário automático")
    st.write("Informe apenas a data inicial. O padrão é segunda a sexta, das 08h00 às 14h00.")
    start = st.date_input("Data inicial desejada", key="sf_start_date", format="DD/MM/YYYY")
    with st.expander("Ajustar horário ou calendário"):
        times = st.columns(2)
        with times[0]:
            start_time = st.time_input(
                "Horário inicial",
                value=time(8, 0),
                key="sf_start_time_v2",
                step=1800,
            )
        with times[1]:
            end_time = st.time_input(
                "Horário final",
                value=time(14, 0),
                key="sf_end_time_v2",
                step=1800,
            )
        selected_days = st.multiselect(
            "Dias trabalhados",
            WEEKDAY_NAMES,
            default=WEEKDAY_NAMES[:5],
            key="sf_working_days_v2",
        )
        st.text_area(
            "Feriados municipais ou outras datas sem expediente",
            key="sf_manual_exclusions",
            placeholder="20/11/2026 - Feriado municipal\n24/12/2026 - Empresa fechada",
            help="Informe uma data por linha. Feriados nacionais e estaduais são sugeridos automaticamente.",
        )
    if not definition:
        _invalidate_schedule()
        st.info("Defina primeiro um módulo válido para calcular o calendário.")
        return None
    working_weekdays = tuple(index for index, name in enumerate(WEEKDAY_NAMES) if name in selected_days)
    state = str(st.session_state.get(_widget_key("ESTADO_EMPRESA"), "")).strip()
    try:
        automatic_holidays = HOLIDAY_PROVIDER.for_years(range(start.year, start.year + 3), state)
    except (KeyError, ValueError) as error:
        automatic_holidays = HOLIDAY_PROVIDER.for_years(range(start.year, start.year + 3))
        st.warning(f"Estado não reconhecido; usando apenas feriados nacionais. {error}")
    manual, manual_errors = _parse_manual_exclusions(
        st.session_state.sf_manual_exclusions
    )
    if manual_errors:
        _invalidate_schedule()
        for error in manual_errors:
            st.error(error)
        return None

    try:
        schedule = SCHEDULE_CALCULATOR.calculate(
            requested_start=start,
            total_hours=definition.hours,
            start_time=start_time,
            end_time=end_time,
            working_weekdays=working_weekdays,
            excluded_dates={**automatic_holidays, **manual},
        )
    except ValueError as error:
        _invalidate_schedule()
        st.error(str(error))
        return None
    for key, value in schedule_fields(schedule, working_weekdays).items():
        _set_field(key, value)
    st.session_state.sf_schedule = schedule
    metrics = st.container(key="sf_schedule_metrics").columns(5)
    metrics[0].metric("Início efetivo", schedule.start_date.strftime("%d/%m/%Y"))
    metrics[1].metric("Término", schedule.end_date.strftime("%d/%m/%Y"))
    metrics[2].metric("Dias", len(schedule.days))
    metrics[3].metric("Total", f"{format_decimal_hours(schedule.total_hours)}h")
    metrics[4].metric("Último dia", f"{format_decimal_hours(schedule.days[-1].hours)}h")
    rows = attendance_rows(schedule)
    st.dataframe(
        rows,
        width="stretch",
        hide_index=True,
        height=310,
    )
    export = StringIO(newline="")
    writer = csv.DictWriter(export, fieldnames=tuple(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    download, hint = st.columns([1, 2])
    with download:
        st.download_button(
            "Baixar calendário em CSV",
            data="\ufeff" + export.getvalue(),
            file_name="calendario_estagio.csv",
            mime="text/csv",
            width="stretch",
        )
    with hint:
        st.caption(
            "Essas linhas também serão preenchidas automaticamente na ficha de frequência do relatório."
        )
    with st.expander("Lista tabulada para copiar"):
        st.code(
            "\n".join(
                "\t".join(row.values())
                for row in rows
            ),
            language=None,
        )
    if schedule.excluded_holidays:
        with st.expander(f"Datas ignoradas ({len(schedule.excluded_holidays)})"):
            for day, reason in schedule.excluded_holidays:
                st.write(f"- {day:%d/%m/%Y} — {reason}")
    return schedule


def _apply_activity_suggestions() -> None:
    st.session_state.sf_activity_text = "\n".join(st.session_state.sf_activity_suggestions)
    for key in tuple(st.session_state):
        if key.startswith(("sf_activity_weight_", "sf_activity_hours_")):
            del st.session_state[key]
    st.session_state.sf_manual_activity_hours = False
    st.session_state.sf_confirmed = False
    st.session_state.sf_activity_suggestions = ()


def _discard_activity_suggestions() -> None:
    st.session_state.sf_activity_suggestions = ()


def _activity_ai_controls(
    definition: ModuleDefinition | None,
    previous: tuple[str, ...],
    count: int,
) -> None:
    base_url = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    models, _ = _available_models(base_url)
    context = (
        st.session_state.sf_course, st.session_state.sf_area,
        definition.module if definition else "", count,
    )
    if st.session_state.sf_activity_suggestion_context != context:
        st.session_state.sf_activity_suggestions = ()
    if models:
        model_key = "sf_activity_model"
        if st.session_state.get(model_key) not in models:
            preferred = st.session_state.sf_selected_model
            st.session_state[model_key] = preferred if preferred in models else models[0]
        model = st.selectbox(
            "Modelo para sugerir atividades", models, key=model_key,
            disabled=st.session_state.sf_ollama_busy,
        )
        st.session_state.sf_selected_model = model
    else:
        model = st.session_state.sf_selected_model
        st.warning("Ollama indisponível ou sem modelos. Você pode preencher as atividades manualmente.")
    st.caption(
        "Esta chamada envia apenas curso, módulo, área, quantidade e títulos recentes. "
        "Não envia a mensagem nem os dados pessoais do aluno."
    )
    clicked = st.button(
        "Sugerir atividades com IA local", width="stretch",
        disabled=not models or not definition or st.session_state.sf_ollama_busy,
    )
    if clicked:
        st.session_state.sf_activity_request = {
            "model": model, "base_url": base_url,
            "course": context[0], "area": context[1], "module": context[2],
            "count": count, "previous_titles": previous,
            "started": False,
        }
        st.session_state.sf_ollama_busy = True
        st.session_state.sf_activity_error = ""
    if st.session_state.sf_activity_error:
        st.error(st.session_state.sf_activity_error)
    suggestions = st.session_state.sf_activity_suggestions
    if suggestions:
        _panel_title("Sugestões da IA · aguardando sua aprovação")
        for position, title in enumerate(suggestions, start=1):
            st.markdown(
                f'<div class="sf-suggestion"><span>{position}.</span><div>{escape(title)}</div></div>',
                unsafe_allow_html=True,
            )
        st.caption(
            "Confirme a compatibilidade e o que o aluno realmente realizou. "
            "Ao usar estas sugestões, os títulos atuais serão substituídos; "
            "você ainda poderá editá-los no campo de atividades."
        )
        use, discard = st.columns(2)
        use.button(
            "Usar estas sugestões", width="stretch", on_click=_apply_activity_suggestions,
            disabled=st.session_state.sf_ollama_busy,
        )
        discard.button(
            "Descartar sugestões", width="stretch", on_click=_discard_activity_suggestions,
            disabled=st.session_state.sf_ollama_busy,
        )


def _process_activity_request() -> None:
    request = st.session_state.sf_activity_request
    if not request:
        return
    # Só reinicia depois de renderizar todos os campos, preservando seus valores.
    # A próxima passagem mostra o botão desabilitado antes de iniciar a chamada.
    if not request["started"]:
        request["started"] = True
        st.rerun()
    st.session_state.sf_activity_request = None
    try:
        with st.spinner("Sugerindo apenas os títulos das atividades..."):
            client = OllamaClient(model=request["model"], base_url=request["base_url"])
            suggestions = ActivitySuggestionService(client).suggest(
                course=request["course"], area=request["area"],
                module=request["module"], count=request["count"],
                previous_titles=request["previous_titles"],
            )
        st.session_state.sf_activity_suggestions = suggestions
        st.session_state.sf_activity_suggestion_context = (
            request["course"], request["area"], request["module"], request["count"],
        )
    except (OllamaError, ValueError) as failure:
        st.session_state.sf_activity_error = str(failure)
    finally:
        st.session_state.sf_ollama_busy = False
    st.rerun()


def _activity_section(
    definition: ModuleDefinition | None,
    repository: LocalRepository,
) -> tuple[ActivityAllocation, ...]:
    st.subheader("4. Atividades e distribuição de horas")
    course = st.session_state.sf_course
    area = st.session_state.sf_area
    minimum = min_activities(course)
    maximum = max_activities(course)
    previous = repository.activity_titles(area, limit=30)
    st.text_area(
        "Atividades escolhidas — uma por linha",
        key="sf_activity_text",
        placeholder="Conferência de medicamentos\nControle de estoque\nOrientação ao paciente",
    )
    with st.expander("Sugestões de atividades e prompt"):
        prompt_count_key = "sf_prompt_activity_count_v2"
        if (
            prompt_count_key in st.session_state
            and int(st.session_state[prompt_count_key]) > maximum
        ):
            del st.session_state[prompt_count_key]
        prompt_count = st.number_input(
            "Quantidade de atividades para sugerir",
            min_value=minimum,
            max_value=maximum,
            value=minimum,
            key=prompt_count_key,
        )
        prompt = build_activity_prompt(
            area=area,
            course=course,
            module=definition.module if definition else "módulo ainda não definido",
            count=int(prompt_count),
            previous_titles=previous,
        )
        with st.popover("Copiar prompt para o ChatGPT"):
            st.code(prompt, language=None)
            if previous:
                st.caption(f"O prompt considera {len(previous)} atividade(s) anteriores em {area}.")
        _activity_ai_controls(definition, previous, int(prompt_count))
    titles = tuple(dict.fromkeys(line.strip() for line in st.session_state.sf_activity_text.splitlines() if line.strip()))
    if len(titles) > maximum:
        st.error(f"Os modelos de {course} aceitam no máximo {maximum} atividades.")
        st.session_state.sf_allocations = ()
        return ()
    if titles and len(titles) < minimum:
        st.error(f"Informe pelo menos {minimum} atividades distintas.")
        st.session_state.sf_allocations = ()
        return ()
    if not titles or not definition:
        st.info("Cole as atividades escolhidas para distribuir a carga horária.")
        st.session_state.sf_allocations = ()
        return ()
    weighted: list[tuple[str, int]] = []
    hour_previews = []
    for index, title in enumerate(titles, start=1):
        with st.container(border=True, key=f"sf_activity_card_{index}"):
            columns = st.columns([4, 1, 1], vertical_alignment="center")
            columns[0].markdown(
                f'<div class="sf-activity-title"><span>{index:02d}</span><strong>{escape(title)}</strong></div>',
                unsafe_allow_html=True,
            )
            weight = columns[1].number_input(
                "Peso",
                min_value=1,
                max_value=10,
                value=5,
                key=f"sf_activity_weight_{index}",
                help="Quanto maior o peso, maior a parte da carga horária destinada à atividade.",
            )
            hour_previews.append(columns[2].empty())
            weighted.append((title, int(weight)))
            matches = repository.similar_activities(area, title)
            if matches:
                st.warning(f"Atividade semelhante já utilizada em {area}: " + ", ".join(matches[:3]))
    allocations = ACTIVITY_ALLOCATOR.allocate(definition.hours, tuple(weighted))
    manual_hours = st.checkbox(
        "Ajustar as horas diretamente",
        key="sf_manual_activity_hours",
        help="Use quando preferir informar as horas em vez de controlar a proporção pelos pesos.",
    )
    if manual_hours:
        adjusted: list[ActivityAllocation] = []
        for offset in range(0, len(allocations), 3):
            group = allocations[offset:offset + 3]
            columns = st.columns(3)
            for index, (column, allocation) in enumerate(zip(columns, group), start=offset + 1):
                hours = column.number_input(
                    f"Horas — atividade {index}",
                    min_value=0,
                    max_value=definition.hours,
                    value=allocation.hours,
                    step=1,
                    key=f"sf_activity_hours_{index}",
                )
                adjusted.append(ActivityAllocation(allocation.title, allocation.weight, int(hours)))
        allocations = tuple(adjusted)
    for preview, allocation in zip(hour_previews, allocations):
        preview.markdown(
            f'<div class="sf-hours"><strong>{allocation.hours}h</strong>'
            f'<small>{"Horas definidas" if manual_hours else "Horas sugeridas"}</small></div>',
            unsafe_allow_html=True,
        )
    total = sum(item.hours for item in allocations)
    invalid = " invalid" if total != definition.hours else ""
    st.markdown(
        f'<div class="sf-total{invalid}"><span>Carga horária distribuída</span>'
        f'<strong>{total} / {definition.hours}h</strong></div>',
        unsafe_allow_html=True,
    )
    if not manual_hours:
        st.caption("Altere os pesos para ajustar a proporção.")
    if total != definition.hours:
        st.error(
            f"A distribuição precisa somar exatamente {definition.hours}h antes da geração."
        )
        st.session_state.sf_allocations = ()
        return ()
    st.session_state.sf_allocations = allocations
    return allocations


def _final_review_and_generate(
    analysis: AnalysisResult,
    repository: LocalRepository,
    allocations: tuple[ActivityAllocation, ...],
) -> None:
    st.subheader("5. Revisão final e documentos")
    with st.expander("Reabrir dados recebidos do aluno"):
        issues = _issues_by_key(StageFlow().validate(_current_data()))
        definitions = tuple(
            definition
            for definition in FIELD_BY_KEY.values()
            if definition.origin == "aluno"
            and definition.key not in (*COMPANY_FIELDS, "CNPJ", "SEMESTRE")
        )
        columns = st.columns(2, gap="large")
        for index, definition in enumerate(definitions):
            with columns[index % 2]:
                _render_field(definition, analysis, issues, show_messages=False)
    data = _current_data()
    final_data = {**data, **activity_document_fields(allocations)}
    validation_issues = StageFlow().validate_generation(final_data, st.session_state.sf_schedule)
    errors = tuple(issue for issue in validation_issues if issue.severity == "erro")
    warnings = tuple(issue for issue in validation_issues if issue.severity == "atencao")
    schedule = st.session_state.sf_schedule
    snapshot = (tuple(sorted(data.items())), schedule, tuple(allocations))
    if snapshot != st.session_state.get("sf_review_snapshot") or errors:
        st.session_state.sf_confirmed = False
    st.session_state.sf_review_snapshot = snapshot

    summary = st.container(key="sf_final_metrics").columns(4)
    filled = sum(bool(data.get(key, "").strip()) for key in REQUIRED_FIELDS)
    summary[0].metric("Campos", f"{filled}/{len(REQUIRED_FIELDS)}")
    summary[1].metric("Pendências", len(errors))
    summary[2].metric("Atenções", len(warnings))
    summary[3].metric("Atividades", len(allocations))
    if errors:
        st.info("Resolva as pendências abaixo para liberar a geração dos documentos.")
        with st.expander("Pendências para gerar", expanded=True):
            for issue in errors:
                st.error(issue.message)
    if warnings:
        with st.expander("Atenções para conferir"):
            st.caption("São avisos para sua revisão. Eles não bloqueiam a geração.")
            for issue in warnings:
                st.warning(issue.message)
    if not errors:
        st.success("Tudo pronto para gerar. Confirme a revisão dos dados e dos cálculos abaixo.")
    with st.container(border=True, key="sf_generate_panel"):
        st.checkbox("Revisei os dados e os cálculos", key="sf_confirmed", disabled=bool(errors))
        generate = st.button(
            "Gerar os 3 documentos",
            type="primary",
            width="stretch",
            disabled=bool(errors) or not st.session_state.sf_confirmed,
        )
        with st.expander("Opções de versão"):
            st.checkbox("Substituir a última versão deste aluno e módulo", key="sf_overwrite")
    if st.button("Voltar aos dados recebidos"):
        st.session_state.sf_stage = "review"
        st.rerun()
    if generate:
        try:
            with st.spinner("Preenchendo os modelos..."):
                paths = StageFlow().generate(
                    final_data,
                    DEFAULT_OUTPUT,
                    overwrite=st.session_state.sf_overwrite,
                    schedule=st.session_state.sf_schedule,
                )
        except Exception as error:
            st.error(str(error))
        else:
            st.session_state.sf_generated = tuple(str(path) for path in paths)
            st.session_state.sf_pending_history = (dict(final_data), tuple(allocations))
            _persist_generated_history(repository)
            st.session_state.sf_stage = "done"
            st.rerun()


def _show_complete() -> None:
    analysis: AnalysisResult = st.session_state.sf_analysis
    repository = _repository()
    if st.session_state.sf_notice:
        st.success(st.session_state.sf_notice)
        st.session_state.sf_notice = ""
    company_tab, schedule_tab, activity_tab, final_tab = st.tabs(
        ("Empresa", "Estágio e calendário", "Atividades", "Revisão final")
    )
    with company_tab:
        _company_section(analysis, repository)
    with schedule_tab:
        definition = _academic_section()
        st.divider()
        _schedule_section(definition)
    with activity_tab:
        allocations = _activity_section(definition, repository)
    with final_tab:
        _final_review_and_generate(analysis, repository, allocations)
    _process_activity_request()


def _zip_documents(paths: tuple[Path, ...]) -> bytes:
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, arcname=path.name)
    return buffer.getvalue()


def _persist_generated_history(repository: LocalRepository) -> None:
    pending = st.session_state.sf_pending_history
    if pending is None:
        return
    data, allocations = pending
    try:
        repository.save_generation(data, allocations)
    except Exception as error:
        st.session_state.sf_history_error = str(error)
    else:
        st.session_state.sf_pending_history = None
        st.session_state.sf_history_error = ""


def _show_done() -> None:
    paths = tuple(Path(path) for path in st.session_state.sf_generated)
    if st.session_state.sf_pending_history is not None:
        st.success("Documentos gerados. Os downloads já estão disponíveis.")
        st.warning("O histórico ainda não foi salvo: " + st.session_state.sf_history_error)
        if st.button("Tentar salvar histórico novamente"):
            try:
                _persist_generated_history(_repository())
            except Exception as error:
                st.session_state.sf_history_error = str(error)
            st.rerun()
    available_paths = tuple(path for path in paths if path.is_file())
    with st.container(border=True, key="sf_downloads"):
        st.subheader("Baixar arquivos")
        if paths:
            st.caption(f"Versão: {paths[0].parent.name}")
        if not available_paths:
            st.warning("Nenhum arquivo foi encontrado. Confira se os documentos foram movidos ou excluídos.")
        elif len(available_paths) != len(paths):
            st.warning("Alguns documentos foram movidos ou excluídos. Baixe os que ainda estão disponíveis.")
        if available_paths:
            st.download_button(
                f"Baixar os {len(available_paths)} documentos em ZIP"
                if len(available_paths) > 1 else "Baixar documento em ZIP",
                data=_zip_documents(available_paths),
                file_name="documentos_estagio.zip",
                mime="application/zip",
                type="primary",
                width="stretch",
            )
            names = {
                "relatorio_": "Relatório de estágio",
                "plano_estagio_": "Plano de estágio",
                "termo_compromisso_": "Termo de compromisso",
            }
            with st.expander("Baixar arquivos individualmente"):
                for path in available_paths:
                    label = next((name for prefix, name in names.items() if path.name.startswith(prefix)), path.stem)
                    st.download_button(
                        f"Baixar {label}",
                        data=path.read_bytes(),
                        file_name=path.name,
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        width="stretch",
                    )
    if st.button("Iniciar nova demanda"):
        _reset()
        st.rerun()


def _draft_repository() -> DraftRepository:
    return DraftRepository(os.getenv("STAGEFLOW_DATABASE", str(DEFAULT_DATABASE)))


def _restore_draft(draft_id: str) -> None:
    try:
        saved = _draft_repository().load(draft_id)
    except Exception as error:
        st.error(f"Não foi possível abrir o rascunho: {error}")
        return
    _reset()
    for key, value in saved.items():
        st.session_state[key] = value


def _draft_controls() -> None:
    st.markdown('<h2 id="rascunhos" class="sf-drafts-title">Rascunhos</h2>', unsafe_allow_html=True)
    with st.expander("Salvar ou abrir rascunho"):
        st.caption("Salva neste computador a mensagem, os dados e suas escolhas para continuar depois.")
        try:
            repository = _draft_repository()
            drafts = repository.list()
            if st.button("Salvar rascunho"):
                st.session_state.sf_draft_id = repository.save(
                    st.session_state, st.session_state.sf_draft_id, st.session_state.sf_order_id,
                )
                st.success("Rascunho salvo.")
                drafts = repository.list()
            if drafts:
                labels = {draft.id: f"{draft.title} — {draft.updated_at}" for draft in drafts}
                selected = st.selectbox("Rascunho salvo", tuple(labels), format_func=labels.get)
                st.caption("Abrir substitui o preenchimento atual. Salve-o antes se precisar retomá-lo.")
                st.button("Abrir rascunho", on_click=_restore_draft, args=(selected,))
        except Exception as error:
            st.error(f"Rascunhos indisponíveis: {error}")


def _consume_order_request() -> None:
    order_id = st.session_state.pop("sf_requested_order", None)
    if order_id is None:
        return
    try:
        orders = OrdersRepository(os.getenv("STAGEFLOW_DATABASE", str(DEFAULT_DATABASE)))
        order = orders.get(int(order_id))
        if order is None:
            raise ValueError("Pedido não encontrado.")
        repository = _draft_repository()
        previous = st.session_state.get("sf_resume_state")
        if previous and (previous.get("sf_message") or previous.get("sf_data")):
            repository.save(previous, st.session_state.sf_draft_id, previous.get("sf_order_id"))
        identifier = repository.for_order(order.id)
        saved = repository.load(identifier) if identifier else {}
    except Exception as error:
        st.error(f"Não foi possível abrir a demanda: {error}")
        return
    _reset()
    for key, value in saved.items():
        st.session_state[key] = value
    st.session_state.sf_order_id = order.id
    st.session_state.sf_order_context = {"NOME_ALUNO": order.aluno, "CURSO": order.curso}


def _remember_demand() -> None:
    current = {key: st.session_state[key] for key in st.session_state
               if key in STATE_KEYS or key.startswith(STATE_PREFIXES)}
    st.session_state.sf_resume_state = current
    if st.session_state.sf_order_id is not None:
        try:
            st.session_state.sf_draft_id = _draft_repository().save(
                current, st.session_state.sf_draft_id, st.session_state.sf_order_id,
            )
        except Exception as error:
            st.warning(f"Não foi possível salvar o andamento do pedido: {error}")


_initialize()
_consume_order_request()
_header()
if st.session_state.sf_stage == "input":
    _show_input()
elif st.session_state.sf_stage == "review":
    _show_review()
elif st.session_state.sf_stage == "complete":
    _show_complete()
else:
    _show_done()
_draft_controls()
_remember_demand()
