# Revisão da interface StageFlow

## Critique · estado inicial

Revisão individual do código no commit `1e01bbe`. As notas são heurísticas.
O launcher da Impeccable e seu detector estavam indisponíveis. A verificação
do app no navegador é indicada separadamente quando houver execução.

| Heurística | Nota | Evidência |
| --- | ---: | --- |
| Visibilidade de estado | 3/4 | As quatro etapas expõem a atual e as concluídas. O cartão de pedido usa o mesmo selo para prazo e produção, ocultando um quando o outro tem prioridade. |
| Linguagem do usuário | 3/4 | WhatsApp, CNPJ e DOCX são termos concretos. “Mais ações” esconde uma única ação, a exclusão. |
| Controle e liberdade | 3/4 | Revisão, retomada e confirmação de exclusão existem. A volta a Pedidos aparece no conteúdo apenas em demandas vinculadas. |
| Consistência | 2/4 | A importação, as métricas e os pedidos usam caixas semelhantes para elementos com funções distintas. |
| Prevenção de erros | 3/4 | Geração exige conferência e a exclusão exige confirmação. O cadastro só sinaliza obrigatoriedade junto aos três campos por asterisco. |
| Reconhecimento | 2/4 | Pedidos e rascunhos dependem da barra lateral na tela inicial, configurada para abrir recolhida. |
| Eficiência | 2/4 | Cada pedido expõe edição, pagamento e ação principal de uma só vez, aumentando a altura para localizar o próximo prazo. |
| Hierarquia e simplicidade | 2/4 | Cabeçalho escuro, quatro cartões de etapa e guia com borda se interpõem entre o título e a ação de colar a mensagem. |
| Recuperação de erros | 3/4 | Entrada vazia, validação de formulário e fallback para regras locais têm mensagens específicas. |
| Ajuda | 3/4 | O guia nomeia as saídas e os campos de revisão exibem ajuda e origem. |

**Total: 26/40.** Preservar a divisão em quatro etapas, o fallback local e a
confirmação de exclusão. No primeiro uso, tornar a colagem e a navegação
visíveis cedo. No uso repetido, permitir ler vários prazos antes de abrir um
pedido. Na retomada, manter o contexto do aluno e o acesso ao rascunho.

## Audit · estado inicial

| Prioridade | Evidência rastreável | Consequência e correção |
| --- | --- | --- |
| P1 | `ui.py:60–65, 1136–1155, 1197–1200` · sidebar recolhida, rascunhos dentro dela e link inline para Pedidos apenas com vínculo. | Mudança de área e retomada exigem descoberta do menu. Dar navegação visível às duas áreas e trazer a retomada para o fluxo de Documentos. |
| P1 | `pages/1_pedidos.py:24–35, 117–151` · condição de prazo substitui status no selo e cada pedido tem três blocos de colunas com ações expostas. | Comparação de prazos e estados depende de varrer formulários repetidos. Manter leitura e ação principal na lista e mover edição para detalhes. |
| P2 | `workspace.css:168–180` · empilhamento específico apenas para entrada e atividades. `ui.py:664, 977, 1033` · cinco indicadores e abas densas dependem do comportamento nativo. | Verificar risco de empilhamento longo, rótulos truncados e abas fora da largura. Definir grids responsivos por função. |
| P2 | `workspace.css:1–18, 152–165` e `.streamlit/config.toml` · tokens parciais, fonte própria no cabeçalho e fonte nativa no restante. | Unificar tema dos widgets, escala e hierarquia, com um indicador de foco comum. |
| P2 | `ui.py:200–201, 334–346` · título de painel é uma div sem semântica, e erro de entrada aparece abaixo da ação. | Usar títulos reais onde organizam conteúdo e associar instrução e feedback ao formulário. |
| P3 | `ui.py:125–131, 308–310` · consulta ao Ollama com cache de 10 segundos e timeout de 5 segundos antes do formulário de entrada. | Possível atraso com o serviço sem resposta. A abertura da configuração de IA é o ponto para verificar o custo de renderização. Latência pendente de medição. |

