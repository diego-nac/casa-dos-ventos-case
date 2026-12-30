# Case Técnico — Engenheiro de Dados (versão Pocket)

## Time de Data Analytics

---

## Contexto

Empresas de energia renovável operam parques eólicos distribuídos por diversas localidades, principalmente no Nordeste brasileiro. O **Operador Nacional do Sistema Elétrico (ONS)** coordena a operação de geração e transmissão no Sistema Interligado Nacional (SIN) e disponibiliza publicamente dados operacionais dos empreendimentos eólicos.

Um fenômeno comum na operação de parques eólicos é o **constrained-off (COFF)**: situações em que a geração de uma usina é restringida pelo operador do sistema por motivos elétricos, energéticos ou de confiabilidade — ou seja, o parque poderia gerar mais, mas é limitado externamente.

Você vai construir um **pipeline de dados enxuto e confiável** sobre esses dados: ingestão automatizada, filtragem, junção, modelagem dimensional e validação. O escopo é restrito às **SPEs da Casa dos Ventos**: junto com este enunciado, você receberá o arquivo `spes_casa_dos_ventos.csv` com as **48 SPEs** da empresa, organizadas em **7 projetos** eólicos.

Esta é a versão **Pocket** do case: o escopo foi dimensionado para caber em poucos dias de trabalho e o volume de dados, para rodar em segundos num notebook comum. Preferimos uma solução menor e bem feita a uma solução grande e incompleta.

---

## Fontes de Dados

Os dados estão disponíveis no portal de **Dados Abertos do ONS**:

1. **Dados de Restrição de Operação por Constrained-off de Usinas Eólicas**
   - URL: <https://dados.ons.org.br/dataset/restricao_coff_eolica_usi>
   - Granularidade: **projeto/complexo eólico**, semi-horário
   - Contém: geração real, geração limitada, disponibilidade, geração de referência, razão e origem da restrição

2. **Dados de Restrição — Detalhamento por Usinas (SPEs)**
   - URL: <https://dados.ons.org.br/dataset/restricao_coff_eolica_detail>
   - Granularidade: **usina/SPE**, semi-horário
   - Contém: velocidade do vento verificada, flag de dado inválido, geração estimada (via curva de potência), geração verificada

Os arquivos são disponibilizados **mês a mês**, em CSV, XLSX e Parquet. Cada arquivo corresponde a um mês de dados.

**Formato:** use os arquivos **Parquet**. Eles somam cerca de 100 MB para todo o período, contra 1,7 GB dos CSVs equivalentes.

**Período solicitado:** os **6 meses mais recentes** publicados pelo ONS, contando o mês corrente mesmo que ainda esteja parcial. Por exemplo, coletando em 21/12/2026, o período vai de **julho/2026 a dezembro/2026**, com dezembro até o dia 20. Registre no README a data em que você coletou os dados.

---

## Conceitos do Domínio

Antes de começar, é importante entender a hierarquia dos empreendimentos eólicos no Brasil:

- **SPE (Sociedade de Propósito Específico):** pessoa jurídica que detém a outorga de uma usina eólica individual. Cada SPE corresponde a um parque eólico específico, com seu próprio CNPJ e registro na ANEEL. Ex: *"Eólica Morro do Estreito I S.A."*. Cada SPE possui um **CEG (Código de Empreendimento de Geração)**, identificador único atribuído pela ANEEL. Nos dados do ONS, o campo `ceg` contém o código completo (ex: `EOL.CV.BA.037102-5.01`). O **núcleo do CEG** (ex: `037102-5`) é o segmento que identifica univocamente a usina — esta é a chave para filtrar as SPEs da Casa dos Ventos usando o arquivo `spes_casa_dos_ventos.csv`.

