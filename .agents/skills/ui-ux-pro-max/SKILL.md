---
name: ui-ux-pro-max
description: Use ao revisar ou melhorar a interface Streamlit do StageFlow IA, especialmente formulários, revisão de dados, calendário, atividades, pedidos, downloads, acessibilidade e responsividade. Inclui referências locais de estilo, paleta e tipografia.
---

# UI/UX Pro Max para o StageFlow IA

Use esta skill para tornar o fluxo de trabalho mais claro para quem prepara e revisa documentos de estágio.

## Fluxo de trabalho

1. Leia `src/stageflow/ui.py`, `src/stageflow/pages/1_pedidos.py` e `.streamlit/config.toml` conforme a área em revisão. Observe a interface em uso quando uma prévia estiver disponível. Identifique a tarefa principal da tela, os campos indispensáveis e o ponto em que o usuário pode se perder.
2. Mapeie os passos do fluxo afetado. Exemplos: importar dados → corrigir pendências → revisar calendário e atividades → gerar → baixar. Verifique como o usuário identifica a etapa, volta para corrigir um valor, salva um rascunho e retoma um pedido.
3. Escolha uma direção visual que ajude nesse fluxo. Use as tabelas de estilo, cor e tipografia para comparar opções com o tema atual. Reserve a maior densidade para tabelas e resumos que realmente precisem dela. Use uma ação principal clara e mantenha próximos o rótulo, o valor e o feedback.
4. Prefira componentes nativos do Streamlit e CSS pontual. Preserve as chaves de widgets e o comportamento de rerun quando a mudança for apenas visual. Qualquer mudança em validação, estado, persistência ou geração precisa corresponder ao escopo pedido e ser verificada no fluxo afetado. Use dados fictícios em testes e prévias.
5. Confira largura estreita e desktop, navegação por teclado, foco visível, contraste nos estados reais e reflow dos textos. Teste também edição com erro, correção do campo, geração em andamento, resultado vazio e download, quando forem relevantes. Se uma verificação visual ou de interação não puder ser feita, registre essa limitação.

## Referências locais

- [Fluxos e acessibilidade](references/ux-guidelines.csv): navegação, formulários, mensagens, recuperação de erros, tabelas e foco.
- [Estilos](references/styles.csv): opções minimalistas, acessíveis e de painel com alta densidade.
- [Paletas](references/colors.csv): cores por função para produtividade, painéis e aplicativos, com pares de primeiro plano e fundo. Meça o contraste na combinação usada.
- [Tipografia](references/typography.csv): nomes de famílias e usos sugeridos. Prefira a pilha de fontes já disponível no projeto.

Leia as referências como opções de design. Adapte as recomendações aos controles que o Streamlit oferece e confirme o resultado com a interface real. As tabelas usam os números das linhas do catálogo original para rastreabilidade.

Esta versão é uma adaptação estática do [UI/UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/7a2be2524d438f1b9518172cdefcafde63d8ef9a) de Next Level Builder. Os CSVs são recortes dos arquivos homônimos em `src/ui-ux-pro-max/data/`. A [licença MIT original](LICENSE) acompanha o recorte.
