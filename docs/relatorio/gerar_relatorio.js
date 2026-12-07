// Gera o relatório ABNT da Etapa 1 do PI (requer: npm install docx@9)
// Uso: node gerar_relatorio.js <estatisticas.json> <saida.docx>
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, Header,
  AlignmentType, HeadingLevel, WidthType, BorderStyle, ShadingType, PageNumber, PageBreak,
  TableOfContents, StyleLevel, LevelFormat, VerticalAlign, TabStopType, Tab,
} = require("docx");

const S = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const SAIDA = process.argv[3] || "PI_Etapa1_Relatorio.docx";
const DIR_FIG = path.join(__dirname, "..", "diagramas");
const fmt = (n) => Number(n).toLocaleString("pt-BR");
const pct = (n, d = 2) => Number(n).toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d }) + "%";
const brl = (n) => "R$ " + Number(n).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

// ---------------------------------------------------------------- dados do trabalho
// Integrantes da equipe em ordem alfabética (collation pt-BR)
const INTEGRANTES = [
  "José Marcello Lopes de Oliveira", "Airon Leonardo do Monte Rufino", "Ingrid Couto Rosin",
  "João Pedro Lopes dos Santos", "Stella de Lima Bezerra", "Juliano Detoni",
  "Douglas Neitzke Da Silva", "Patrick Jose Rangel Penna",
].sort((a, b) => a.localeCompare(b, "pt-BR"));
const [AIRON, DOUGLAS, INGRID, JOAO, JOSE, JULIANO, PATRICK, STELLA] = INTEGRANTES;
const MAIUSC = (n) => n.toLocaleUpperCase("pt-BR");
// Matrícula e turma por integrante (item 8.5 do Manual do PI: exigidas na folha de rosto)
const MATRICULAS = {
  [AIRON]: "1143049053",
  [DOUGLAS]: "1143119869",
  [INGRID]: "1142538188",
  [JOAO]: "1142746597",
  [JOSE]: "1141535014",
  [JULIANO]: "1143157062",
  [PATRICK]: "1143028349",
  [STELLA]: "1143125743",
};
// Turma comum a todos os integrantes: aparece uma vez na folha de rosto, junto da equipe
const TURMA = "2604";
const identificacao = (n) => [MAIUSC(n), MATRICULAS[n] && `MATRÍCULA ${MATRICULAS[n]}`]
  .filter(Boolean).join(" – ");
const INSTITUICAO = "CENTRO UNIVERSITÁRIO SENAC";
const INSTITUICAO_TEXTO = "Centro Universitário Senac (Senac EAD)";
const CURSO = "SUPERIOR DE TECNOLOGIA EM BANCO DE DADOS";
const DISCIPLINA = "Projeto Integrador: Apoio Decisório aos Negócios (5º semestre)";
const EQUIPE = "PI2604";
const PROFESSORA = "Carolina Penteado Gerace Bouix";
const TITULO = "PAINEL DE INTELIGÊNCIA DE PREÇOS DE COMBUSTÍVEIS: PIPELINE DE DADOS EM ARQUITETURA MEDALHÃO COM APACHE SPARK E MYSQL";
const LOCAL = "SÃO PAULO";
const ANO = "2026";

// ---------------------------------------------------------------- utilitários ABNT
const CM = (c) => Math.round(c * 567);
const FONTE = "Times New Roman";
const txt = (t, o = {}) => new TextRun({ text: t, font: FONTE, size: 24, ...o });
const P = (conteudo, o = {}) => new Paragraph({
  alignment: AlignmentType.JUSTIFIED,
  indent: { firstLine: CM(1.25) },
  spacing: { line: 360, before: 0, after: 0 },
  children: Array.isArray(conteudo) ? conteudo : [txt(conteudo)],
  ...o,
});
// Termos estrangeiros sempre em itálico (roteiro do PI, item 3.2). A busca ignora identificadores
// de código (anp_silver, flag_outlier...), pois "_" conta como letra na fronteira de palavra.
const ESTRANGEIROS = [
  "Business Intelligence", "data warehouse", "DataFrames?", "pipeline", "batch", "download", "landing",
  "layout", "hash", "outliers?", "trim", "cluster", "master", "worker", "backup", "cloud", "commits?",
  "containers?", "silver", "gold",
];
const RE_ESTRANG = new RegExp(`(?<![\\w/.-])(?:${ESTRANGEIROS.join("|")})(?![\\w/-])`, "gi");
function comItalico(s, o = {}) {
  if (o.semAuto) { const { semAuto, ...r } = o; return [txt(s, r)]; }
  const partes = [];
  let i = 0, m;
  RE_ESTRANG.lastIndex = 0;
  while ((m = RE_ESTRANG.exec(s))) {
    if (m.index > i) partes.push(txt(s.slice(i, m.index), o));
    partes.push(txt(m[0], { ...o, italics: true }));
    i = m.index + m[0].length;
  }
  if (i < s.length) partes.push(txt(s.slice(i), o));
  return partes;
}
// texto com trechos em itálico / negrito: marcação ~italico~ e **negrito** (o = formatação base)
function rico(s, o = {}) {
  const partes = [];
  const re = /(\*\*[^*]+\*\*|~[^~]+~)/g;
  let i = 0, m;
  while ((m = re.exec(s))) {
    if (m.index > i) partes.push(...comItalico(s.slice(i, m.index), o));
    const t = m[0];
    if (t.startsWith("**")) partes.push(...comItalico(t.slice(2, -2), { ...o, bold: true }));
    else { const { semAuto, ...r } = o; partes.push(txt(t.slice(1, -1), { ...r, italics: true })); }
    i = m.index + t.length;
  }
  if (i < s.length) partes.push(...comItalico(s.slice(i), o));
  return partes;
}
const PR = (s, o) => P(rico(s), o);
const centro = (t, o = {}, p = {}) => new Paragraph({
  alignment: AlignmentType.CENTER, spacing: { line: 360 }, children: rico(t, o), ...p,
});
const vazio = (n = 1) => Array.from({ length: n }, () => new Paragraph({ spacing: { line: 360 }, children: [txt("")] }));
const quebra = () => new Paragraph({ children: [new PageBreak()] });
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [txt(t.toUpperCase(), { bold: true })] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: rico(t, { bold: true }) });
const H3 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [txt(t, { bold: false, italics: false })] });
const marcador = (s) => new Paragraph({
  numbering: { reference: "marcadores", level: 0 }, alignment: AlignmentType.JUSTIFIED,
  spacing: { line: 360 }, children: rico(s),
});
// Legendas no padrão do Word: "Figura {SEQ Figura} – título". As listas de ilustrações, quadros e
// tabelas usam TOC \\c "Figura" (independe do idioma do Word, ao contrário de TOC \\t "estilo,nível",
// cujo separador vira ";" no Word em português e deixa a lista vazia ao atualizar os campos).
// O número vai como marcador e é trocado por um campo SEQ já calculado em posProcessar(), para o
// documento abrir numerado sem pedir atualização.
const contador = {};
const legenda = (rotulo, titulo) => {
  contador[rotulo] = (contador[rotulo] || 0) + 1;
  const o = { size: 20, bold: true };
  return new Paragraph({
    style: `Legenda${rotulo}`, keepNext: true,
    children: [txt(`${rotulo} `, o), txt(`§SEQ:${rotulo}:${contador[rotulo]}§`, o), ...rico(` – ${titulo}`, o)],
  });
};
const fonte = (t = "Fonte: elaborado pelos autores (2026).") => new Paragraph({
  alignment: AlignmentType.LEFT, spacing: { before: 60, after: 240, line: 240 },
  children: [txt(t, { size: 20 })],
});
function figura(rotulo, titulo, arquivo, largura = 15.5, f) {
  const buf = fs.readFileSync(path.join(DIR_FIG, arquivo));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  const px = CM(largura) / 15; // DXA -> px (96 dpi)
  return [legenda(rotulo, titulo),
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, children: [
      new ImageRun({ type: "png", data: buf, transformation: { width: px, height: px * h / w },
                     altText: { title: titulo, description: titulo, name: arquivo } })] }),
    fonte(f)];
}

