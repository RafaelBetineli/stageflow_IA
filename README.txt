# StageFlow 1.0.0

Aplicação local para identificar, revisar, calcular e preencher documentos de
estágio em DOCX. O sistema não escreve conteúdo acadêmico: introdução,
desenvolvimento das atividades, conclusão e referências permanecem em branco
para edição manual.

## Comece pelo aplicativo Windows

A versão 1.0.0 adota o aplicativo desktop como interface principal.
Abra `StageFlow.exe` no Windows com o WebView2 disponível. Não é necessário
abrir o terminal, o WSL ou o Streamlit para usar o executável completo.
O Ollama é opcional e necessário apenas para as funções de IA local.

Para compilar o executável a partir do código-fonte, veja a seção
"Aplicativo local para Windows". A interface Streamlit e a CLI permanecem
disponíveis como alternativas locais.

O sistema é de uso local: não inclui acesso remoto, sincronização entre
computadores ou contas de usuários. Antes de atualizar, faça backup do banco,
dos modelos e dos documentos gerados. Consulte CHANGELOG.md para as mudanças
da versão.

## Fluxo

1. Cole na interface a mensagem recebida do aluno.
2. Regras locais identificam primeiro os campos padronizados.
3. O Ollama usa o contexto completo para organizar os campos ainda vazios, mesmo
   quando as respostas estão em linhas soltas, fora de ordem ou sem rótulos.
4. Revise separadamente os dados que deveriam vir do aluno.
5. Consulte ou reutilize a empresa cadastrada pelo CNPJ.
6. Selecione curso, situação regular ou DP, módulo e área.
7. Informe a data inicial; o sistema calcula todos os dias até fechar a carga.
8. Cole as atividades ou clique em "Sugerir atividades com IA local", revise a prévia
   e use as sugestões que fizerem sentido. Distribua as horas por peso ou manualmente.
9. Confirme a revisão e gere relatório, plano e termo de compromisso.

A geração fica bloqueada enquanto houver campos obrigatórios ausentes, carga
inválida ou atividades sem fechar o total do módulo. Sugestões de dados do aluno
feitas pela IA sempre mostram o trecho de origem e nunca são usadas para
inventar dados ausentes.

## Regras acadêmicas e calendário

O módulo regular é calculado pelo curso e semestre. Farmácia possui os módulos I
a VI entre o 3º e o 8º semestre, com cargas de 130h, 130h, 130h, 130h, 160h e
160h. Biomedicina possui módulo I no 7º semestre (320h) e módulo II no 8º (360h).
Em dependência, o módulo é escolhido manualmente e independe do semestre atual.

O calendário usa por padrão segunda a sexta-feira, das 08h00 às 14h00. Ele:

- limita o estágio a 6 horas diárias e 30 horas semanais;
- sugere feriados nacionais e estaduais conforme a UF da empresa;
- aceita feriados municipais e outras exclusões informadas manualmente;
- calcula a data final, os dias efetivamente trabalhados e a carga semanal;
- reduz apenas o último dia para fechar exatamente a carga do módulo.

Horário e dias da semana podem ser alterados em `Ajustar horário ou calendário`.

## Empresas e histórico de atividades

Os dados públicos da empresa são salvos localmente em `data/stageflow.db`, usando
o CNPJ como identificador. Em uma nova demanda com o mesmo CNPJ, use `Buscar no
cadastro local`. O botão `Abrir consulta oficial` facilita a conferência de uma
empresa ainda não cadastrada.

O mesmo banco registra os títulos das atividades depois que os documentos são
gerados. Atividades iguais ou muito semelhantes na mesma área produzem um aviso.
Na etapa de atividades, informe a quantidade e escolha um modelo do Ollama.
"Sugerir atividades com IA local" executa uma chamada independente, somente ao
clicar: envia curso, módulo, área, quantidade e até 30 títulos recentes, sem os
dados pessoais ou a mensagem do aluno. A resposta é apenas uma lista de títulos.
Atividades-base podem se repetir entre alunos; a combinação e os títulos devem
ser variados. A prévia não substitui o que já foi preenchido. Só "Usar estas
sugestões" aplica os títulos ao campo editável e reinicia a distribuição de horas
e a confirmação final. Falhas da IA preservam o preenchimento manual.
O prompt copiável para o ChatGPT continua disponível. O StageFlow distribui as
horas, mas não escreve o texto acadêmico. As sugestões não comprovam atividades
realizadas: confira a compatibilidade e confirme a experiência real do aluno.

## Execução alternativa — Streamlit

Pré-requisitos:

- Windows com WSL/Ubuntu;
- Ollama aberto no Windows;
- ao menos um modelo instalado no Ollama;
- ambiente `.venv` do projeto com as dependências instaladas.

Na primeira execução ou após atualizar as dependências, estando no WSL:

```bash
.venv/bin/python -m pip install -r requirements.txt
```

Se o seu terminal mostra `bash` ou `zsh`, abra a interface com:

```bash
./executar.sh
```

Se estiver usando o PowerShell do Windows, use:

```powershell
.\executar.ps1
```

O navegador abrirá em `http://localhost:8501`. Mantenha o terminal aberto
enquanto estiver usando o sistema e pressione `Ctrl+C` para encerrá-lo. Para
usar outra porta no WSL, execute `STAGEFLOW_PORT=8502 ./executar.sh`.

## Ollama

O modelo padrão é `qwen3:8b`. A interface lista automaticamente os modelos
instalados e permite escolher outro. A configuração também pode ser alterada por
variáveis de ambiente:

```text
STAGEFLOW_OLLAMA_MODEL=qwen3:8b
OLLAMA_HOST=http://localhost:11434
```

O StageFlow usa a API local do Ollama. A mensagem bruta não é enviada para
serviços externos. Ao clicar em `Salvar rascunho`, a mensagem e a revisão são
gravadas no banco local para retomada. Depois da geração, os documentos
são salvos em `output/docx` e o cadastro confirmado da empresa e o histórico de
atividades ficam no banco local `data/stageflow.db`.

Cada geração cria uma pasta `aluno_ra/curso_modulo/v0001`, `v0002` etc.
Versões anteriores permanecem disponíveis. A opção de substituição atua somente
sobre a última versão daquele aluno, RA, curso e módulo. Arquivos antigos que
estavam diretamente em `output/docx` permanecem no local original.

Abra `Rascunhos` na página de documentos para salvar ou recuperar uma demanda.
Ao reabrir, o calendário é recalculado e a confirmação final deve ser refeita.
Rascunhos concluídos mantêm os caminhos dos documentos e eventuais pendências de
gravação do histórico, permitindo tentar novamente sem gerar outros arquivos.

No painel de pedidos, `Abrir demanda e documentos` vincula o preenchimento ao
pedido. Nome e curso cadastrados complementam apenas os campos ausentes da
mensagem. O andamento é salvo automaticamente no mesmo banco dos pedidos, e o
botão permite voltar aos documentos gerados. A geração não marca o serviço como
concluído, pois a redação e a revisão acadêmica ainda são manuais.

## Linha de comando

A CLI exige um arquivo UTF-8 com 3 a 10 títulos de atividades revisados, um por
linha. No PowerShell, o padrão é `data/atividades.txt`, configurável com
`-Atividades`. No WSL, informe `--activities data/atividades.txt`.
O calendário é recalculado a partir da data inicial, do módulo e dos feriados.
O padrão é segunda a sexta, 08h às 14h; na CLI Python/WSL, use `--start-time`,
`--end-time`, `--weekdays` (0=segunda, 6=domingo) e `--exclude DD/MM/AAAA` para
ajustar. A data final calculada é exibida antes da geração.
Todas as entradas passam pela mesma validação de módulo, calendário e atividades.

Para processar uma mensagem padronizada diretamente pelo PowerShell, sem
abrir uma interface gráfica:

```powershell
.\gerar.ps1
```

No WSL, o equivalente é:

```bash
./gerar.sh --activities data/atividades.txt
```

Opções úteis:

```powershell
.\gerar.ps1 -SemIA
.\gerar.ps1 -Modelo llama3.1:8b
.\gerar.ps1 -Saida output/demandas/aluno_exemplo
.\gerar.ps1 -Sobrescrever
```

No WSL, as opções seguem o formato da linha de comando, por exemplo:

```bash
./gerar.sh --activities data/atividades.txt --sem-ia
./gerar.sh --activities data/atividades.txt --model llama3.1:8b
./gerar.sh --activities data/atividades.txt --output output/demandas/aluno_exemplo --overwrite
```

## Campos e validações

Os dados são agrupados em aluno, dados acadêmicos, empresa, responsável técnico,
estágio e seguro. O sistema verifica:

- presença dos 39 campos obrigatórios finais;
- formato de CPF, CNPJ, e-mails e datas;
- ordem cronológica das datas;
- cobertura do seguro durante o estágio;
- compatibilidade entre área, conselho e cargo profissional;
- duplicidades e trechos não reconhecidos da mensagem;
- placeholders no corpo, tabelas, cabeçalhos, rodapés e caixas de texto.

## Estrutura

