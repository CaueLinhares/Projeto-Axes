# Projeto Axes

**Do portfólio ao protótipo de uma plataforma de OKRs.** Este repositório de estudos usa dados fictícios e duas aplicações separadas, ambas em Python 3.11+:

- **Parte 1 — Axes v0.1 (`axes.py`)**: cadastro, edição, remoção, relatório de atingimento e persistência em CSV.
- **Parte 2 — OKR Core inicial (`okr.py`)**: cadastro de áreas, colaboradores fictícios, ciclos, objetivos e resultados-chave (KRs) em SQLite.


**Situação:** a Parte 1 — Axes v0.1 foi validada localmente, com 6 testes automatizados aprovados, e publicada no GitHub.

A Parte 2 — OKR Core inclui cadastros, gestão de responsáveis, edição, exclusão protegida e histórico mensal de check-ins em SQLite. A Sprint 03 acrescenta análises e alertas determinísticos; dashboards, permissões e agente de IA ficam para próximas versões.


## Requisitos

- Windows, macOS ou Linux
- Python **3.11 ou superior**
- VS Code e extensão Python (recomendados)
- Git instalado para versionamento/publicação
- Os programas de terminal usam a biblioteca padrão; a API e seus testes usam as dependências em `requirements.txt`.

## Estrutura

```text
Projeto-Axes/
├── axes.py                   # Menu da Parte 1 (terminal)
├── axes_core.py              # Regras e persistência CSV
├── okr.py                    # Menu da Parte 2 (terminal)
├── okr_core.py               # Regras e persistência SQLite
├── dados/
│   └── departamentos.csv     # Exemplo fictício da Parte 1
├── tests/
│   ├── test_axes_core.py
│   └── test_okr_core.py
├── docs/
│   └── ETAPAS.md
├── .gitignore
└── README.md
```

## Como rodar

Abra a **pasta inteira do projeto** no VS Code (Arquivo > Abrir Pasta). No terminal, confira:

```powershell
python --version
```

### Parte 1 — Sistema básico

```powershell
python axes.py
```

Opções: **1** cadastrar/atualizar, **2** remover com confirmação, **3** relatório, **0** sair.

Exemplo: cadastre o departamento `PESQUISA`, com `7` contratações e meta `10`. O relatório exibirá 70%. Saia, abra o programa de novo e confirme que PESQUISA continua lá. Para atualizar, repita o nome, responda `S` e digite os novos números.

Os dados reais deste programa estão em `dados/departamentos.csv`. A função de salvamento primeiro escreve em um arquivo temporário e depois substitui o CSV, reduzindo o risco de deixar o arquivo pela metade em caso de falha.

### Parte 2 — OKR Core (primeiro protótipo)

```powershell
python okr.py
```

No menu, siga **esta ordem**:

1. Cadastrar uma **área** (ex.: PESSOAS E CULTURA). Guarde o ID exibido.
2. Cadastrar um **colaborador fictício** e informar o ID da área.
3. Cadastrar um **ciclo**, por exemplo **2027, trimestre 1**.
4. Cadastrar um **objetivo**, informando IDs de área e ciclo.
5. Cadastrar um **KR**, informando o ID do objetivo, linha de base, meta, unidade e direção (`aumentar`/`diminuir`).
6. Consultar os registros pela opção **6**.
7. Registrar um check-in pela opção **7**, informando KR, ano, mês, valor realizado e observação opcional.
8. Consultar o histórico cronológico de um KR pela opção **8**.

Exemplo fictício de KR: *Reduzir o tempo médio de contratação de 45 para 30 dias*. Valores: **45** (início), **30** (meta), **dias** (unidade), **diminuir** (direção).

Esse programa cria automaticamente `dados/axes_okr.db`, que **não será enviado ao Git** porque o `.gitignore` ignora bancos locais. A API local é descrita abaixo.

Na Sprint 02, as opções **9** e **10** editam e excluem áreas, colaboradores, objetivos e KRs. A edição solicita todos os campos; informe um responsável vazio para remover a associação. Objetivos e KRs também aceitam responsáveis no cadastro: o colaborador deve pertencer à área do objetivo. Para mudar a área de um colaborador, primeiro remova suas responsabilidades. Para mudar a área de um objetivo sem histórico, os responsáveis de seus KRs devem pertencer à nova área. A exclusão exige confirmação e é bloqueada quando há registros relacionados, inclusive check-ins; não há exclusão em cascata. KRs com check-ins não podem mudar linha de base, meta, direção, unidade ou objetivo, e objetivos com check-ins não podem mudar de área ou ciclo. Essas restrições preservam o significado e a atribuição do histórico. Bancos anteriores são abertos sem migração ou exclusão de dados; associações antigas entre áreas diferentes permanecem intactas, mas devem ser corrigidas ao editar o respectivo objetivo ou KR.