Pontuação estática por área, de 0 a 4. Acessibilidade 2, desempenho 3, tema 2,
responsividade 2, integridade 3. Total 12/20. Contraste computado, ordem de foco,
latência e responsividade renderizada exigem verificação de execução.

## Shape · direção registrada antes da implementação

- **Trabalho.** Operar pedidos e gerar DOCX de estágio em uma sessão local,
  muitas vezes retomada. Suposição: uso recorrente em desktop, com consulta e
  preenchimento também disponíveis em telas estreitas.
- **Direção.** Uma bancada editorial para documentos: papel claro, texto
  azul-noite, verde-petróleo para ações e divisores finos. Títulos curtos
  sinalizam o trabalho. O primeiro foco é a mensagem em Documentos e a fila
  de entregas em Pedidos.
- **Estrutura.** Navegação de duas áreas no topo, progresso discreto e rascunhos
  acessíveis. Entrada com guia lateral de arquivos. Pedidos com busca, contagem,
  prazo, estado e pagamento na leitura inicial, com edição sob demanda.
- **Estados.** Cobrir início vazio ou vinculado, modelo local indisponível,
  revisões incompletas, downloads, fila vazia, filtros sem resultado, prazos e
  pagamentos. Texto explícito acompanha a cor.
- **Limites.** Streamlit nativo, português brasileiro, fontes locais. Manter
  extração, validação, armazenamento, calendário, geração e regras do negócio.
  Priorizar foco visível, alcance da ação principal e leitura com 360 px.

## Audit final e polish

A revisão final comparou as mesmas duas rotas e os estados de entrada, revisão
e complementação com o código do estado inicial.

| Área | Verificação |
| --- | --- |
| Acessibilidade | Navegação nas duas páginas, título real nos painéis e nomes explícitos nas ações. O CSS mantém foco visível e alvo mínimo de 44 px para botões, links da navegação e controles de expansão. |
| Contraste | Cálculo pelas cores declaradas. Texto no fundo 13,76:1, texto secundário 6,05:1, botão principal 7,03:1, alerta de atraso 7,47:1 e aviso de prazo 6,91:1. A borda dos widgets foi reforçada, com 3,69:1 sobre o fundo da página. |
| Desempenho | Fontes locais e CSS compartilhado. O custo da consulta a modelos do Ollama continua pendente de medição com o aplicativo ativo. |
| Tema | Cores da aplicação alinhadas ao tema claro do Streamlit. Alternância para tema escuro sem verificação de execução. |
| Telas estreitas | Regras específicas até 720 px para entrada, filtros, progresso, indicadores e linhas de pedido. Layout a 360 px e foco nas abas continuam pendentes de verificação no navegador. |
| Integridade | Prazo, status de produção e pagamento têm rótulos próprios. Cadastro, alteração e exclusão continuam nas rotas e controles nativos. O fluxo de Documentos continua usando as validações existentes. |

O acabamento reforçou a borda dos campos, estabilizou os rótulos dos indicadores
em larguras menores e aproximou o acesso a rascunhos da navegação. A única área
simplificada foi Atividades, com preenchimento manual em primeiro plano e
sugestões e prompt acessíveis sob demanda.

A compilação de Python, a verificação de diff e sete casos isolados de
prazos na marcação HTML dos pedidos passaram. O ambiente impediu a
execução do WSL. O Python do Windows não tinha Streamlit nem o conjunto de
dependências para DOCX, e a instalação pela rede estava bloqueada. Uma
execução isolada de 48 testes de domínio passou usando os módulos diretamente,
sem a inicialização do pacote que carrega a geração de DOCX. A suíte completa,
a execução em navegador e o detector da Impeccable ficaram pendentes.
