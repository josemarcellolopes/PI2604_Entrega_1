"""Gera as planilhas da Primeira Etapa exigidas pelo item 5 do Manual do PI.

- Planilha da equipe: compila o conteúdo do relatório nos itens introdução, justificativa,
  desenvolvimento, conclusão e bibliografia, com os responsáveis e os editores.
- Planilha da atividade individual: uma por integrante, com a produção de cada um em tópicos.

O conteúdo vem do Quadro 8 do relatório e é um RASCUNHO: cada integrante deve revisar a própria
planilha e preencher as células amarelas (data e confirmação).

Cada integrante entrega o próprio pacote: a saída tem uma pasta por integrante com o relatório em PDF
(copiado de <pasta_de_saida>/PI2604_Etapa1_Relatorio_ANP.pdf, se existir), a planilha da equipe e a
planilha individual.

Uso: python3 gerar_planilhas.py <pasta_de_saida>   (requer openpyxl)
"""
import shutil
import sys
import unicodedata
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

EQUIPE = "PI2604"
CURSO = "Superior de Tecnologia em Banco de Dados – Centro Universitário Senac (Senac EAD)"
DISCIPLINA = "Projeto Integrador: Apoio Decisório aos Negócios (5º semestre)"
PROFESSORA = "Carolina Penteado Gerace Bouix"
TURMA = "2604"
ETAPA = "Primeira Etapa – versão preliminar (40% da nota)"
TITULO = ("Painel de inteligência de preços de combustíveis: pipeline de dados em arquitetura "
          "medalhão com Apache Spark e MySQL")