A opção **11** consulta progresso de KR, objetivo, área ou ciclo. Para cada KR usa-se o check-in mais recente por ano e mês. Objetivos, áreas e ciclos calculam a média simples dos progressos dos KRs que possuem check-in, sem limitar regressões ou superações; áreas abrangem todos os seus ciclos, e ciclos todas as áreas. KRs sem check-in ficam fora da média; as quantidades com e sem check-in são exibidas. Se nenhum KR tiver check-in, o progresso é ausente e o status é **sem check-in**; um check-in na linha de base é **0%** e **em andamento**. Os demais status são **em andamento** abaixo de 100%, **meta atingida** em 100% e **meta superada** acima de 100%.

O check-in deve pertencer ao trimestre e ano do ciclo do KR e conter valor numérico finito. Cada KR aceita somente um registro por mês; duplicatas são rejeitadas. A tabela é criada ao abrir o banco existente, sem substituir os cadastros. A data de registro é gravada em UTC. O progresso de cada valor é `(realizado - inicial) / (meta - inicial) × 100`, tanto para aumento quanto redução: 0% representa a linha de base, 100% a meta, valores negativos indicam regressão e valores acima de 100% indicam superação.

## Testes automatizados

```powershell
python -m unittest discover -s tests -v
```

Os testes cobrem as funcionalidades originais e os check-ins, incluindo persistência, períodos, duplicidade e progresso. Isso é uma base de testes, **não** um selo de segurança ou qualidade de produção.

## Git e GitHub

Antes de publicar, leia **[docs/ETAPAS.md](docs/ETAPAS.md)**. Resumo:

```powershell
git --version
git init
git status
git add .
git diff --cached --stat
git commit -m "feat: estrutura inicial do Axes com CSV e OKR Core"
git branch -M main
```

Depois de criar um repositório vazio no GitHub (sem README automático), conecte o remoto. **Substitua `SEU_USUARIO` pelo seu usuário**, e escolha se o repositório será público ou privado:

```powershell
git remote add origin https://github.com/SEU_USUARIO/projeto-axes.git
git push -u origin main
```

**Se o seu projeto já tem um repositório Git**, **não** execute `git init` ou `git remote add origin` às cegas: primeiro confira `git status` e `git remote -v`; mantenha o histórico existente.

## Escopo e segurança

- Usar **somente dados fictícios**, especialmente nas demonstrações públicas.
- Não colocar dados corporativos, senhas, chaves, arquivos `.env` ou bancos locais no repositório.
- O uso atual é individual e local. **Não** há login, permissão por área, auditoria, criptografia de banco nem isolamento entre empresas. **Não é adequado à produção empresarial**.
- A evolução sugerida inclui comparação temporal, alertas, dashboard e agente de IA com acesso controlado.

## Próxima evolução

A próxima evolução pode explorar visualizações e permissões.

## Sprint 03 — Analytics e alertas

A opção **12** do menu consulta o resumo executivo, comparações por área e por ciclo e a análise de cada KR. Informe uma data de referência em `AAAA-MM-DD` ou deixe vazia para usar a data local atual. Também é possível usar `OKRAnalytics(core).analisar(data)`, com `date`, texto ISO ou `None`. A análise lê o banco existente sem alterar o esquema ou os dados.

A análise histórica é mensal, não diária: usa somente check-ins de competências anteriores ao mês da data de referência, mesmo que já exista check-in do mês em andamento. Expectativa, tendências, comparações, consolidações e alertas seguem o mesmo corte. Utiliza os cadastros atuais e não reconstrói o estado exato do banco no passado; a data de registro do check-in não é usada como data de realização.

A expectativa é **linear**: 0%, 1/3, 2/3 ou 100% conforme os meses completos do trimestre. Um mês só é encerrado no primeiro dia do mês seguinte. Atrasos são os meses encerrados do ciclo sem check-in, inclusive lacunas anteriores; o mês atual e ciclos futuros não geram atraso. O progresso atual abaixo da expectativa gera alerta apenas quando existe check-in. Os dois últimos check-ins disponíveis determinam evolução positiva, regressão ou estagnação; com menos de dois não há tendência. Ausência não é zero: médias excluem KRs sem check-in e são ausentes quando não há dados. As metas atingidas incluem progresso igual ou superior a 100%, sem limitar valores.

Alertas são regras explicáveis, sem IA: regressão tem gravidade alta; estagnação e progresso abaixo do esperado, média; check-ins atrasados têm gravidade média para um mês e alta para dois ou três. Cada alerta contém seu motivo. Um KR pode ter vários alertas. Os resumos de áreas abrangem todos os ciclos e os de ciclos abrangem todas as áreas, incluindo grupos sem KRs. Os totais incluem KRs de ciclos futuros, que não têm progresso até o respectivo período; a contagem com e sem check-in explicita a cobertura.


