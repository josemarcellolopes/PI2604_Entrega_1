# Atalhos do projeto (requer Docker + Docker Compose v2)
.PHONY: help build up etl extract bronze silver gold test viz down clean logs mysql estatisticas relatorio

help:            ## Lista os comandos
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-8s %s\n", $$1, $$2}'

build:           ## Constrói a imagem Spark/ETL
	docker compose build

up:              ## Sobe MySQL, cluster Spark e Adminer
	docker compose up -d mysql spark-master spark-worker adminer

etl: up          ## Executa o pipeline completo (extract -> bronze -> silver -> gold)
	docker compose run --rm etl python3 main.py --etapa all

extract bronze silver gold: up  ## Executa apenas uma etapa
	docker compose run --rm etl python3 main.py --etapa $@

test:            ## Roda os testes unitários (PySpark local dentro do container)
	docker compose run --rm --no-deps -e 'SPARK_MASTER_URL=local[1]' etl python3 -m pytest -q

estatisticas:    ## Gera data/estatisticas_etapa1.json a partir da última execução
	docker compose run --rm --no-deps etl python3 -m tools.estatisticas_relatorio

relatorio:       ## Gera o relatório .docx (requer Node.js: npm i docx@9 em docs/relatorio)
	cd docs/relatorio && node gerar_relatorio.js ../../data/estatisticas_etapa1.json PI_Etapa1_Relatorio_ANP.docx

viz:             ## Sobe o Metabase (visualização - etapa final)
	docker compose --profile viz up -d metabase

mysql:           ## Abre o cliente MySQL na camada gold
	docker compose exec mysql mysql -uetl_user -petl_pi2604 anp_gold

logs:            ## Acompanha os logs dos serviços
	docker compose logs -f --tail=100

down:            ## Para os containers (mantém os dados)
	docker compose --profile viz --profile etl down

clean:           ## Para tudo e APAGA volumes e dados baixados
	docker compose --profile viz --profile etl down -v
	rm -rf data/landing/*