# Matrículas iguais às da folha de rosto (MATRICULAS em gerar_relatorio.js); vazio = não informada
INTEGRANTES = [
    {
        "nome": "Airon Leonardo do Monte Rufino", "matricula": "1143049053",
        "papel": "Engenharia de dados – extração e bronze",
        "itens": [
            ("Escolha da fonte de dados", "Pesquisa e escolha da série histórica de preços da ANP; levantamento de volume, layout e periodicidade", "2.1; Quadro 1", "—"),
            ("Dicionário de dados", "Descrição das 16 colunas da fonte e do tratamento de cada uma no ETL", "Quadro 1", "—"),
            ("Extração", "Download com retentativas, validação de layout, detecção de codificação, hash SHA-256 e manifesto JSON", "4.1; Quadro 6", "etl/pipeline/extract/download_anp.py"),
            ("Camada bronze", "Ingestão do CSV no MySQL com todas as colunas como texto e colunas de linhagem", "4.2", "etl/pipeline/bronze/ingestao.py; docker/mysql/init/02_bronze.sql"),
        ],
    },
    {
        "nome": "Douglas Neitzke Da Silva", "matricula": "1143119869",
        "papel": "Apoio em engenharia de dados – extração e bronze",
        "itens": [
            ("Dicionário de dados", "Conferência do dicionário de dados com o layout real dos arquivos da ANP", "Quadro 1", "—"),
            ("Extração", "Testes do download e da validação de layout", "4.1", "etl/pipeline/extract/download_anp.py"),
            ("Camada bronze", "Verificação da carga e das contagens na camada bronze", "4.2; Tabela 1", "docker/mysql/init/02_bronze.sql"),
        ],
    },
    {
        "nome": "Ingrid Couto Rosin", "matricula": "1142538188",
        "papel": "Qualidade de dados – silver",
        "itens": [
            ("Regras de qualidade", "Regras de limpeza, padronização, tipagem e validação de domínios", "4.3; Quadro 7", "etl/pipeline/silver/transformacoes.py"),
            ("Quarentena e deduplicação", "Registros rejeitados com motivo; deduplicação por CNPJ, produto e data", "4.3; Tabela 2", "etl/pipeline/silver/processamento.py; docker/mysql/init/03_silver.sql"),
            ("Outliers", "Marcação de outliers pelo método IQR por produto e mês", "4.3; Quadro 5", "etl/pipeline/silver/transformacoes.py"),
            ("Testes automatizados", "Testes unitários das transformações (pytest)", "4.3", "etl/tests/test_transformacoes.py"),
        ],
    },
    {
        "nome": "João Pedro Lopes dos Santos", "matricula": "1142746597",
        "papel": "Modelagem dimensional – gold",
        "itens": [
            ("Perguntas de negócio e KPIs", "Público-alvo, decisões apoiadas, perguntas de negócio e indicadores", "3.1; 3.2; Quadro 3", "—"),
            ("Modelo dimensional", "Esquema estrela: grão, dimensões, fato e medidas", "3.3; Quadros 4 e 5; Figura 3", "docker/mysql/init/04_gold.sql"),
            ("Objetivos do modelo", "Objetivos e resultados esperados do modelo dimensional", "3.4", "—"),
            ("Camada gold", "Carga de dimensões e fato, agregados mensais e visões analíticas", "4.4", "etl/pipeline/gold/modelagem.py; docker/mysql/init/05_metadados_views.sql"),
        ],
    },
    {
        "nome": "José Marcello Lopes de Oliveira", "matricula": "1141535014",
        "papel": "Tech lead; arquitetura e infraestrutura",
        "itens": [
            ("Liderança técnica", "Decisões de arquitetura e tecnologia, divisão das frentes e revisão do código dos demais integrantes", "5; Quadro 8", "Histórico do repositório"),
            ("Visão geral da solução", "Arquitetura medalhão e componentes da solução", "2; Figura 1; 2.2; Quadro 2", "docs/diagramas/"),
            ("Infraestrutura", "Ambiente Docker com MySQL e cluster Spark", "2.2; Figura 2", "docker-compose.yml; docker/; Makefile"),
            ("Orquestração e auditoria", "Orquestrador do pipeline, lotes de execução, auditoria e verificações de qualidade", "4.5", "etl/main.py; etl/pipeline/common/"),
        ],
    },
    {
        "nome": "Juliano Detoni", "matricula": "1143157062",
        "papel": "Apoio em modelagem dimensional – gold",
        "itens": [
            ("Perguntas de negócio e KPIs", "Validação dos indicadores e das perguntas de negócio", "3.2; Quadro 3", "—"),
            ("Camada gold", "Conferência das tabelas agregadas e das visões analíticas com consultas SQL", "4.4", "docker/mysql/init/05_metadados_views.sql"),
        ],
    },
    {
        "nome": "Patrick Jose Rangel Penna", "matricula": "1143028349",
        "papel": "Apoio em arquitetura e infraestrutura",
        "itens": [
            ("Infraestrutura", "Testes de execução do ambiente Docker e do pipeline completo", "2.2; 4.6", "docker-compose.yml; Makefile"),
            ("Scripts SQL", "Revisão dos scripts de criação dos esquemas", "4", "docker/mysql/init/"),
            ("Auditoria", "Apoio à auditoria e às verificações de qualidade", "4.5", "etl/pipeline/common/auditoria.py"),
        ],
    },
    {
        "nome": "Stella de Lima Bezerra", "matricula": "1143125743",
        "papel": "Documentação e normalização ABNT",
        "itens": [
            ("Redação e revisão", "Redação, revisão e formatação do relatório", "Relatório completo", "docs/relatorio/"),
            ("Referências e citações", "Referências e citações no padrão ABNT", "Referências", "docs/relatorio/gerar_relatorio.js"),
            ("Figuras e quadros", "Padronização de figuras, quadros, tabelas e listas", "Listas; legendas", "docs/diagramas/"),
            ("Requisitos do roteiro", "Conferência dos requisitos do roteiro e do Manual do PI", "Estrutura do relatório", "docs/PENDENCIAS_ETAPA1.md"),
        ],
    },
]

EDITORES = "Stella de Lima Bezerra (edição e normalização); José Marcello Lopes de Oliveira (revisão técnica)"