// tabela/quadro (fonte 10, espaçamento simples) – larguras em cm somando 16 cm
const BORDA = { style: BorderStyle.SINGLE, size: 4, color: "000000" };
function quadro(rotulo, titulo, cab, linhas, largurasCm, f) {
  const larg = largurasCm.map(CM);
  const total = larg.reduce((a, b) => a + b, 0);
  const cel = (t, negrito, i) => new TableCell({
    width: { size: larg[i], type: WidthType.DXA },
    margins: { top: 40, bottom: 40, left: 80, right: 80 },
    verticalAlign: VerticalAlign.CENTER,
    shading: negrito ? { type: ShadingType.CLEAR, fill: "D9D9D9", color: "auto" } : undefined,
    borders: { top: BORDA, bottom: BORDA, left: BORDA, right: BORDA },
    children: String(t).split("\n").map((l) => new Paragraph({
      alignment: negrito ? AlignmentType.CENTER : AlignmentType.LEFT, spacing: { line: 240 },
      children: rico(l, { size: 20, bold: negrito }),
    })),
  });
  return [legenda(rotulo, titulo),
    new Table({
      width: { size: total, type: WidthType.DXA }, columnWidths: larg,
      rows: [new TableRow({ tableHeader: true, children: cab.map((c, i) => cel(c, true, i)) }),
             ...linhas.map((l) => new TableRow({ cantSplit: true, children: l.map((c, i) => cel(c, false, i)) }))],
    }),
    fonte(f)];
}

// tabela estatística (normas de apresentação tabular do IBGE, adotadas pela ABNT): dados numéricos,
// sem bordas laterais nem linhas internas; traços apenas no cabeçalho e no fechamento
const SEM = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
function tabela(rotulo, titulo, cab, linhas, largurasCm, numericas = [], f) {
  const larg = largurasCm.map(CM);
  const total = larg.reduce((a, b) => a + b, 0);
  // keepNext em todas as linhas menos a última: a tabela não é partida entre páginas
  const cel = (t, i, { cabecalho = false, ultima = false } = {}) => new TableCell({
    width: { size: larg[i], type: WidthType.DXA },
    margins: { top: 40, bottom: 40, left: 80, right: 80 },
    verticalAlign: VerticalAlign.CENTER,
    borders: { left: SEM, right: SEM, top: cabecalho ? BORDA : SEM, bottom: cabecalho || ultima ? BORDA : SEM },
    children: [new Paragraph({
      alignment: cabecalho ? AlignmentType.CENTER : numericas.includes(i) ? AlignmentType.RIGHT : AlignmentType.LEFT,
      spacing: { line: 240 }, keepNext: !ultima, children: rico(String(t), { size: 20, bold: cabecalho }),
    })],
  });
  return [legenda(rotulo, titulo),
    new Table({
      width: { size: total, type: WidthType.DXA }, columnWidths: larg,
      borders: { top: SEM, bottom: SEM, left: SEM, right: SEM, insideHorizontal: SEM, insideVertical: SEM },
      rows: [new TableRow({ tableHeader: true, children: cab.map((c, i) => cel(c, i, { cabecalho: true })) }),
             ...linhas.map((l, k) => new TableRow({ cantSplit: true,
               children: l.map((c, i) => cel(c, i, { ultima: k === linhas.length - 1 })) }))],
    }),
    fonte(f)];
}

// ---------------------------------------------------------------- PRÉ-TEXTUAIS
const capa = [
  centro(INSTITUICAO, { bold: true, size: 28 }),
  centro(CURSO, { bold: true, size: 28 }),
  centro("PROJETO INTEGRADOR: APOIO DECISÓRIO AOS NEGÓCIOS", { bold: true, size: 28 }),
  ...vazio(3),
  // Ordem do Anexo 1 do Manual do PI: título antes dos autores (ordem alfabética)
  centro(TITULO, { bold: true, size: 28 }),
  ...vazio(3),
  ...INTEGRANTES.map((n) => centro(MAIUSC(n))),
  centro(`EQUIPE ${EQUIPE}`, { bold: true }),
  ...vazio(6),
  centro(LOCAL), centro(ANO),
];

const folhaRosto = [
  quebra(),
  centro(INSTITUICAO, { bold: true, size: 28 }),
  centro(CURSO, { bold: true, size: 28 }),
  centro("PROJETO INTEGRADOR: APOIO DECISÓRIO AOS NEGÓCIOS", { bold: true, size: 28 }),
  ...vazio(2),
  // Ordem do Anexo 2 do Manual do PI: título, autores com identificação (item 8.5) e natureza do trabalho
  centro(TITULO, { bold: true, size: 28 }),
  ...vazio(2),
  ...INTEGRANTES.map((n) => centro(identificacao(n))),
  centro(`EQUIPE ${EQUIPE} – TURMA ${TURMA}`, { bold: true }),
  ...vazio(2),
  new Paragraph({
    alignment: AlignmentType.JUSTIFIED, indent: { left: CM(8) }, spacing: { line: 240 },
    children: [txt(`Trabalho da disciplina ${DISCIPLINA}, desenvolvido pela equipe ${EQUIPE} como exigência ` +
      "para a obtenção de nota parcial do curso Superior de " +
      `Tecnologia em Banco de Dados – ${INSTITUICAO_TEXTO}, sob orientação da Professora ${PROFESSORA}.`, { size: 22 })],
  }),
  ...vazio(3),
  centro(LOCAL), centro(ANO),
];

