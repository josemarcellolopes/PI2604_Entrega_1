"""Gera as figuras do relatório (requer matplotlib): python gerar_diagramas.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path(__file__).parent
AZUL, LARANJA = "#1F4E79", "#E07B00"
BRONZE, SILVER, GOLD, CINZA = "#B87333", "#8E9AA6", "#C9A227", "#5A5A5A"
plt.rcParams["font.family"] = "DejaVu Sans"


def caixa(ax, x, y, w, h, titulo, linhas=(), cor=AZUL, tam=10):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc="white", ec=cor, lw=2))
    ax.add_patch(FancyBboxPatch((x, y + h - 0.42), w, 0.42, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=cor, ec=cor, lw=2))
    ax.text(x + w / 2, y + h - 0.21, titulo, ha="center", va="center", color="white",
            fontsize=tam, fontweight="bold")
    for i, l in enumerate(linhas):
        ax.text(x + 0.1, y + h - 0.68 - i * 0.3, l, ha="left", va="center", fontsize=tam - 2, color="#222")


def seta(ax, x1, y1, x2, y2, rotulo=None, cor=CINZA, estilo="-|>", ls="-"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=estilo, mutation_scale=16,
                                 color=cor, lw=1.8, linestyle=ls))
    if rotulo:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.18, rotulo, ha="center", va="bottom", fontsize=7.5,
                color=cor, style="italic")


def figura_arquitetura():
    fig, ax = plt.subplots(figsize=(13, 5.1))
    ax.set_xlim(0, 12.8); ax.set_ylim(0, 5.0); ax.axis("off")
    ax.add_patch(FancyBboxPatch((5.25, 1.85), 7.5, 2.95, boxstyle="round,pad=0.02", fc="#F4F7FA", ec=AZUL, lw=1.2, ls="--"))
    ax.text(9.0, 4.55, "MySQL 8.4 (container Docker)", ha="center", va="center", fontsize=9, color=AZUL, fontweight="bold")
    xs = [0.1, 2.75, 5.4, 8.05, 10.7]
    specs = [("FONTE", ["Portal de Dados", "Abertos ANP", "ca-AAAA-SS.zip", "(CSV ; UTF-8)"], CINZA),
             ("LANDING", ["data/landing/", "CSV original", "manifesto JSON", "hash SHA-256"], AZUL),
             ("BRONZE", ["anp_bronze", "dado bruto (texto)", "+ linhagem", "idempotente"], BRONZE),
             ("SILVER", ["anp_silver", "tipado e limpo", "validado/dedup.", "+ quarentena"], SILVER),
             ("GOLD", ["anp_gold", "esquema estrela", "agregados + views", "pronto p/ BI"], GOLD)]
    for x, (t, l, c) in zip(xs, specs):
        caixa(ax, x, 2.0, 1.9, 2.0, t, l, c)
    for x, rot in zip(xs[:-1], ["Extract", "Load", "Transform", "Model"]):
        seta(ax, x + 1.9, 3.0, x + 2.65, 3.0)
        ax.text(x + 2.275, 3.15, rot, ha="center", fontsize=7.5, color=CINZA, style="italic")
    # camada de processamento e auditoria
    ax.add_patch(FancyBboxPatch((2.75, 0.95), 9.85, 0.7, boxstyle="round,pad=0.02", fc="#FFF4E5", ec=LARANJA, lw=1.5))
    ax.text(7.675, 1.3, "Apache Spark 3.5 (PySpark) — cluster standalone: 1 master + 1 worker | orquestrador main.py",
            ha="center", va="center", fontsize=9, color="#7A4300")
    ax.add_patch(FancyBboxPatch((5.4, 0.1), 7.2, 0.6, boxstyle="round,pad=0.02", fc="#EEF3F8", ec=AZUL, lw=1.5))
    ax.text(9.0, 0.4, "anp_metadados: execucao_etl + verificacao_qualidade (auditoria de todas as etapas)",
            ha="center", va="center", fontsize=8.5, color=AZUL)
    fig.tight_layout()
    fig.savefig(OUT / "fig1_arquitetura_medalhao.png", dpi=200)
    plt.close(fig)


def figura_estrela():
    fig, ax = plt.subplots(figsize=(12, 8.2))
    ax.set_xlim(0, 12); ax.set_ylim(0, 8.2); ax.axis("off")
    caixa(ax, 4.2, 2.7, 3.6, 3.0, "fato_preco_combustivel",
          ["PK,FK sk_tempo", "PK,FK sk_produto", "PK,FK sk_revenda", "FK sk_localidade", "FK sk_bandeira",
           "valor_venda | valor_compra", "margem_bruta | qtd_coleta", "flag_outlier"], LARANJA, 10)
    caixa(ax, 0.2, 5.6, 3.2, 2.45, "dim_tempo",
          ["PK sk_tempo (AAAAMMDD)", "data, dia, mes, nome_mes", "ano_mes, trimestre, semestre", "ano, semana_ano",
           "dia_semana, fim_de_semana"], AZUL)
    caixa(ax, 8.6, 5.6, 3.2, 2.15, "dim_produto",
          ["PK sk_produto", "produto", "categoria_produto", "unidade_medida"], AZUL)
    caixa(ax, 0.2, 0.3, 3.2, 2.45, "dim_localidade",
          ["PK sk_localidade", "municipio", "uf_sigla, uf_nome", "regiao_sigla", "regiao_nome"], AZUL)
    caixa(ax, 8.6, 0.3, 3.2, 2.45, "dim_revenda",
          ["PK sk_revenda", "cnpj_revenda, cnpj_raiz", "razao_social", "endereco, bairro, cep",
           "FK sk_localidade"], AZUL)
    caixa(ax, 4.4, 0.2, 3.2, 1.6, "dim_bandeira", ["PK sk_bandeira", "bandeira", "tipo_bandeira"], AZUL)
    kw = dict(estilo="-", cor=CINZA)
    seta(ax, 3.4, 6.4, 4.2, 5.3, **kw)
    seta(ax, 8.6, 6.4, 7.8, 5.3, **kw)
    seta(ax, 3.4, 1.8, 4.2, 3.0, **kw)
    seta(ax, 8.6, 1.8, 7.8, 3.0, **kw)
    seta(ax, 6.0, 1.8, 6.0, 2.7, **kw)
    ax.text(6.0, 2.25, "1:N", fontsize=8, color=CINZA, ha="left")
    ax.text(6.0, 7.7, "Grão: 1 coleta de preço de 1 produto,\nem 1 revenda, em 1 dia",
            ha="center", va="center", fontsize=10, style="italic", color="#333",
            bbox=dict(boxstyle="round", fc="#FFF4E5", ec=LARANJA))
    fig.tight_layout()
    fig.savefig(OUT / "fig2_modelo_dimensional.png", dpi=200)
    plt.close(fig)


def figura_docker():
    fig, ax = plt.subplots(figsize=(12, 5.2))
    ax.set_xlim(0, 12); ax.set_ylim(0, 5.2); ax.axis("off")
    ax.add_patch(FancyBboxPatch((0.1, 0.1), 11.8, 4.6, boxstyle="round,pad=0.02", fc="#F7F9FB", ec=AZUL, lw=1.5, ls="--"))
    ax.text(0.3, 4.45, "docker compose — rede pi-net", fontsize=10, color=AZUL, fontweight="bold")
    caixa(ax, 0.4, 2.2, 2.6, 1.9, "pi-etl (driver)", ["Python 3.11 + PySpark", "main.py --etapa all", "porta 4040"], LARANJA, 9)
    caixa(ax, 3.6, 2.2, 2.4, 1.9, "pi-spark-master", ["Spark 3.5.3", "spark://:7077", "UI porta 8080"], LARANJA, 9)
    caixa(ax, 6.6, 2.2, 2.4, 1.9, "pi-spark-worker", ["2 cores / 1,5 GB", "executores", "UI porta 8081"], LARANJA, 9)
    caixa(ax, 9.4, 2.2, 2.3, 1.9, "pi-mysql", ["MySQL 8.4", "bronze/silver/gold", "porta 3307"], AZUL, 9)
    caixa(ax, 9.4, 0.3, 2.3, 1.4, "pi-adminer", ["consulta web", "porta 8082"], CINZA, 9)
    caixa(ax, 6.6, 0.3, 2.4, 1.4, "pi-metabase", ["BI (etapa final)", "porta 3000"], CINZA, 9)
    caixa(ax, 0.4, 0.3, 5.6, 1.4, "volume ./data (compartilhado)", ["landing: ZIP, CSV e manifestos", "lido pelo driver e pelos executores"], CINZA, 9)
    seta(ax, 3.0, 3.1, 3.6, 3.1, "submete")
    seta(ax, 6.0, 3.1, 6.6, 3.1, "aloca")
    seta(ax, 9.0, 3.1, 9.4, 3.1, "JDBC")
    seta(ax, 10.55, 1.7, 10.55, 2.2, estilo="<|-|>")
    seta(ax, 9.0, 1.0, 9.4, 2.4, estilo="-|>")
    fig.tight_layout()
    fig.savefig(OUT / "fig3_infraestrutura_docker.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    figura_arquitetura(); figura_estrela(); figura_docker()
    print("Figuras geradas em", OUT)