```text
stageflow_ia/
|-- .streamlit/config.toml
|-- data/mensagem_zap.example.txt
|-- src/stageflow/
|   |-- academics.py       # módulos e cargas por curso/semestre
|   |-- activities.py      # distribuição e prompt de atividades
|   |-- scheduling.py      # calendário e feriados
|   |-- repository.py      # empresas e histórico no SQLite local
|   |-- fields.py          # catálogo único dos campos
|   |-- models.py          # objetos de domínio
|   |-- extraction.py      # regras, Ollama e estratégia híbrida
|   |-- validation.py      # erros e avisos determinísticos
|   |-- enrichment.py      # datas e campos derivados
|   |-- template_engine.py # substituição de placeholders
|   |-- documents.py       # geração transacional dos três DOCX
|   |-- workflow.py        # caso de uso independente da interface
|   |-- ui.py              # interface Streamlit
|   `-- cli.py             # linha de comando
|-- templates/
|-- tests/
|-- executar.ps1
|-- executar.sh
|-- gerar.ps1
|-- gerar.sh
`-- requirements.txt
```

## Testes

A partir da raiz, em ambiente Python com as dependências do projeto:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
python -m compileall -q src desktop tests
```

No PowerShell, defina `$env:PYTHONPATH = "src"` antes dos comandos Python.
Para verificar a interface desktop, execute `npm ci` e `npm run build`
dentro de `desktop/ui`.

No WSL com o ambiente virtual já configurado:

```powershell
wsl.exe -d Ubuntu -- bash -lc 'cd /mnt/d/Projetos/stageflow_ia && PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v'
```

Também é possível validar a compilação:

```powershell
wsl.exe -d Ubuntu -- bash -lc 'cd /mnt/d/Projetos/stageflow_ia && .venv/bin/python -m compileall -q src tests'
```

## Aplicativo local para Windows

A versão desktop fica em `desktop/`. A interface React organiza pedidos,
rascunhos e documentos e usa o banco SQLite e as regras Python do StageFlow.
A versão Streamlit continua disponível pelo comando habitual.

Compile a versão completa em um PowerShell do Windows com Python e Node.js
disponíveis:

```powershell
.\desktop\build.ps1
```

Abra `output\desktop\StageFlow.exe` para iniciar o aplicativo. Dentro deste
repositório, o executável usa os dados, modelos e saída da pasta do projeto.
Fora do repositório, a pasta usada é `%LOCALAPPDATA%\StageFlow`. É possível
escolher outra pasta com o argumento `--workspace`. Os modelos existentes
são mantidos e as cópias iniciais são instaladas apenas para arquivos ausentes.

A compilação completa inclui o gerador de DOCX, o calendário e uma janela
WebView2. A compilação de avaliação de interface usa uma janela de aplicativo
do Chrome ou Edge se o WebView2 integrado estiver indisponível. O Ollama é
opcional e continua sendo um serviço local separado.

### Operação no Desktop

Use Ctrl + K para buscar pedidos ou Ctrl + Alt + N para cadastrar um.
No painel e nas listas de pedidos, clique no status para alterar a produção.
Clique no pagamento para confirmar o recebimento de hoje ou voltar a marcá-lo
como pendente. A segunda opção remove a data de recebimento. Para registrar
ou corrigir uma data anterior, abra o pedido pelo nome e edite "Recebido em".

O financeiro soma os recebimentos pela data registrada. Use "Ver sem data"
para localizar pagamentos antigos que ainda estão fora dos totais mensais.
Os valores a receber e o calendário de entregas usam o prazo do pedido.

Em Documentos, os indicadores levam às seções de conferência e planejamento.
A revisão do estágio mostra a jornada mensal, incluindo o último dia parcial
e os dias de trabalho excluídos. Selecione a data para ver horários ou o motivo
da pausa. A tabela de frequência continua disponível abaixo do calendário.
Em Histórico, busque pelo aluno, RA ou módulo para localizar versões e demandas.

Cadastre alunos pelo RA e empresas pelo CNPJ. Na conferência, use o cadastro
para preencher campos vazios. No planejamento, consulte a empresa por CNPJ
e reutilize atividades da área. Confira a situação e o módulo antes do cálculo.
Aguarde a indicação de salvamento antes de fechar a janela.

Em Configurações, crie uma cópia do banco. A restauração verifica a integridade
da cópia e cria outra com o estado atual. Feche outras instâncias do programa
e o Streamlit antes de restaurar. As cópias ficam em backups ao lado do banco,
contêm dados pessoais e devem ser protegidas como o banco original.
Guarde separadamente as pastas templates e output/docx.