const totalBronze = S.bronze_total, totalSilver = S.silver_total, totalRej = S.rejeitados_total;
const resumo = [
  quebra(),
  centro("RESUMO", { bold: true }),
  ...vazio(1),
  new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { line: 240 }, children: rico(
    "Este trabalho apresenta o planejamento e a primeira implementação de uma solução de apoio decisório " +
    "baseada na Série Histórica de Preços de Combustíveis da Agência Nacional do Petróleo, Gás Natural e " +
    "Biocombustíveis (ANP). A solução adota a arquitetura medalhão (camadas bronze, silver e gold), com " +
    "processamento em Apache Spark, persistência em MySQL e infraestrutura em Docker. São definidos as " +
    "perguntas de negócio, os indicadores, o modelo dimensional em esquema estrela e as etapas do ETL. Na " +
    `execução preliminar, ${fmt(totalBronze)} registros de ${S.periodos.length} semestres foram ingeridos e ` +
    `${fmt(totalSilver)} (${pct(totalSilver / totalBronze * 100)}) foram aprovados nas regras de qualidade e ` +
    "carregados no modelo dimensional.") }),
  ...vazio(1),
  new Paragraph({ spacing: { line: 240 }, children: [txt("Palavras-chave: ", { bold: true }),
    ...rico("Business Intelligence; ETL; arquitetura medalhão; Apache Spark; modelagem dimensional; combustíveis.")] }),
];

// Sumário e listas: campos TOC já preenchidos (páginas conferidas na renderização do Word de
// 29/11/2026), para o documento abrir completo sem exigir "atualizar campos". Se o texto mudar,
// clique com o botão direito no sumário/lista > Atualizar campo, ou ajuste PAGINAS abaixo.
const LARGURA_TEXTO = 11906 - CM(3) - CM(2);
const PAGINAS = {
  figuras: [9, 11, 13],
  quadros: [10, 11, 12, 13, 14, 16, 17, 20, 20],
  tabelas: [19, 19],
  sumario: [
    [1, "1 INTRODUÇÃO E OBJETIVO DO PI", 7], [2, "1.1 Objetivo geral", 7], [2, "1.2 Objetivos específicos", 7],
    [2, "1.3 Justificativa", 8], [1, "2 VISÃO GERAL DA SOLUÇÃO PROPOSTA", 9], [2, "2.1 Escolha da fonte de dados", 9],
    [2, "2.2 Tecnologias e infraestrutura", 10], [1, "3 DEFINIÇÃO DAS ATIVIDADES DE APOIO DECISÓRIO AOS NEGÓCIOS", 12],
    [2, "3.1 Público-alvo e decisões apoiadas", 12], [2, "3.2 Perguntas de negócio e indicadores", 12],
    [2, "3.3 Modelo dimensional", 13], [3, "3.3.1 Processo de negócio e grão", 13], [3, "3.3.2 Dimensões", 13],
    [3, "3.3.3 Fato e medidas", 14], [2, "3.4 Objetivos e resultados esperados do modelo", 14],
    [1, "4 DEFINIÇÃO DO PROCESSO DE EXTRAÇÃO, TRANSFORMAÇÃO E CARGA (ETL)", 16], [2, "4.1 Extração", 16],
    [2, "4.2 Camada bronze", 17], [2, "4.3 Camada silver", 17], [2, "4.4 Camada gold", 18],
    [2, "4.5 Orquestração, auditoria e segurança", 18], [2, "4.6 Resultados da execução preliminar", 18],
    [1, "5 ORGANIZAÇÃO DA EQUIPE E PRÓXIMOS PASSOS", 20], [1, "6 CONSIDERAÇÕES PARCIAIS", 22],
    [1, "REFERÊNCIAS", 23],
  ],
};
const entradaLista = (texto, pagina, nivel = 1, negrito = false) => new Paragraph({
  tabStops: [{ type: TabStopType.RIGHT, position: LARGURA_TEXTO, leader: "dot" }],
  indent: { left: CM(0.5 * (nivel - 1)), right: CM(0.6), hanging: 0 },
  spacing: { line: 360, before: 0, after: 0 },
  children: [...rico(texto, { bold: negrito }), new TextRun({ font: FONTE, size: 24, bold: negrito, children: [new Tab(), String(pagina)] })],
});
const legendasDe = (rotulo) => {
  const fonteJs = fs.readFileSync(__filename, "utf8");
  return [...fonteJs.matchAll(new RegExp(`(?:figura|quadro|tabela)\\("${rotulo}", "([^"]+)"`, "g"))].map((m) => m[1]);
};
const listaPreenchida = (rotulo, paginas) => legendasDe(rotulo).map(
  (t, i) => entradaLista(`${rotulo} ${i + 1} – ${t}`, paginas[i]));

const listaFig = [quebra(), centro("LISTA DE ILUSTRAÇÕES", { bold: true }), ...vazio(1),
  new TableOfContents("Lista de ilustrações", { hyperlink: true, captionLabelIncludingNumbers: "Figura",
    contentChildren: listaPreenchida("Figura", PAGINAS.figuras) })];
const listaQuad = [quebra(), centro("LISTA DE QUADROS", { bold: true }), ...vazio(1),
  new TableOfContents("Lista de quadros", { hyperlink: true, captionLabelIncludingNumbers: "Quadro",
    contentChildren: listaPreenchida("Quadro", PAGINAS.quadros) })];
const listaTab = [quebra(), centro("LISTA DE TABELAS", { bold: true }), ...vazio(1),
  new TableOfContents("Lista de tabelas", { hyperlink: true, captionLabelIncludingNumbers: "Tabela",
    contentChildren: listaPreenchida("Tabela", PAGINAS.tabelas) })];
const sumario = [quebra(), centro("SUMÁRIO", { bold: true }), ...vazio(1),
  new TableOfContents("Sumário", { hyperlink: true, headingStyleRange: "1-3",
    contentChildren: PAGINAS.sumario.map(([n, t, pg]) => entradaLista(t, pg, n, n === 1)) })];

// ---------------------------------------------------------------- TEXTUAIS
const per = S.periodos.join(" e ");
const linhasPeriodo = S.bronze_por_periodo.map((b) => `${b.periodo}: ${fmt(b.linhas)} linhas`).join("; ");

const introducao = [
  H1("1 Introdução e objetivo do PI"),
  PR("O preço dos combustíveis influencia diretamente o custo logístico, a inflação e a competitividade de " +
     "empresas que dependem de transporte rodoviário. No Brasil, a ANP realiza semanalmente o Levantamento de " +
     "Preços de Combustíveis em milhares de postos revendedores e publica os resultados no Portal de Dados " +
     "Abertos (ANP, 2026). Apesar de públicos, esses dados chegam em arquivos semestrais extensos, sem " +
     "padronização de tipos e sem estrutura voltada à análise, o que dificulta seu uso direto na tomada de decisão."),
  PR("Segundo Sharda, Delen e Turban (2019), sistemas de ~Business Intelligence~ (BI) transformam dados " +
     "operacionais em informação para apoiar decisões, o que exige um processo confiável de integração e uma " +
     "modelagem orientada à consulta. Nesse contexto, este Projeto Integrador propõe uma solução de apoio decisório " +
     "que converte a série histórica da ANP em um ~data warehouse~ dimensional, alimentado por um ~pipeline~ " +
     "de dados auditável."),
  H2("1.1 Objetivo geral"),
  PR("Desenvolver uma solução de apoio decisório aos negócios que extraia, trate e modele os dados públicos de " +
     "preços de combustíveis da ANP, disponibilizando indicadores de preço, variação, dispersão e paridade por " +
     "região, estado, município, produto e bandeira."),
  H2("1.2 Objetivos específicos"),
  marcador("Selecionar e documentar uma fonte de dados pública, confiável e com volume adequado ao processamento distribuído;"),
  marcador("Definir as atividades de apoio decisório, as perguntas de negócio e os indicadores que orientam a modelagem;"),
  marcador("Projetar o modelo dimensional (esquema estrela) com grão, dimensões e medidas explícitos;"),
  marcador("Definir e implementar o processo de ETL em arquitetura medalhão (bronze, silver e gold) com Python, Apache Spark e MySQL;"),
  marcador("Garantir rastreabilidade e qualidade dos dados por meio de regras de validação, quarentena e auditoria;"),
  marcador("Preparar a base para as etapas seguintes: visualização, publicação em nuvem e demonstração da solução."),
  H2("1.3 Justificativa"),
  PR("A escolha do tema considera a relevância econômica dos combustíveis, a disponibilidade de dados oficiais " +
     "atualizados e a riqueza dimensional do conjunto (tempo, produto, localidade, revenda e bandeira), que " +
     "permite aplicar de forma integrada os conteúdos de banco de dados, modelagem dimensional, governança, " +
     "segurança e processamento de grandes volumes estudados no curso."),
];

