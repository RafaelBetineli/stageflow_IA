# StageFlow Desktop

A tela inicial responde a três perguntas do operador. O que está atrasado?
O que vence hoje? Onde retomar o trabalho de um aluno?

## Identidade visual

O fundo cinza-claro separa a área de trabalho das superfícies brancas.
A navegação usa verde profundo e identifica a seção ativa em verde-lima.
Os títulos usam Segoe UI Variable Display entre 27 e 35 px. Controles, tabelas
e mensagens usam Segoe UI Variable Text, Segoe UI ou a fonte do sistema.
A interface e os ícones funcionam sem baixar fontes ou imagens.

| Uso | Cor |
| --- | --- |
| Fundo | #f5f7f7 |
| Painel | #ffffff |
| Texto | #172b2c |
| Navegação | #102e2b |
| Seleção | #d3f494 |
| Ação principal | #116650 |
| Atraso ou erro | #b53232 |

As regras comuns ficam em `desktop/ui/theme.css`. A navegação e as telas de
gestão usam `desktop/ui/operations.css`. O painel e a fila compartilham
`desktop/ui/dashboard.css`. A frequência do estágio usa `desktop/ui/attendance.css`.
O [guia do Streamlit](DESIGN-STREAMLIT.md) preserva a referência anterior.

## Hierarquia e comportamento

- Os quatro indicadores filtram a fila. Pedidos ativos aparecem por prazo
  antes dos concluídos. A urgência deve continuar legível sem cor.
- O gráfico mostra as entregas em aberto de hoje e dos seis dias seguintes.
  A seleção de uma barra filtra a fila pela data. Selecionar a mesma data
  ou usar “Limpar data” restaura as próximas entregas.
- A partir de 995 px disponíveis na área de trabalho, o gráfico e os rascunhos
  aparecem ao lado da fila. Em áreas menores ficam abaixo. Até 960 px de
  largura da janela a navegação usa ícones com nomes acessíveis.
- A tabela se adapta ao espaço do painel. Em larguras menores o botão de
  documentos mantém o nome acessível e exibe somente o ícone.
- A janela mínima tem 760 × 580 px. Teste a fila também em 800 × 600,
  1280 × 720, 1400 × 900 e 2560 × 1080.
- Em documentos, mostre a identificação do pedido e a etapa atual. O índice
  de pendências leva à seção correspondente. Erros de formato ficam perto
  dos campos. O operador escolhe explicitamente o módulo de uma DP.
- O salvamento deve manter o texto mais recente mesmo quando uma resposta
  anterior chega depois de uma edição. A navegação aguarda a gravação.
- Cópias de segurança e versões são conceitos diferentes. O backup protege
  o banco local. O histórico consulta arquivos Word efetivamente disponíveis.
