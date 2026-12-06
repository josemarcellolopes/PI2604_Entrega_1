# Pendências da Primeira Etapa (versão preliminar)

Revisão do relatório `docs/relatorio/PI_Etapa1_Relatorio_ANP.docx` comparado com o Manual do PI, os slides
da Primeira Etapa e o roteiro "Projeto integrador: Apoio decisório aos negócios". Situação em 29/11/2026.

## 1. Pendente antes do envio

### 1.1 Dados de identificação dos integrantes (obrigatório; afeta o critério "Atendimento a normas ABNT")

O item 8.5 do Manual do PI pede, na folha de rosto: **número de matrícula, curso, série e turma**. Hoje o
relatório traz apenas os nomes. Cada integrante deve informar:

| Integrante | Matrícula | Turma |
| --- | --- | --- |
| Airon Leonardo do Monte Rufino | | |
| Douglas Neitzke Da Silva | | |
| Ingrid Couto Rosin | | |
| João Pedro Lopes dos Santos | | |
| José Marcello Lopes de Oliveira | | |
| Juliano Detoni | | |
| Patrick Jose Rangel Penna | | |
| Stella de Lima Bezerra | | |

Série/semestre: 5º semestre (já consta). Com os dados em mãos, basta incluí-los na constante `INTEGRANTES`
e no bloco `folhaRosto` de `docs/relatorio/gerar_relatorio.js` e gerar o relatório de novo (`make relatorio`).

### 1.2 Conferência com o Guia de normalização do Senac (responsável: Stella)

O roteiro (item 3.1) manda seguir o *Guia de normalização de monografias, dissertações e teses*, disponível
na Biblioteca do Portal Senac. Esse guia não está no repositório, então os pontos abaixo seguiram a NBR 14724
e os modelos do Manual do PI. Conferir no guia:

- modelo exato de capa e folha de rosto (logotipo, ordem dos elementos, fonte 14 nos títulos);
- se o guia pede listas separadas de quadros e de tabelas (adotado) ou uma lista única de ilustrações;
- se exige *abstract* (resumo em língua estrangeira), que o roteiro deste PI não lista como obrigatório.

### 1.3 Gerar o PDF de envio

Abrir o `.docx` no Word e exportar para PDF. Se algum texto for alterado manualmente no Word, antes de exportar
selecione tudo (Cmd+A) e pressione F9 para atualizar sumário e listas.

## 2. Correções aplicadas nesta revisão

| Nº | Correção | Onde |
| --- | --- | --- |
| 1 | Termos em inglês em itálico em todo o texto, quadros, legendas, títulos e sumário (*pipeline*, *outliers*, *hash*, *download*, *layout*, *cluster*, *silver*, *gold* etc.) | `ESTRANGEIROS` / `rico()` no gerador |
| 3 | Instituição como "CENTRO UNIVERSITÁRIO SENAC" na capa; a folha de rosto repete instituição e curso (Anexos 1 e 2 do manual) | capa e folha de rosto |
| 4 | Resumo reduzido para 8 linhas (máximo de 10 do manual) | seção RESUMO |
| 5 | Citação de Elmasri e Navathe (2018) incluída na seção 4.4 | 4.4 Camada *gold* |
| 6 | Antigos Quadros 8 e 9 (só dados numéricos) viraram Tabelas 1 e 2 no padrão IBGE, com Lista de tabelas; os quadros seguintes foram renumerados (8 e 9) | 4.6 e seção 5 |
| 7 | Nova seção "6 Considerações parciais" | após a seção 5 |
| 8 | Paginação conferida pela exportação em PDF do próprio Word; sumário e listas batem com as páginas reais | `PAGINAS` no gerador |
| 9 | README: status alterado para "pronta para envio" | `README.md` |

Também foram corrigidos dois defeitos encontrados na conferência da paginação:

- **Listas de ilustrações, quadros e tabelas ficavam vazias** ao atualizar os campos no Word em português,
  porque o campo `TOC \t "Legenda Figura,1"` usa "," e o Word pt-BR espera ";". As legendas agora usam o
  campo SEQ padrão do Word, e as listas usam `TOC \c "Figura"`, o que funciona em qualquer idioma.
- **Página em branco antes da Introdução**: o sumário transbordava para uma página extra. O espaçamento
  dos estilos de sumário foi ajustado.

## 3. Execução do pipeline (29/11/2026)

| Item | Resultado |
| --- | --- |
| Testes unitários (`make test`) | 12 aprovados |
| Pipeline completo (`make etl`) | lote `20261129014625-fa2e1a`, cerca de 4 minutos, concluído com sucesso |
| Verificações de qualidade | 13 de 13 aprovadas |
| Volumes | bronze 813.731; silver 804.617; rejeitados 9.114 (1,12%); fato 804.617; *outliers* 15.497 |

Os volumes são idênticos aos da execução anterior. O relatório já mostra o novo lote e a nova duração.
A extração reaproveitou os ZIPs já baixados, como previsto quando o *hash* confere.

## 4. Para a versão final (não avaliado nesta etapa)

Itens do roteiro que ficam para a versão final (60% da nota), já distribuídos no Quadro 9 do relatório:
visualização e demonstração dos dados, publicação dos códigos no repositório indicado, publicação em
nuvem e vídeo de demonstração.