const visaoGeral = [
  H1("2 Visão geral da solução proposta"),
  PR("A solução é um ~pipeline~ de dados em lote (~batch~) que coleta os arquivos oficiais da ANP, os processa " +
     "com Apache Spark e os armazena no MySQL em três camadas de refinamento progressivo, segundo a " +
     "arquitetura medalhão (DATABRICKS, 2024). A camada gold contém o modelo dimensional consumido pela " +
     "ferramenta de visualização. A Figura 1 resume a arquitetura."),
  ...figura("Figura", "Arquitetura medalhão da solução", "fig1_arquitetura_medalhao.png", 16),
  H2("2.1 Escolha da fonte de dados"),
  PR("Foi adotada a **Série Histórica de Preços de Combustíveis – combustíveis automotivos**, publicada pela ANP " +
     "no Portal de Dados Abertos do Governo Federal (ANP, 2026). A escolha se justifica por cinco critérios:"),
  marcador("**Confiabilidade:** dado oficial, coletado por metodologia pública da agência reguladora do setor;"),
  marcador("**Acesso aberto e automatizável:** arquivos ZIP semestrais disponíveis por URL estável, sem autenticação;"),
  marcador("**Volume:** cerca de 400 mil registros por semestre, compatível com o processamento distribuído em Spark;"),
  marcador("**Riqueza dimensional:** permite análises por tempo, produto, região, UF, município, revenda e bandeira;"),
  marcador("**Atualização contínua:** novos semestres são publicados periodicamente, o que viabiliza cargas incrementais."),
  PR(`Nesta etapa foram processados os semestres ${per} (${linhasPeriodo}). Cada arquivo possui 16 colunas, ` +
     "separador ponto e vírgula, vírgula como separador decimal e codificação UTF-8 com BOM. O Quadro 1 apresenta " +
     "o dicionário de dados da origem e o tratamento previsto para cada atributo."),
  ...quadro("Quadro", "Dicionário de dados da fonte (ANP) e tratamento no ETL",
    ["Coluna de origem", "Descrição", "Tratamento na silver"],
    [
      ["Regiao - Sigla", "Sigla da região (N, NE, CO, SE, S)", "Validação de domínio; nome da região"],
      ["Estado - Sigla", "Sigla da UF", "Validação de domínio (27 UF); nome da UF"],
      ["Municipio", "Município da revenda", "Trim, maiúsculas, espaços colapsados"],
      ["Revenda", "Razão social do posto", "Padronização textual"],
      ["CNPJ da Revenda", "CNPJ do estabelecimento", "Apenas dígitos; 14 posições; validação"],
      ["Nome da Rua / Numero Rua / Complemento", "Endereço", "Concatenados em endereco"],
      ["Bairro / Cep", "Bairro e CEP", "CEP apenas dígitos (8 posições)"],
      ["Produto", "GASOLINA, GASOLINA ADITIVADA, ETANOL, DIESEL, DIESEL S10, GNV", "Domínio; categoria do produto"],
      ["Data da Coleta", "Data da pesquisa (dd/mm/aaaa)", "Conversão para DATE; inválidas rejeitadas"],
      ["Valor de Venda", "Preço ao consumidor (R$)", "DECIMAL(10,3); faixa R$ 1 a R$ 20"],
      ["Valor de Compra", "Preço de aquisição (R$), quando informado", "DECIMAL(10,3); zero vira nulo"],
      ["Unidade de Medida", "R$ / litro ou R$ / m³ (GNV)", "Padronizada para L ou M3"],
      ["Bandeira", "Distribuidora (ex.: VIBRA, IPIRANGA) ou BRANCA", "Tipo: BANDEIRADA ou BANDEIRA BRANCA"],
    ], [4.2, 6.0, 5.8], "Fonte: elaborado pelos autores com base em ANP (2026)."),
  H2("2.2 Tecnologias e infraestrutura"),
  PR("A linguagem Python foi adotada para a orquestração, e o Apache Spark 3.5, por meio da API PySpark, para o " +
     "processamento, por oferecer execução distribuída em memória e uma API declarativa de ~DataFrames~ (DAMJI " +
     "et al., 2020). O MySQL 8.4 armazena as camadas em bancos separados (anp_bronze, anp_silver, anp_gold) e " +
     "os metadados de execução (anp_metadados), o que permite aplicar permissões por camada: o usuário de BI " +
     "acessa apenas a gold, em linha com o princípio do menor privilégio. Toda a infraestrutura é definida em " +
     "Docker Compose (Figura 2), o que garante reprodutibilidade em qualquer máquina e facilita a futura " +
     "publicação em nuvem."),
  ...figura("Figura", "Infraestrutura conteinerizada (Docker Compose)", "fig3_infraestrutura_docker.png", 15.5),
  ...quadro("Quadro", "Componentes da solução",
    ["Componente", "Tecnologia", "Papel na solução"],
    [
      ["Orquestração e extração", "Python 3.11 (requests, PyMySQL)", "Download, validação, auditoria e controle das etapas"],
      ["Processamento", "Apache Spark 3.5.3 (PySpark) – 1 master e 1 worker", "Transformações distribuídas das camadas"],
      ["Armazenamento", "MySQL 8.4 + Connector/J (JDBC)", "Camadas bronze, silver, gold e metadados"],
      ["Infraestrutura", "Docker e Docker Compose", "Ambiente reprodutível e isolado"],
      ["Qualidade", "pytest + regras no pipeline", "Testes unitários e verificações a cada carga"],
      ["Consulta e visualização", "Adminer; Metabase (etapa final)", "Inspeção dos dados e painéis de BI"],
      ["Versionamento", "Git (repositório indicado)", "Código, DDL e documentação"],
    ], [4.0, 5.5, 6.5]),
];

