---
colors:
  primary: "#236b58"
  ink: "#17322b"
  muted: "#50665e"
  line: "#d8e4de"
  surface: "#ffffff"
  canvas: "#f4f7f5"
  soft: "#eaf4ef"
  masthead: "#102e26"
  error: "#8b3025"
  warning: "#704700"
typography:
  display:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif'
    fontSize: "clamp(1.7rem, 4.4vw, 2.9rem)"
    lineHeight: 1.08
    letterSpacing: "-0.055em"
  caption:
    fontSize: "0.82rem"
rounded:
  masthead: "1.15rem"
  panel: "0.85rem"
  status: "0.45rem"
spacing:
  contentMax: "1160px"
  contentTop: "3.4rem"
  touchMin: "2.75rem"
---

# StageFlow · sistema visual antes do redesign

## Overview

Registro da interface no commit `1e01bbe`. O StageFlow é uma ferramenta local para
acompanhar pedidos e preparar documentos de estágio. As duas telas usam os
widgets do Streamlit e carregam `src/stageflow/workspace.css`.

## Colors

O verde identifica a ação principal e a etapa atual. As superfícies brancas e
o fundo verde-claro enquadram formulários e indicadores. As duas páginas usam
um cabeçalho verde-escuro. As condições de atraso e prazo próximo usam texto
explícito com fundos vermelho-claro e âmbar.

## Typography

O cabeçalho usa a família do sistema e títulos fluidos. O restante parte da
tipografia padrão do Streamlit, com ajustes pontuais para títulos de pedidos,
indicadores, legendas e horas. A interface usa português brasileiro.

## Layout

O conteúdo fica centralizado até 1160 px. Documentos abre com quatro etapas,
um formulário à esquerda e os tipos de arquivo à direita. Pedidos coloca o
cadastro recolhido acima dos filtros, indicadores e cartões.

Abaixo de 640 px, as etapas passam de quatro para duas colunas e a importação
empilha suas duas áreas. Os demais grupos de campos usam o comportamento
responsivo nativo do Streamlit.

## Elevation & Depth

As seções são delimitadas principalmente por bordas e diferença de cor entre
fundo e superfície.

## Shapes

Cabeçalho, cartões, etapas e estados usam cantos arredondados. O monograma SF
fica dentro de um quadrado verde-claro.

## Components

- Documentos: etapas, contexto do aluno, revisão por abas, calendário, atividades e downloads.
- Pedidos: formulário recolhível, filtros, indicadores, cartões com status e pagamento editáveis.
- Ações: botões rotulados, ação primária verde, foco por teclado e botões com altura mínima de 44 px.
- Feedback: alertas nativos, avisos de prazo com texto e instruções de validação junto aos campos.

## Do’s and Don’ts

- Identifique a etapa e os prazos em texto.
- Apresente campos com rótulos visíveis, incluindo nos estados vazios.
- Use a ação primária para avançar no fluxo ou abrir a demanda.
