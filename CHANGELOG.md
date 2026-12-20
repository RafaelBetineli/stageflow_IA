# Histórico de versões

## 1.0.0

Primeira versão estável do StageFlow para operação local no Windows.

### Aplicativo e experiência

- Interface desktop React em janela própria, com navegação, busca global e
  sistema visual compartilhado.
- Painel de entregas, fila de pedidos, agenda e ações rápidas de produção e
  pagamento.
- Preparação de documentos com salvamento automático, progresso de revisão,
  avisos por campo e calendário de frequência mensal.
- Cadastros de alunos e empresas, histórico de atividades e versões de
  documentos, financeiro, modelos de estágio e configurações.

### Integridade e documentos

- Validação de dados acadêmicos, vínculo do pedido, calendário e carga horária.
- Geração versionada de relatório, plano e termo de compromisso em DOCX.
- Registro transacional de pagamentos e tratamento de recebimentos sem data.
- Backup e restauração validados do banco SQLite; a recuperação preserva uma
  cópia do estado anterior. Modelos e documentos precisam de backup separado.

### Distribuição e manutenção

- Executável Windows com interface empacotada, WebView2 e dependências DOCX.
- Streamlit e CLI mantidos como alternativas; Ollama opcional.
- Testes automatizados de Python e compilação React na integração contínua.
- Dados de operação, banco, documentos gerados e binários não fazem parte do
  controle de versão.

### Limites da versão

- Operação local, sem sincronização, acesso remoto ou autenticação multiusuário.
- A redação acadêmica e a confirmação das informações permanecem sob revisão
  humana. A geração dos documentos não comprova atividades de estágio.