const apoioDecisorio = [
  H1("3 Definição das atividades de apoio decisório aos negócios"),
  PR("As atividades de apoio decisório partem da identificação dos usuários da informação e das decisões que " +
     "eles precisam tomar. Seguindo a abordagem de Kimball e Ross (2013), o modelo é derivado das perguntas de " +
     "negócio, e não da estrutura do arquivo de origem."),
  H2("3.1 Público-alvo e decisões apoiadas"),
  marcador("**Gestores de frota e logística:** definir onde e quando abastecer, estimar o custo de rotas e negociar contratos;"),
  marcador("**Revendedores (postos):** posicionar preços frente à concorrência local e acompanhar margens;"),
  marcador("**Órgãos de defesa do consumidor e fiscalização:** identificar preços atípicos e baixa concorrência;"),
  marcador("**Consumidores e analistas de mercado:** decidir entre etanol e gasolina e acompanhar tendências regionais."),
  H2("3.2 Perguntas de negócio e indicadores"),
  PR("O Quadro 3 relaciona as perguntas de negócio aos indicadores (KPI) e aos elementos do modelo que os sustentam."),
  ...quadro("Quadro", "Perguntas de negócio, indicadores e fonte no modelo",
    ["Pergunta de negócio", "Indicador (KPI)", "Elementos do modelo"],
    [
      ["Como evolui o preço de cada combustível por UF e região?", "Preço médio e mediano; variação mensal (%)", "fato × dim_tempo × dim_produto × dim_localidade; agg_preco_mensal_uf_produto"],
      ["Onde o combustível é mais caro ou mais barato?", "Ranking de municípios por preço médio", "vw_ranking_municipios_ultimo_mes"],
      ["Em quais estados o etanol compensa?", "Paridade etanol/gasolina (< 70%)", "vw_paridade_etanol_gasolina"],
      ["Postos bandeirados cobram mais que os de bandeira branca?", "Diferença de preço médio por tipo de bandeira", "dim_bandeira; vw_bandeirada_vs_branca"],
      ["Qual a margem bruta praticada?", "Margem bruta média (venda − compra)", "fato.margem_bruta; agg_preco_mensal_bandeira"],
      ["Onde há menor concorrência de preço?", "Coeficiente de variação (%) por UF/produto", "agg_preco_mensal_uf_produto"],
      ["Quais revendas praticam preços atípicos?", "Quantidade e percentual de outliers", "fato.flag_outlier × dim_revenda"],
      ["Qual a cobertura da pesquisa?", "Nº de coletas e de revendas pesquisadas", "fato.qtd_coleta; COUNT DISTINCT sk_revenda"],
    ], [5.4, 4.8, 5.8]),
  H2("3.3 Modelo dimensional"),
  PR("O modelo adota o esquema estrela, no qual uma tabela fato central se relaciona com dimensões " +
     "desnormalizadas, o que simplifica as consultas e melhora o desempenho analítico (KIMBALL; ROSS, 2013; " +
     "MACHADO, 2014). A Figura 3 apresenta o modelo implementado na camada gold."),
  ...figura("Figura", "Modelo dimensional em esquema estrela (camada gold)", "fig2_modelo_dimensional.png", 15),
  H3("3.3.1 Processo de negócio e grão"),
  PR("O processo de negócio modelado é o **levantamento de preços de combustíveis**. O grão da tabela fato é " +
     "**uma coleta de preço de um produto, em uma revenda, em um dia**, o nível mais atômico disponível na origem. " +
     "Esse grão permite qualquer agregação posterior (por mês, UF, região ou bandeira) sem perda de informação."),
  H3("3.3.2 Dimensões"),
  ...quadro("Quadro", "Dimensões do modelo",
    ["Dimensão", "Principais atributos", "Hierarquia / observação"],
    [
      ["dim_tempo", "data, dia, mês, nome do mês, ano-mês, trimestre, semestre, ano, semana, dia da semana, fim de semana", "Dia → mês → trimestre → semestre → ano; calendário contínuo gerado no ETL"],
      ["dim_produto", "produto, categoria, unidade de medida", "Produto → categoria (GASOLINA, ETANOL, DIESEL, GNV)"],
      ["dim_localidade", "município, UF (sigla e nome), região (sigla e nome)", "Município → UF → região"],
      ["dim_revenda", "CNPJ, CNPJ raiz, razão social, endereço, bairro, CEP", "SCD tipo 1 (atributos da coleta mais recente)"],
      ["dim_bandeira", "bandeira, tipo de bandeira", "Bandeira → tipo; associada à coleta, preservando trocas de bandeira"],
    ], [3.2, 7.0, 5.8]),
  H3("3.3.3 Fato e medidas"),
  PR("A tabela fato_preco_combustivel possui chave primária composta (sk_tempo, sk_produto, sk_revenda), " +
     "chaves estrangeiras para todas as dimensões e as medidas descritas no Quadro 5."),
  ...quadro("Quadro", "Medidas da tabela fato",
    ["Medida", "Definição", "Aditividade"],
    [
      ["valor_venda", "Preço de venda ao consumidor (R$/L ou R$/m³)", "Não aditiva (usar média, mediana, mínimo, máximo)"],
      ["valor_compra", "Preço de aquisição informado pela revenda", "Não aditiva"],
      ["margem_bruta", "valor_venda − valor_compra", "Não aditiva (usar média)"],
      ["qtd_coleta", "Contador de coletas (sempre 1)", "Aditiva"],
      ["flag_outlier", "1 quando o preço está fora de Q1 − 1,5·IQR e Q3 + 1,5·IQR no produto/mês", "Aditiva (contagem de outliers)"],
    ], [3.2, 7.8, 5.0]),
  PR("Complementam o modelo duas tabelas agregadas (agg_preco_mensal_uf_produto e agg_preco_mensal_bandeira), " +
     "que pré-calculam os indicadores mensais e excluem os outliers, e quatro visões analíticas que respondem " +
     "diretamente às perguntas do Quadro 3."),
  H2("3.4 Objetivos e resultados esperados do modelo"),
  marcador("**Consultas simples e rápidas:** responder às perguntas de negócio com junções diretas entre fato e dimensões e agregados pré-calculados;"),
  marcador("**Consistência:** uma única definição para cada indicador, compartilhada por todos os painéis;"),
  marcador("**Histórico:** análise temporal contínua, inclusive em dias sem coleta, graças ao calendário completo da dim_tempo;"),
  marcador("**Integridade:** chaves estrangeiras garantidas pelo banco e reconciliação dos totais entre silver e gold;"),
  marcador("**Extensibilidade:** inclusão de novos semestres, de GLP ou de dados de vendas sem mudar o grão nem as dimensões conformadas."),
];