PLANILHA_EQUIPE = [
    ("Introdução",
     "Tema: preços de combustíveis e seu impacto em custo logístico, inflação e competitividade; papel do "
     "Business Intelligence no apoio à decisão (Sharda, Delen e Turban, 2019); objetivo geral e objetivos específicos.",
     "1; 1.1; 1.2", "Stella de Lima Bezerra; José Marcello Lopes de Oliveira"),
    ("Justificativa",
     "Relevância econômica dos combustíveis; fonte oficial, aberta e atualizada (ANP); volume compatível com "
     "processamento distribuído; riqueza dimensional (tempo, produto, região, UF, município, revenda e bandeira).",
     "1.3; 2.1", "Airon Leonardo do Monte Rufino; Stella de Lima Bezerra"),
    ("Desenvolvimento – visão geral da solução",
     "Arquitetura medalhão (bronze, silver e gold); dicionário de dados da fonte; tecnologias: Python, Apache "
     "Spark, MySQL e Docker.",
     "2; Figuras 1 e 2; Quadros 1 e 2", "José Marcello Lopes de Oliveira; Airon Leonardo do Monte Rufino; Douglas Neitzke Da Silva; Patrick Jose Rangel Penna"),
    ("Desenvolvimento – atividades de apoio decisório",
     "Público-alvo e decisões apoiadas; perguntas de negócio e indicadores; modelo dimensional em esquema "
     "estrela (grão, dimensões, fato e medidas); objetivos e resultados esperados do modelo.",
     "3; Figura 3; Quadros 3 a 5", "João Pedro Lopes dos Santos; Juliano Detoni"),
    ("Desenvolvimento – processo de ETL",
     "Etapas do ETL com objetivos e resultados esperados; extração; camadas bronze, silver e gold; regras de "
     "qualidade; orquestração, auditoria e segurança; resultados da execução preliminar.",
     "4; Quadros 6 e 7; Tabelas 1 e 2", "Airon Leonardo do Monte Rufino; Ingrid Couto Rosin; João Pedro Lopes dos Santos; José Marcello Lopes de Oliveira; Patrick Jose Rangel Penna"),
    ("Conclusão",
     "Organização da equipe e planejamento da versão final; considerações parciais: objetivos da etapa "
     "atingidos, limitações e próximos passos.",
     "5; 6; Quadros 8 e 9", "Stella de Lima Bezerra; José Marcello Lopes de Oliveira"),
    ("Bibliografia",
     "ANP (2026); Damji et al. (2020); Databricks (2024); Elmasri e Navathe (2018); Inmon (2005); "
     "Kimball e Ross (2013); Machado (2014); Sharda, Delen e Turban (2019).",
     "Referências", "Stella de Lima Bezerra"),
]

FONTE = "Arial"
CAB = PatternFill("solid", start_color="1F3864")
AMARELO = PatternFill("solid", start_color="FFFF00")
FINA = Side(style="thin", color="999999")
BORDA = Border(left=FINA, right=FINA, top=FINA, bottom=FINA)


def _f(bold=False, cor="000000", size=10):
    return Font(name=FONTE, bold=bold, color=cor, size=size)


def _cabecalho(ws, linha, titulos, larguras):
    for c, (t, w) in enumerate(zip(titulos, larguras), start=1):
        cel = ws.cell(row=linha, column=c, value=t)
        cel.font, cel.fill, cel.border = _f(True, "FFFFFF"), CAB, BORDA
        cel.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[cel.column_letter].width = w


def _linha(ws, linha, valores, preencher=()):
    for c, v in enumerate(valores, start=1):
        cel = ws.cell(row=linha, column=c, value=v)
        cel.font, cel.border = _f(), BORDA
        cel.alignment = Alignment(vertical="top", wrap_text=True)
        if c in preencher:
            cel.fill = AMARELO


def _bloco_identificacao(ws, campos):
    ws.column_dimensions["A"].width = 26
    for i, (rotulo, valor, editar) in enumerate(campos, start=3):
        a = ws.cell(row=i, column=1, value=rotulo)
        a.font = _f(True)
        b = ws.cell(row=i, column=2, value=valor)
        b.font, b.alignment = _f(), Alignment(wrap_text=False)
        if editar:
            b.fill = AMARELO
    return 3 + len(campos)


def _legenda(ws, linha):
    ws.cell(row=linha, column=1, value="Legenda:").font = _f(True)
    c = ws.cell(row=linha, column=2, value="Células amarelas: preencher. Demais linhas: rascunho a partir do "
                                          "Quadro 8 do relatório; revisar e ajustar ao que foi feito de fato.")
    c.font = _f(cor="595959")
    return linha + 2


