---
colors:
  primary: "#146456"
  ink: "#172b34"
  muted: "#4c6268"
  canvas: "#f7f8f5"
  surface: "#ffffff"
  line: "#cfd9d6"
  controlBorder: "#6f8580"
  selected: "#e4f1ec"
  error: "#8a3028"
  errorSurface: "#fff0ec"
  warning: "#714900"
  warningSurface: "#fbefcf"
typography:
  display:
    fontFamily: 'Georgia, "Times New Roman", serif'
    fontSize: "clamp(2rem, 5vw, 3.375rem)"
    fontWeight: 400
    lineHeight: 1.04
    letterSpacing: "-0.035em"
  body:
    fontFamily: '"Segoe UI", system-ui, sans-serif'
  small:
    fontSize: "0.875rem"
  caption:
    fontSize: "0.8125rem"
rounded:
  control: "0.375rem"
  panel: "0.75rem"
spacing:
  xs: "0.25rem"
  small: "0.5rem"
  medium: "0.75rem"
  base: "1rem"
  section: "1.5rem"
  large: "2rem"
  page: "3rem"
  touchMin: "2.75rem"
  contentMax: "71rem"
---

# StageFlow · sistema visual

## Overview

Interface de trabalho local para acompanhar pedidos e preparar documentos de
estágio. O sistema usa widgets nativos do Streamlit, com tema em
`.streamlit/config.toml` e estilos do workspace em `src/stageflow/workspace.css`.
O [diagnóstico e a direção](DESIGN-REVIEW.md) registram as decisões do redesign.

## Colors

O fundo de papel e o branco dos formulários dão contexto ao texto azul-noite.
Verde-petróleo sinaliza ações principais, foco e etapa atual. Os rótulos de
prazo comunicam a urgência em texto, acompanhados de âmbar ou vermelho.

## Typography

Use Georgia nos títulos de página e Segoe UI nos widgets e no texto. As
legendas e instruções secundárias mantêm contraste no fundo claro. Datas, horas
e contagens usam algarismos tabulares para facilitar a comparação.

## Layout

Documentos e Pedidos compartilham a navegação superior. A seção Rascunhos
é acessível na página de Documentos. A entrada põe a mensagem ao lado de um resumo dos
arquivos gerados. A fila de pedidos usa linhas com aluno, serviço, entrega,
status e pagamento. A ação de abrir a demanda fica acessível na própria linha.

Até 720 px, os filtros e a importação empilham as áreas, o progresso e os
indicadores usam duas colunas e a linha de identificação do aluno ocupa a
largura disponível. Abas, formulários e navegação usam os controles nativos.

## Elevation & Depth

Use divisores finos para ordenar as etapas, os indicadores e a fila. Reserve
a superfície branca para blocos de entrada e resultado.

## Shapes

Controles e selos de urgência usam raio de 6 px. A superfície de formulário
usa raio de 12 px.

## Components

- Progresso: quatro etapas com estado atual anunciado e conclusão textual.
- Pedidos: leitura por linha, ação de abrir a demanda e painel de detalhes e edição.
- Atividades: entrada manual, painel opcional de sugestões e prompt, distribuição e total de horas.
- Ações: rótulos explícitos, foco visível por teclado e altura de 44 px nos botões principais.
- Feedback: alertas junto ao fluxo, com recuperação e instrução de próximo passo.

## Do’s and Don’ts

- Use a ação principal para avançar no preenchimento ou confirmar uma gravação.
- Dê a prazos, etapas e pagamentos rótulos compreensíveis sem depender da cor.
- Mantenha os comandos ocasionais próximos ao item afetado.