// --- ETL
const rej = S.rejeitados_por_motivo.map((r) => [r.motivo, fmt(r.qtd), pct(r.qtd / S.bronze_total * 100, 3)]);
const etl = [
  H1("4 Definição do processo de extração, transformação e carga (ETL)"),
  PR("O ETL é o processo que extrai os dados das fontes, os ajusta às regras de qualidade e de negócio e os " +
     "carrega no ambiente analítico (KIMBALL; ROSS, 2013; INMON, 2005). Nesta solução, o processo é dividido " +
     "em cinco etapas encadeadas, executadas pelo orquestrador main.py, que podem ser processadas em " +
     "conjunto ou isoladamente. O Quadro 6 sintetiza o objetivo, as atividades e o resultado esperado de cada etapa."),
  ...quadro("Quadro", "Etapas do ETL: objetivos e resultados esperados",
    ["Etapa", "Objetivo", "Principais atividades", "Resultado esperado"],
    [
      ["1. Extração (landing)", "Obter os arquivos oficiais de forma rastreável", "Download com retentativas; descompactação; validação do layout (16 colunas); detecção de codificação; hash SHA-256; manifesto JSON", "CSV original íntegro e documentado; reexecução não baixa de novo"],
      ["2. Bronze", "Preservar o dado bruto com linhagem", "Leitura distribuída do CSV; todas as colunas como texto; inclusão de período, arquivo, URL, hash da linha e data de ingestão; substituição por período", "anp_bronze.precos_combustiveis_raw fiel à origem e reprocessável"],
      ["3. Silver", "Produzir dado confiável e padronizado", "Tipagem (data, decimal); padronização textual; CNPJ/CEP; domínios; faixa de preço; deduplicação; marcação de outliers; quarentena", "anp_silver.precos_combustiveis limpo e único por revenda/produto/dia; rejeitados com motivo"],
      ["4. Gold", "Disponibilizar o modelo dimensional", "Geração de chaves substitutas; carga de dimensões e fato; agregados mensais; visões analíticas", "Esquema estrela íntegro, pronto para BI"],
      ["5. Auditoria e qualidade", "Garantir rastreabilidade e confiança", "Registro de cada etapa (tempo, linhas, status); verificações automáticas de qualidade", "anp_metadados com histórico de execuções e regras"],
    ], [2.6, 3.4, 6.0, 4.0]),
  H2("4.1 Extração"),
  PR("O módulo de extração monta a URL oficial de cada semestre (ca-AAAA-SS.zip), realiza o ~download~ com até " +
     "quatro tentativas e confirma que o conteúdo é um ZIP válido. Em seguida, descompacta o CSV na zona de " +
     "~landing~, verifica se o cabeçalho corresponde exatamente às 16 colunas esperadas e detecta a codificação do " +
     "arquivo. Por fim, grava um manifesto com URL, hash SHA-256, tamanho, codificação e número de linhas. Se o " +
     "período já tiver sido extraído e o hash conferir, o arquivo é reutilizado, o que torna a etapa idempotente. " +
     "Uma mudança de layout pela ANP interrompe o processo com mensagem explícita, o que impede a carga de dados " +
     "desalinhados."),
  H2("4.2 Camada bronze"),
  PR("O Spark lê o CSV respeitando aspas, pois alguns endereços contêm o próprio separador, e aplica um esquema " +
     "explícito com todas as colunas do tipo texto. Isso preserva o dado exatamente como publicado e evita " +
     "problemas com o BOM e com acentos no cabeçalho. Cada linha recebe metadados de linhagem e um hash SHA-256 " +
     "do conteúdo original, que permite rastrear qualquer registro da gold até o arquivo de origem. A carga " +
     "remove apenas as linhas do período reprocessado antes de inseri-lo novamente. Ao final, compara-se a " +
     "contagem do arquivo, a do Spark e a do banco."),
  H2("4.3 Camada silver"),
  PR("A camada silver concentra as regras de qualidade. As transformações aplicadas são: conversão da data " +
     "(dd/mm/aaaa) para DATE; conversão de valores no formato brasileiro para DECIMAL(10,3); remoção de espaços " +
     "extras e conversão para maiúsculas; normalização de CNPJ (14 dígitos) e CEP (8 dígitos); padronização da " +
     "unidade de medida; enriquecimento com nomes de região e UF e com a categoria do produto; e classificação " +
     "da bandeira. Os registros são então avaliados pelas regras do Quadro 7. Os reprovados são enviados à " +
     "tabela de quarentena registros_rejeitados, junto com o motivo, e não são descartados silenciosamente."),
  ...quadro("Quadro", "Regras de qualidade da camada silver",
    ["Regra", "Critério", "Ação"],
    [
      ["LINHA_VAZIA", "Linha sem nenhum conteúdo (presente no arquivo de origem)", "Quarentena"],
      ["DATA_COLETA_INVALIDA", "Data ausente ou inexistente no calendário", "Quarentena"],
      ["CNPJ_INVALIDO", "CNPJ vazio ou com tamanho diferente de 14 dígitos", "Quarentena"],
      ["UF_INVALIDA / REGIAO_INVALIDA", "Sigla fora do domínio oficial", "Quarentena"],
      ["MUNICIPIO_AUSENTE", "Município não informado", "Quarentena"],
      ["PRODUTO_DESCONHECIDO / UNIDADE_DESCONHECIDA", "Valor fora do domínio de produtos e unidades", "Quarentena"],
      ["VALOR_VENDA_AUSENTE / FORA_FAIXA", "Preço nulo, não numérico ou fora de R$ 1,00 a R$ 20,00", "Quarentena"],
      ["DUPLICADO", "Mais de uma coleta para o mesmo CNPJ, produto e data", "Mantém a mais recente; demais em quarentena"],
      ["Outlier (IQR)", "Preço fora de [Q1 − 1,5·IQR; Q3 + 1,5·IQR] no produto/mês", "Mantém e marca flag_outlier = 1"],
    ], [5.2, 6.8, 4.0]),
  PR("Os outliers são apenas marcados, e não removidos, porque podem representar preços reais de interesse para " +
     "a fiscalização. Os indicadores agregados, porém, os desconsideram para não distorcer as médias. Antes da " +
     "carga, o ~pipeline~ verifica a conservação dos registros (lidos = válidos + rejeitados), a unicidade da " +
     "chave e as taxas de rejeição e de outliers."),
  H2("4.4 Camada gold"),
  PR("A camada gold é reconstruída a partir da silver a cada execução. A dim_tempo é gerada como calendário " +
     "contínuo entre a menor e a maior data de coleta. As demais dimensões recebem chaves substitutas " +
     "sequenciais, ordenadas pela chave natural. A dim_revenda adota a estratégia de dimensão de mudança lenta " +
     "do tipo 1. As chaves estrangeiras são declaradas no próprio SGBD, que passa a garantir a integridade " +
     "referencial do modelo (ELMASRI; NAVATHE, 2018). Por isso, a carga respeita a ordem imposta por elas " +
     "(dimensões antes da fato), e o " +
     "processo é validado pela igualdade entre o número de linhas da fato e da silver, pela reconciliação da " +
     "soma de valor_venda e pela ausência de chaves órfãs."),
  H2("4.5 Orquestração, auditoria e segurança"),
  PR("Cada execução recebe um identificador de lote. Todas as etapas registram, na tabela execucao_etl, o " +
     "horário de início e fim, a duração, as quantidades lidas, gravadas e rejeitadas, o status e eventual mensagem " +
     "de erro. As regras de qualidade são registradas em verificacao_qualidade. As credenciais ficam em variáveis " +
     "de ambiente (.env), fora do código-fonte, e foram criados perfis de acesso distintos: o usuário do ETL " +
     "escreve nas camadas, e o usuário de BI apenas lê a gold. Esses controles atendem a requisitos de auditoria " +
     "e governança de sistemas de informação. As regras da silver são cobertas por testes unitários automatizados."),
  H2("4.6 Resultados da execução preliminar"),
  PR(`A execução completa do ~pipeline~ (lote ${S.id_lote}) processou ${S.periodos.length} semestres no cluster ` +
     `Spark em aproximadamente ${fmt(Math.round(S.duracao_total_seg / 60))} minutos. A Tabela 1 apresenta os ` +
     "volumes por camada, e a Tabela 2, os registros enviados à quarentena."),
  ...tabela("Tabela", "Volumes processados por camada",
    ["Camada / tabela", "Registros", "Observação"],
    [
      ["Landing / bronze (precos_combustiveis_raw)", fmt(S.bronze_total), linhasPeriodo],
      ["Silver (precos_combustiveis)", fmt(S.silver_total), `${pct(S.silver_total / S.bronze_total * 100)} da bronze`],
      ["Silver (registros_rejeitados)", fmt(S.rejeitados_total), `taxa de rejeição de ${pct(S.taxa_rejeicao)}`],
      ["Gold (fato_preco_combustivel)", fmt(S.gold.fato_preco_combustivel), `${fmt(S.outliers)} outliers marcados (${pct(S.outliers / S.silver_total * 100)})`],
      ["Gold (dim_tempo)", fmt(S.gold.dim_tempo), `${S.data_min} a ${S.data_max}`],
      ["Gold (dim_produto)", fmt(S.gold.dim_produto), "6 produtos em 4 categorias"],
      ["Gold (dim_localidade)", fmt(S.gold.dim_localidade), "municípios pesquisados"],
      ["Gold (dim_revenda)", fmt(S.gold.dim_revenda), "revendas distintas"],
      ["Gold (dim_bandeira)", fmt(S.gold.dim_bandeira), "distribuidoras e bandeira branca"],
      ["Gold (agregados)", fmt(S.gold.agg_preco_mensal_uf_produto + S.gold.agg_preco_mensal_bandeira), "linhas mensais por UF/produto e bandeira/produto"],
    ], [5.8, 2.6, 7.6], [1]),
  ...tabela("Tabela", "Registros em quarentena por motivo",
    ["Motivo", "Registros", "% da bronze"], rej, [7.0, 4.0, 5.0], [1, 2]),
  PR(`Todas as verificações de integridade foram aprovadas (${S.verificacoes_ok} de ${S.verificacoes_total}). ` +
     `Como demonstração de uso, a camada gold já responde às perguntas de negócio: em ${S.exemplo.ano_mes}, ` +
     `o preço médio nacional da gasolina comum foi de ${brl(S.exemplo.gasolina_brasil)} por litro, e o etanol ` +
     `foi mais vantajoso (paridade abaixo de 70%) em ${S.exemplo.ufs_etanol} das 27 unidades da federação. ` +
     `Na média do período, os postos bandeirados cobraram ${brl(S.exemplo.spread_bandeira)} a mais por litro ` +
     "de gasolina comum do que os de bandeira branca."),
];

