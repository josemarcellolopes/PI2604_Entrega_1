# PI – Apoio Decisório aos Negócios | Preços de Combustíveis (ANP)

Pipeline de dados em **arquitetura medalhão (Bronze → Silver → Gold)** que transforma a
*Série Histórica de Preços de Combustíveis* da **ANP** em um **modelo dimensional (esquema estrela)**
no **MySQL**, processado com **Python + Apache Spark (PySpark)** e totalmente conteinerizado com **Docker**.

## Dados do projeto

| Item | Valor |
| --- | --- |
| **Instituição** | SENAC EAD |
| **Curso** | Superior de Tecnologia em Banco de Dados |
| **Disciplina** | Projeto Integrador: Apoio Decisório aos Negócios (5º semestre) |
| **Equipe** | PI2604 |
| **Turma** | 2604 |
| **Professora orientadora** | Carolina Penteado Gerace Bouix |
| **Etapa** | Primeira Etapa (versão preliminar, 40% da nota) em revisão final: falta exportar o PDF e enviar (ver `docs/PENDENCIAS_ETAPA1.md`); versão final em andamento |
| **Ano** | 2026 |

## Equipe e responsabilidades

| Integrante | Matrícula | Primeira Etapa | Versão final |
| --- | --- | --- | --- |
| Airon Leonardo do Monte Rufino | 1143049053 | Engenharia de dados: fonte ANP, dicionário de dados, extração e camada **bronze** (`etl/pipeline/extract`, `etl/pipeline/bronze`) | Carga incremental de novos semestres e publicação dos códigos no repositório |
| Douglas Neitzke Da Silva | 1143119869 | Apoio em engenharia de dados: conferência do dicionário de dados, testes da extração e da camada **bronze** | Testes da carga incremental de novos semestres |
| Ingrid Couto Rosin | 1142538188 | Qualidade de dados: regras, quarentena, deduplicação, outliers e testes da camada **silver** (`etl/pipeline/silver`, `etl/tests`) | Monitoramento de qualidade e segurança (auditoria, acessos, backup) |
| João Pedro Lopes dos Santos | 1142746597 | Modelagem dimensional: perguntas de negócio, KPIs, esquema estrela, agregados e views da camada **gold** (`etl/pipeline/gold`, `docker/mysql/init/04*`, `05*`) | Painéis de visualização (Metabase ou ferramenta indicada) |
| José Marcello Lopes de Oliveira | 1141535014 | *Tech lead* da equipe (decisões técnicas, divisão das frentes, revisão e integração do código) e arquitetura e infraestrutura: Docker, MySQL, cluster Spark, orquestração e auditoria (`docker/`, `docker-compose.yml`, `etl/main.py`, `etl/pipeline/common`) | *Tech lead* da versão final e publicação da solução em nuvem |
| Juliano Detoni | 1143157062 | Apoio em modelagem dimensional: validação dos KPIs, agregados e views da camada **gold** com consultas SQL | Consultas SQL de apoio aos painéis |
| Patrick Jose Rangel Penna | 1143028349 | Apoio em arquitetura e infraestrutura: testes do ambiente Docker e do pipeline completo, revisão dos scripts SQL | Apoio à publicação em nuvem |
| Stella de Lima Bezerra | 1143125743 | Documentação e normalização ABNT: relatório, referências, figuras e quadros (`docs/`) | Vídeo de demonstração e documentação final |

## Arquitetura

```mermaid
flowchart LR
    A[Portal de Dados Abertos ANP<br/>ca-AAAA-SS.zip] -->|EXTRACT<br/>requests + validação| L[(Landing<br/>CSV + manifesto JSON)]
    L -->|Spark CSV reader| B[(anp_bronze<br/>dado bruto + linhagem)]
    B -->|limpeza, tipagem,<br/>validação, dedup, outliers| S[(anp_silver<br/>dado confiável)]
    S -->|modelagem dimensional| G[(anp_gold<br/>esquema estrela + agregados)]
    G --> V[BI / Metabase<br/>etapa final]
    M[(anp_metadados<br/>auditoria + qualidade)] -.-> B & S & G
```

| Serviço (container) | Função | Porta |
| --- | --- | --- |
| `pi-mysql` | MySQL 8.4 com os bancos `anp_bronze`, `anp_silver`, `anp_gold`, `anp_metadados` | 3307 |
| `pi-spark-master` | Spark 3.5.3 Master (standalone) | 8080 (UI), 7077 |
| `pi-spark-worker` | Spark Worker (2 cores / 1,5 GB) | 8081 (UI) |
| `pi-etl` | Driver PySpark – executa o pipeline (`profile: etl`) | 4040 (UI do job) |
| `pi-adminer` | Interface web para consultar o MySQL | 8082 |
| `pi-metabase` | Visualização (etapa final, `profile: viz`) | 3000 |