def planilha_individual(m, saida: Path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Atividade individual"
    ws["A1"] = "PLANILHA DA ATIVIDADE INDIVIDUAL"
    ws["A1"].font = _f(True, size=13)
    prox = _bloco_identificacao(ws, [
        ("Integrante", m["nome"], False),
        ("Matrícula", m["matricula"], not m["matricula"]),
        ("Turma", TURMA, False),
        ("Equipe", EQUIPE, False),
        ("Curso", CURSO, False),
        ("Disciplina", DISCIPLINA, False),
        ("Professora orientadora", PROFESSORA, False),
        ("Etapa", ETAPA, False),
        ("Papel na equipe", m["papel"], False),
    ])
    prox = _legenda(ws, prox + 1)
    _cabecalho(ws, prox, ["Item do projeto", "Produção (em tópicos)", "Seção do relatório",
                          "Artefatos no repositório", "Confirmo (S/N)"], [26, 60, 22, 42, 14])
    for k, item in enumerate(m["itens"], start=1):
        _linha(ws, prox + k, list(item) + [""], preencher=(5,))
    fim = prox + len(m["itens"]) + 2
    ws.cell(row=fim, column=1, value="Data").font = _f(True)
    ws.cell(row=fim, column=2).fill = AMARELO
    ws.freeze_panes = ws.cell(row=prox + 1, column=1)
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    wb.save(saida)


def planilha_equipe(saida: Path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Planilha da equipe"
    ws["A1"] = "PLANILHA DA EQUIPE"
    ws["A1"].font = _f(True, size=13)
    prox = _bloco_identificacao(ws, [
        ("Equipe", EQUIPE, False),
        ("Turma", TURMA, False),
        ("Título do trabalho", TITULO, False),
        ("Curso", CURSO, False),
        ("Disciplina", DISCIPLINA, False),
        ("Professora orientadora", PROFESSORA, False),
        ("Etapa", ETAPA, False),
        ("Editores", EDITORES, False),
        ("Documento compilado", "PI2604_Etapa1_Relatorio_ANP.pdf", False),
    ])
    prox = _legenda(ws, prox + 1)
    _cabecalho(ws, prox, ["Item", "Conteúdo (em tópicos)", "Seção do relatório", "Responsáveis"],
               [26, 70, 26, 48])
    for k, item in enumerate(PLANILHA_EQUIPE, start=1):
        _linha(ws, prox + k, item)
    ws.freeze_panes = ws.cell(row=prox + 1, column=1)
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1

    wi = wb.create_sheet("Integrantes")
    _cabecalho(wi, 1, ["Integrante", "Matrícula", "Turma", "Papel na Primeira Etapa",
                       "Planilha individual entregue (S/N)"], [34, 14, 12, 46, 20])
    for k, m in enumerate(INTEGRANTES, start=2):
        _linha(wi, k, [m["nome"], m["matricula"], TURMA, m["papel"], ""],
               preencher=(5,) if m["matricula"] else (2, 5))
    wi.freeze_panes = "A2"
    wb.save(saida)


def _arquivo(nome):
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return sem_acento.replace(" ", "_")


if __name__ == "__main__":
    # Cada integrante envia o próprio pacote no Blackboard: uma pasta por integrante com o relatório
    # (PDF, igual para todos), a planilha da equipe e a sua planilha individual.
    pasta = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    pasta.mkdir(parents=True, exist_ok=True)
    equipe = pasta / "PI2604_Etapa1_Planilha_Equipe.xlsx"
    planilha_equipe(equipe)
    pdf = pasta / "PI2604_Etapa1_Relatorio_ANP.pdf"
    for m in INTEGRANTES:
        dest = pasta / _arquivo(m["nome"])
        dest.mkdir(exist_ok=True)
        planilha_individual(m, dest / f"PI2604_Etapa1_Planilha_Individual_{_arquivo(m['nome'])}.xlsx")
        shutil.copy2(equipe, dest / equipe.name)
        if pdf.exists():
            shutil.copy2(pdf, dest / pdf.name)
    print("Pacotes gerados em", pasta.resolve(), "" if pdf.exists() else
          "(sem PDF: exporte o relatório para " + str(pdf) + " e rode de novo)")