const proximos = [
  H1("5 Organização da equipe e próximos passos"),
  PR(`Esta etapa entregou a definição das atividades de apoio ` +
     "decisório, o modelo dimensional e o processo de ETL em arquitetura medalhão, já implementado e validado " +
     `com dados reais. O trabalho foi dividido entre os oito integrantes da equipe ${EQUIPE} conforme o ` +
     "Quadro 8, e cada integrante responde pelos artefatos da sua frente no repositório."),
  ...quadro("Quadro", "Papéis e responsabilidades na Primeira Etapa",
    ["Integrante", "Papel", "Responsabilidades e artefatos"],
    [
      [AIRON, "Engenharia de dados – extração e bronze", "Pesquisa e escolha da fonte ANP; dicionário de dados (Quadro 1); módulo de extração (download, validação de layout, manifesto); ingestão na camada bronze"],
      [DOUGLAS, "Apoio em engenharia de dados – extração e bronze", "Conferência do dicionário de dados com o layout dos arquivos da ANP; testes do download e da validação de layout; verificação da carga na camada bronze"],
      [INGRID, "Qualidade de dados – silver", "Regras de limpeza, padronização e validação; quarentena; deduplicação e outliers; testes unitários automatizados"],
      [JOAO, "Modelagem dimensional – gold", "Perguntas de negócio e KPIs; esquema estrela (fato e dimensões); tabelas agregadas e visões analíticas"],
      [JOSE, "Tech lead; arquitetura e infraestrutura", "Liderança técnica da equipe: decisões de arquitetura e de tecnologia, divisão das frentes de trabalho e revisão do código dos demais integrantes; arquitetura medalhão; ambiente Docker (MySQL e cluster Spark); orquestração, auditoria e segurança de acesso; integração do código no repositório"],
      [JULIANO, "Apoio em modelagem dimensional – gold", "Validação dos KPIs e das perguntas de negócio; conferência das tabelas agregadas e das visões analíticas com consultas SQL"],
      [PATRICK, "Apoio em arquitetura e infraestrutura", "Testes de execução do ambiente Docker e do pipeline completo; revisão dos scripts SQL de criação dos esquemas; apoio à auditoria"],
      [STELLA, "Documentação e normalização ABNT", "Redação, revisão e formatação do relatório; referências e citações; figuras e quadros; conferência dos requisitos do roteiro do PI"],
    ], [4.2, 4.0, 7.8]),
  PR("A camada gold já está pronta para ser consumida por ferramentas de " +
     "visualização, e as atividades previstas estão distribuídas no Quadro 9."),
  ...quadro("Quadro", "Planejamento da versão final e responsabilidades",
    ["Atividade", "Entregável", "Responsável"],
    [
      ["Painéis de visualização conectados ao modelo dimensional", "Painéis no Metabase (ou ferramenta indicada)", JOAO],
      ["Liderança técnica (tech lead)", "Decisões técnicas, revisão e integração das entregas de todas as frentes", JOSE],
      ["Publicação da solução em nuvem", "Containers e banco em provedor cloud indicado", JOSE],
      ["Consultas SQL de apoio aos painéis", "Consultas e visões validadas para cada indicador", JULIANO],
      ["Apoio à publicação em nuvem", "Roteiro de implantação e testes do ambiente publicado", PATRICK],
      ["Carga incremental e publicação dos códigos", "Novos semestres via ANP_PERIODOS; repositório com histórico de commits", AIRON],
      ["Monitoramento de qualidade e segurança", "Painel de auditoria (anp_metadados); revisão de acessos e backup", INGRID],
      ["Testes da carga incremental", "Validação dos novos semestres carregados nas camadas bronze e silver", DOUGLAS],
      ["Vídeo de demonstração e documentação final", "Vídeo no repositório indicado; relatório final ABNT", STELLA],
    ], [5.8, 6.2, 4.0]),
];

