# StageFlow Desktop

A tela inicial responde a três perguntas do operador. O que está atrasado?
O que vence hoje? Onde retomar o trabalho de um aluno?

## Identidade visual

O tema usa papel claro sobre um fundo de tom quente. A barra lateral verde
organiza a navegação por tarefa. O verde-lima identifica a seção ativa.
Os títulos usam Georgia, com tamanho fluido entre 32 e 44 px. Controles,
tabelas e mensagens usam Segoe UI ou a fonte de interface do sistema.

| Uso | Cor |
| --- | --- |
| Fundo | #f4f3ee |
| Painel | #fffefa |
| Texto | #19251e |
| Navegação | #172a22 |
| Seleção | #d9eb9c |
| Ação principal | #215740 |
| Atraso ou erro | #9a3828 |

Os valores base ficam em `desktop/ui/theme.css`. Os estilos da área de
trabalho ficam em `desktop/ui/operations.css`. O [guia do Streamlit](DESIGN-STREAMLIT.md)
preserva a referência para a interface anterior.

## Hierarquia e comportamento

- Os quatro indicadores filtram a fila. Pedidos ativos aparecem por prazo
  antes dos concluídos. A urgência deve continuar legível sem cor.
- Em telas a partir de 1360 px a visão geral coloca os rascunhos ao lado da
  fila. Até 960 px a navegação usa ícones com nomes acessíveis.
- A janela mínima tem 760 × 580 px. Teste a fila também em 800 × 600,
  1280 × 720, 1400 × 900 e 2560 × 1080.
- Em documentos, mostre a identificação do pedido e a etapa atual. O índice
  de pendências leva à seção correspondente. Erros de formato ficam perto
  dos campos. O operador escolhe explicitamente o módulo de uma DP.
- O salvamento deve manter o texto mais recente mesmo quando uma resposta
  anterior chega depois de uma edição. A navegação aguarda a gravação.
- Cópias de segurança e versões são conceitos diferentes. O backup protege
  o banco local. O histórico consulta arquivos Word efetivamente disponíveis.