## Sprint 04.1 — API REST local

A API usa o mesmo SQLite `dados/axes_okr.db` e as regras de `okr_core.py` e `okr_analytics.py`. Caso não exista, o banco e suas tabelas são criados na primeira consulta ao banco; os cadastros existentes são preservados. Use exclusivamente dados fictícios. A API não oferece escrita nem autenticação e deve ser usada apenas localmente.

No PowerShell, a partir da pasta do projeto, com Python 3.11 instalado:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Acesse `http://127.0.0.1:8000/docs` para o Swagger ou `http://127.0.0.1:8000/redoc` para a documentação alternativa. Para executar todos os testes:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Os testes da API criam um banco temporário isolado e não usam o banco local. Rotas GET:

- `/saude` — estado do serviço.
- `/areas`, `/colaboradores`, `/ciclos`, `/objetivos`, `/krs` — listas; acrescente `/{id}` para um registro.
- `/krs/{id}/checkins` — histórico em ordem de competência, com progresso.
- `/krs/{id}/progresso`, `/objetivos/{id}/progresso`, `/areas/{id}/progresso`, `/ciclos/{id}/progresso` — progresso e consolidações.
- `/analytics` e `/alertas` — aceitam `?referencia=AAAA-MM-DD`; sem parâmetro usam a data local atual. Os analytics consideram somente competências anteriores ao mês de referência, como descrito na Sprint 03.

IDs devem ser inteiros positivos. Registros inexistentes retornam 404; parâmetros inválidos, 422; métodos não suportados, 405. Listas vazias retornam `[]`.

Resultados calculados `Decimal`, incluindo percentuais e variações, são **strings JSON** sem arredondamento adicional (por exemplo, `"33.333333333333333333333333333333333333333333333333"`); valores ausentes são `null`. A precisão corresponde aos cálculos do núcleo, não converta essas strings para ponto flutuante quando precisar preservá-la. Valores originais armazenados em colunas SQLite `REAL` são números JSON e mantêm a precisão de ponto flutuante já existente no banco; IDs e contagens são inteiros. Datas são strings ISO `AAAA-MM-DD`.

Arquivos desta entrega: `api/__init__.py`, `api/main.py`, `requirements.txt` e `tests/test_api.py`.

## Sprint 04.2 — Interface web

O frontend em `frontend/` usa React, TypeScript, Vite, React Router e Recharts. É somente leitura: o cliente HTTP centralizado acessa a API pelo proxy local do Vite. Os cálculos, tendências e alertas vêm do backend; o histórico exibido exclui a competência do mês de referência. Os cadastros são atuais, inclusive ao consultar datas passadas. A logo oficial é carregada automaticamente; a marca textual é usada como alternativa se a imagem não estiver disponível.

Em dois terminais PowerShell, na raiz do projeto (Python 3.11+ e Node.js LTS necessários):

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Abra o endereço local informado pelo Vite. A API cria o banco local caso ainda não exista; mantenha o serviço restrito ao computador. Para verificar:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd frontend
npm.cmd test
npm.cmd run lint
npm.cmd run build
```

### Revisão técnica e homologação

A evolução na Visão geral mostra check-ins reais de um resultado selecionado, anteriores ao mês da referência. Na Intelligence, a diferença em pontos percentuais é uma subtração exata das strings decimais retornadas; tendências e alertas são fornecidos pelo motor. A data histórica não reconstrói cadastros passados. Para personalizar a logo, siga `frontend/public/brand/README.md`.

A auditoria inicial apontou React Router (produção: redirecionamento, hidratação SSR e negação de serviço), Vitest e suas dependências `@vitest/mocker` e `tinypool` (desenvolvimento: leitura de arquivos, injeção e execução de código em cenários vulneráveis). Foram atualizados React Router para 7.18.7 e Vitest para 4.1.12; a auditoria posterior não apontou vulnerabilidades. Reexecute `npm.cmd audit` periodicamente, pois os avisos mudam. Os gráficos são carregados sob demanda para reduzir o carregamento inicial.

Para homologar, inicie os dois servidores conforme acima; confira as quatro páginas em telas desktop e móvel, ambos os temas e a navegação por teclado. Alterne a data de referência e compare os números com `/analytics?referencia=AAAA-MM-DD` e o histórico de check-ins, inclusive resultados sem dados e com zero. A API e o frontend devem permanecer locais.

### Marca e execução local

A logo oficial é carregada automaticamente a partir de `frontend/public/brand/axes-logo.png`; não é necessário configurar variáveis para executar a interface. Para personalização opcional, consulte `frontend/public/brand/README.md`. Execute a API e o Vite nos dois terminais PowerShell descritos acima e mantenha ambos em localhost.