const consideracoes = [
  H1("6 Considerações parciais"),
  PR("Os objetivos previstos para a Primeira Etapa foram atingidos. A fonte de dados escolhida mostrou-se " +
     "adequada à proposta: é oficial, aberta, volumosa e rica em dimensões de análise, e o seu layout estável " +
     "permitiu automatizar integralmente a extração. As atividades de apoio decisório foram traduzidas em " +
     "perguntas de negócio, indicadores e um modelo dimensional em esquema estrela, e o processo de ETL, além de " +
     "definido, foi implementado e executado com dados reais, com todas as verificações de integridade aprovadas."),
  PR("A execução preliminar também evidenciou limitações que orientam as próximas etapas. A rejeição observada " +
     "decorreu apenas de linhas vazias do arquivo de origem, o que indica boa qualidade da fonte, mas as demais " +
     "regras ainda precisam ser exercitadas com um histórico mais longo. A estratégia de dimensão de mudança " +
     "lenta do tipo 1 na dim_revenda não preserva o histórico cadastral das revendas, e o escopo atual não inclui " +
     "o GLP nem dados de volume de vendas. Esses pontos, somados à visualização dos indicadores, à publicação em " +
     "nuvem e ao vídeo de demonstração, compõem o planejamento da versão final apresentado no Quadro 9."),
];

const referencias = [
  new Paragraph({ heading: HeadingLevel.HEADING_1, alignment: AlignmentType.CENTER,
                  children: [txt("REFERÊNCIAS", { bold: true })] }),
  ...vazio(1),
  ...[
    "AGÊNCIA NACIONAL DO PETRÓLEO, GÁS NATURAL E BIOCOMBUSTÍVEIS (ANP). **Série histórica de preços de combustíveis e de GLP**. Brasília, DF: ANP, 2026. Disponível em: https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis. Acesso em: 29 nov. 2026.",
    "DAMJI, J. S. et al. **Learning Spark**: lightning-fast data analytics. 2. ed. Sebastopol: O'Reilly Media, 2020.",
    "DATABRICKS. **What is a medallion architecture?** San Francisco: Databricks, 2024. Disponível em: https://www.databricks.com/glossary/medallion-architecture. Acesso em: 29 nov. 2026.",
    "ELMASRI, R.; NAVATHE, S. B. **Sistemas de banco de dados**. 7. ed. São Paulo: Pearson, 2018.",
    "INMON, W. H. **Building the data warehouse**. 4. ed. Indianapolis: Wiley, 2005.",
    "KIMBALL, R.; ROSS, M. **The data warehouse toolkit**: the definitive guide to dimensional modeling. 3. ed. Indianapolis: Wiley, 2013.",
    "MACHADO, F. N. R. **Banco de dados**: projeto e implementação. São Paulo: Saraiva/Érica, 2014.",
    "SHARDA, R.; DELEN, D.; TURBAN, E. **Business Intelligence e análise de dados para gestão do negócio**. 4. ed. Porto Alegre: Bookman, 2019.",
  ].map((r) => new Paragraph({ alignment: AlignmentType.LEFT, spacing: { line: 240, after: 240 }, children: rico(r, { semAuto: true }) })),
];

// ---------------------------------------------------------------- documento
const pagina = {
  size: { width: 11906, height: 16838 }, // A4
  margin: { top: CM(3), bottom: CM(2), left: CM(3), right: CM(2), header: CM(2), footer: CM(1.25) },
};
const cabecalho = new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT,
  children: [new TextRun({ children: [PageNumber.CURRENT], font: FONTE, size: 20 })] })] });

const doc = new Document({
  creator: "Equipe PI2604",
  title: "Projeto Integrador – Apoio Decisório aos Negócios – Etapa 1",
  
  styles: {
    default: { document: { run: { font: FONTE, size: 24 }, paragraph: { spacing: { line: 360 } } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONTE, size: 24, bold: true },
        paragraph: { spacing: { before: 0, after: 360, line: 360 }, keepNext: true, outlineLevel: 0, pageBreakBefore: true } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONTE, size: 24, bold: true },
        paragraph: { spacing: { before: 360, after: 240, line: 360 }, keepNext: true, outlineLevel: 1 } },
      ...["Figura", "Quadro", "Tabela"].map((r) => ({ id: `Legenda${r}`, name: `Legenda ${r}`, basedOn: "Normal", next: "Normal",
        run: { font: FONTE, size: 20, bold: true },
        paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60, line: 240 }, keepNext: true } })),
      ...[["TOC1", "toc 1", 0], ["TOC2", "toc 2", 0.5], ["TOC3", "toc 3", 1.0], ["TableofFigures", "table of figures", 0]]
        .map(([id, name, rec]) => ({ id, name, basedOn: "Normal", next: "Normal",
          run: { font: FONTE, size: 24 },
          paragraph: { spacing: { before: 0, after: 0, line: 360 }, indent: { left: CM(rec), right: CM(0.6) } } })),
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONTE, size: 24 },
        paragraph: { spacing: { before: 240, after: 240, line: 360 }, keepNext: true, outlineLevel: 2 } },
    ],
  },
  numbering: { config: [{ reference: "marcadores", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•",
    alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: CM(1.25), hanging: CM(0.5) } } } }] }] },
  sections: [
    { properties: { page: pagina }, children: [...capa] },
    { properties: { page: { ...pagina, pageNumbers: { start: 1 } } },
      children: [...folhaRosto.slice(1), ...resumo, ...listaFig, ...listaQuad, ...listaTab, ...sumario] },
    { properties: { page: pagina }, headers: { default: cabecalho },
      children: [...introducao, ...visaoGeral, ...apoioDecisorio, ...etl, ...proximos, ...consideracoes, ...referencias] },
  ],
});

// troca os marcadores §SEQ:rótulo:n§ por campos SEQ com o resultado já preenchido
function posProcessar(buf) {
  const { unzipSync, zipSync, strFromU8, strToU8 } = require("fflate");
  const arq = unzipSync(new Uint8Array(buf));
  const xml = strFromU8(arq["word/document.xml"]).replace(
    /<w:r>(<w:rPr>(?:(?!<\/w:rPr>).)*<\/w:rPr>)?<w:t(?: [^>]*)?>§SEQ:(\w+):(\d+)§<\/w:t><\/w:r>/g,
    (_, rpr = "", rot, n) => `<w:r>${rpr}<w:fldChar w:fldCharType="begin"/></w:r>` +
      `<w:r>${rpr}<w:instrText xml:space="preserve"> SEQ ${rot} \\* ARABIC </w:instrText></w:r>` +
      `<w:r>${rpr}<w:fldChar w:fldCharType="separate"/></w:r><w:r>${rpr}<w:t>${n}</w:t></w:r>` +
      `<w:r>${rpr}<w:fldChar w:fldCharType="end"/></w:r>`);
  if (xml.includes("§SEQ:")) throw new Error("marcador de legenda não substituído");
  arq["word/document.xml"] = strToU8(xml);
  return Buffer.from(zipSync(arq));
}

Packer.toBuffer(doc).then((b) => { fs.writeFileSync(SAIDA, posProcessar(b)); console.log("Relatório gerado:", SAIDA); });