- **Conjunto / Complexo Eólico:** agrupamento de SPEs que compartilham a mesma infraestrutura de conexão ao sistema elétrico (subestação, linha de transmissão). Ex: *"Conj. Paulino Neves"* (que agrupa as SPEs Paulino Neves I, II, III, etc.). Internamente, a Casa dos Ventos organiza suas SPEs em **projetos**: agrupamentos que reúnem SPEs de um mesmo empreendimento de geração. Um projeto pode corresponder a um ou mais conjuntos/complexos do ONS. A relação SPE → projeto está no arquivo `spes_casa_dos_ventos.csv`.

- **`id_ons`:** identificador atribuído pelo ONS a cada agente do sistema. **Atenção:** este campo aparece em ambos os datasets, mas identifica entidades de **granularidades diferentes**:
  - No dataset de **usinas** (dataset 1), o `id_ons` identifica o **conjunto/complexo** (ex: `CJU_MAPLN`).
  - No dataset de **detalhamento** (dataset 2), o `id_ons` identifica a **SPE individual** (ex: `MAEDT1`).
  - **Para SPEs que pertencem a um conjunto, os domínios não se cruzam**: o `id_ons` da SPE não aparece no dataset de usinas, e o do conjunto não aparece no detalhamento. É o caso de todas as SPEs da Casa dos Ventos. A exceção são usinas isoladas, fora de qualquer conjunto, que o ONS identifica com o mesmo `id_ons` nos dois datasets.

Essa distinção é fundamental para a **junção dos datasets** (Parte 1) e para a **modelagem dimensional** (Parte 2): o fato no nível SPE deve se ligar à dimensão do conjunto correspondente, não por `id_ons`, mas pela chave correta — investigue as colunas disponíveis para identificá-la.

---

## Tarefas

### Parte 1 — Coleta, Filtragem e Junção

1. **Coleta automatizada**: escreva um script Python que baixe programaticamente os 6 meses de **ambos os datasets** em Parquet. Os arquivos estão num bucket S3 público da AWS — explore as páginas dos datasets para identificar o padrão de URL e parametrize a coleta para qualquer intervalo de meses. Re-executar a coleta não deve baixar de novo um mês que já está em disco e não mudou, mas deve atualizar os meses que o ONS ainda está atualizando: o corrente, parcial, e em geral também o anterior.

2. **Qualidade de dados**:
   - Identificar e tratar valores nulos e duplicatas.
   - Filtrar dados de vento inválidos (flag disponível no dataset de detalhamento).
   - Produzir um breve relatório de qualidade: percentual de nulos por coluna, registros descartados e o motivo.

3. **Filtragem — SPEs Casa dos Ventos**: usando o arquivo `spes_casa_dos_ventos.csv`, filtre o dataset de detalhamento para manter apenas as SPEs da Casa dos Ventos. Para isso, extraia o **núcleo do CEG** da coluna `ceg` dos dados brutos e cruze com a coluna `ceg` do CSV. Em seguida, filtre o dataset de usinas para manter apenas os conjuntos que contêm SPEs da Casa dos Ventos. Adicione a coluna `projeto` a cada SPE com base no de-para fornecido.

4. **Junção dos datasets**: relacione o dataset de **detalhamento** (SPE) com o dataset de **usinas** (conjunto) pela chave lógica apropriada. Documente a chave escolhida, o tipo de join e as perdas no merge (quantas linhas ou SPEs ficaram sem par, e por quê).

---

### Parte 2 — Modelagem de Dados

1. **Modelo dimensional**: projete um star schema para o domínio de constrained-off eólico, com:
   - ao menos uma tabela **fato** (diga a granularidade e as métricas);
   - as **dimensões** necessárias para refletir a hierarquia projeto → conjunto → SPE, além do tempo;
   - chaves primárias e estrangeiras documentadas.

2. **Justificativas de design** (curtas, no README):
   - Por que essa granularidade para a fato?
   - Alguma dimensão precisaria de Slowly Changing Dimension (SCD)? De qual tipo?

3. **Implementação**: implemente o modelo em **DuckDB** (recomendado) ou SQLite e popule as tabelas com os dados da Parte 1.

---

### Parte 3 — Pipeline

Organize o código das Partes 1 e 2 como um pipeline que roda de ponta a ponta com **um único comando**:

1. **Arquitetura ELT**: separe as etapas `extract` → `load` → `transform` em funções ou módulos independentes. No paradigma ELT, os dados brutos são carregados primeiro no destino (ex: DuckDB) e as transformações rodam no próprio banco, em SQL.

2. **Idempotência**: re-executar o pipeline não pode duplicar dados.

3. **Logging**: use `logging` (não `print`) com níveis adequados (INFO, WARNING, ERROR).

4. **Retry de download**: falhas transitórias de download (timeout, erro 5xx) devem ser tentadas de novo antes de desistir; um mês indisponível deve gerar um aviso no log, sem derrubar o pipeline.

5. **Parametrização**: o período de coleta e o diretório de saída devem ser configuráveis por variável de ambiente, arquivo de configuração ou argumento de linha de comando.

---

### Parte 4 — Validação de Dados

Implemente **validações automatizadas**, executadas ao final do pipeline, que reportem o resultado de cada checagem:

1. **Schema**: as colunas esperadas existem e têm os tipos corretos.

2. **Regras de negócio**:
   - geração não pode ser negativa;
   - velocidade de vento entre 0 e 40 m/s;
   - geração limitada não deve exceder a geração de referência.

3. **Completude**: percentual de timestamps semi-horários esperados vs. recebidos por projeto, com alerta para projetos abaixo de um limite configurável.

4. **Integridade referencial**: toda linha das fatos aponta para uma linha existente em cada dimensão (sem registros órfãos).

Pode usar a biblioteca de sua preferência (Pandera, Pydantic, Great Expectations) ou uma implementação própria.

---

### Parte 5 — README

Um **README.md** na raiz da solução com:

- instruções de instalação e execução (do clone ao pipeline rodando);
- as decisões de design: chave de join e perdas, granularidade da fato, SCD;
- o que você faria a seguir se tivesse mais tempo.

---

## Fora do escopo

Para manter o case dentro do prazo, **não** pedimos API REST, orquestração, particionamento em Parquet nem proposta de arquitetura em nuvem. Esses temas podem aparecer como conversa na entrevista técnica, sem necessidade de código.

---

## Entregáveis

- **Código Python estruturado** (não notebooks) com separação clara de módulos.
- **README.md** na raiz da solução.
- **`requirements.txt`** ou `pyproject.toml` com as dependências.
- Repositório no **GitHub** (público ou privado com acesso concedido).

---

## Prazo

**7 dias corridos** a partir do recebimento.

---

## Critérios de Avaliação

| Critério | Peso | O que avaliamos |
|---|---|---|
| **Coleta, filtragem e junção** | 30% | Coleta parametrizável que não rebaixa mês que não mudou e atualiza os meses em aberto; relatório de qualidade; **filtragem das SPEs Casa dos Ventos via núcleo do CEG**; **chave de join SPE↔conjunto correta, com perdas no merge documentadas** |
| **Modelagem dimensional** | 25% | Separação entre dimensões de conjunto e SPE (reflete a hierarquia real); granularidade da fato justificada; chaves coerentes; discussão de SCD |
| **Pipeline** | 25% | Separação clara E→L→T; idempotência real (re-executar não duplica); logging com níveis adequados; retry de download; parametrização |
| **Validação de dados** | 15% | Schema, regras de negócio, completude por projeto e **integridade referencial** entre fatos e dimensões |
| **README** | 5% | Instruções que funcionam na primeira tentativa; decisões de design explicadas |

---

## Observações Importantes

- Valorizamos **engenharia de software pragmática**: código legível, modular e testável — mas sem over-engineering. Abstrações devem existir por um motivo claro.
- O uso de ferramentas de IA (ChatGPT, Copilot, etc.) é permitido como auxílio, mas **você deverá apresentar e defender o case em uma entrevista técnica ao vivo**. Será esperado que você consiga explicar cada decisão, cada linha de código e cada conceito utilizado.
- O pipeline deve processar as 48 SPEs da Casa dos Ventos de ponta a ponta.

Boa sorte!