## Como executar

Pré‑requisitos: Docker Desktop (≥ 4 GB de memória) e `make` (opcional).

```bash
cp .env.example .env      # opcional: ajusta senhas, portas e semestres
make build                # constrói a imagem Spark/ETL
make etl                  # sobe a infraestrutura e roda extract -> bronze -> silver -> gold
make test                 # testes unitários das regras da camada silver
```

Sem `make`:

```bash
docker compose build
docker compose up -d mysql spark-master spark-worker adminer
docker compose run --rm etl python3 main.py --etapa all
```

Etapas individuais: `python3 main.py --etapa extract|bronze|silver|gold [--periodos 2024-02,2025-01]`.

Acesso ao banco: Adminer em <http://localhost:8082> (servidor `mysql`, usuário `etl_user`, senha `etl_pi2604`)
ou `make mysql`. O usuário somente leitura `bi_reader` / `bi_pi2604` enxerga apenas a camada gold.

## Camadas

| Camada | Banco | Conteúdo | Regras |
| --- | --- | --- | --- |
| Landing | `data/landing/` | ZIP + CSV originais + `_manifesto.json` | hash SHA‑256, validação do layout (16 colunas), detecção de encoding, idempotente |
| **Bronze** | `anp_bronze` | `precos_combustiveis_raw` – todas as colunas como texto | linhagem (`_periodo`, `_arquivo_origem`, `_url_origem`, `_hash_linha`, `_dt_ingestao`); reprocessamento por período |
| **Silver** | `anp_silver` | `precos_combustiveis` (tipado) + `registros_rejeitados` (quarentena) | trim/caixa alta, CNPJ/CEP só dígitos, datas e decimais BR, domínios (UF, região, produto), faixa de preço, deduplicação, outliers por IQR |
| **Gold** | `anp_gold` | `fato_preco_combustivel`, 5 dimensões, 2 agregados, 4 views | chaves substitutas, FKs, reconciliação silver × fato |
| Metadados | `anp_metadados` | `execucao_etl`, `verificacao_qualidade` | auditoria de cada etapa e de cada regra de qualidade |

## Modelo dimensional (gold)

```mermaid
erDiagram
    dim_tempo ||--o{ fato_preco_combustivel : sk_tempo
    dim_produto ||--o{ fato_preco_combustivel : sk_produto
    dim_localidade ||--o{ fato_preco_combustivel : sk_localidade
    dim_revenda ||--o{ fato_preco_combustivel : sk_revenda
    dim_bandeira ||--o{ fato_preco_combustivel : sk_bandeira
    dim_localidade ||--o{ dim_revenda : sk_localidade
    fato_preco_combustivel {
        int sk_tempo PK
        int sk_produto PK
        int sk_revenda PK
        int sk_localidade FK
        int sk_bandeira FK
        decimal valor_venda
        decimal valor_compra
        decimal margem_bruta
        tinyint qtd_coleta
        tinyint flag_outlier
    }
```

Grão: **uma coleta de preço de um produto, em uma revenda, em um dia**.

## Estrutura do repositório

```text
├── docker-compose.yml          # MySQL, Spark master/worker, ETL, Adminer, Metabase
├── docker/
│   ├── spark/Dockerfile        # Python 3.11 + Java 17 + PySpark 3.5.3 + MySQL Connector/J
│   └── mysql/init/             # DDL das camadas, metadados e views analíticas
├── etl/
│   ├── main.py                 # orquestrador (--etapa extract|bronze|silver|gold|all)
│   ├── pipeline/
│   │   ├── config.py
│   │   ├── common/             # SparkSession, JDBC, PyMySQL, auditoria
│   │   ├── extract/            # download + validação da fonte
│   │   ├── bronze/             # ingestão bruta
│   │   ├── silver/             # transformações e regras de qualidade
│   │   └── gold/               # modelo dimensional e agregados
│   └── tests/                  # testes unitários (pytest + PySpark)
├── docs/relatorio/             # relatório ABNT da etapa 1
└── data/landing/               # arquivos baixados (ignorado no git)
```

## Fonte de dados

AGÊNCIA NACIONAL DO PETRÓLEO, GÁS NATURAL E BIOCOMBUSTÍVEIS (ANP). **Série histórica de preços de combustíveis e de GLP**.
Brasília: ANP, 2026. Disponível em:
<https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis>.
Dados abertos governamentais.
