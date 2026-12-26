"use strict";

const dados = JSON.parse(document.getElementById("dados").textContent);
const orcamento = document.getElementById("orcamento");
const combustivel = document.getElementById("gasolina");
const fichas = [...document.querySelectorAll("[data-custo]")];
const trechos = [...document.querySelectorAll("[data-trecho]")];
const moeda = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const litros = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 1 });
const statusEdicao = document.getElementById("edicao-status");
const entradas = [...document.querySelectorAll("input[name]")];

function entrada(elemento, nome) {
  return elemento.querySelector('input[name="' + nome + '"]');
}

function numero(campo) {
  return campo.value !== "" && campo.validity.valid ? campo.valueAsNumber : null;
}

function faixa(minimo, maximo) {
  const inicio = moeda.format(minimo);
  const fim = moeda.format(maximo);
  return inicio === fim ? inicio : inicio + " a " + fim;
}

function acumulador() {
  return { minimo: 0, maximo: 0, pendentes: 0, incluidos: 0 };
}

function acumular(total, valores) {
  total.minimo += valores.minimo;
  total.maximo += valores.maximo;
  total.pendentes += valores.pendentes;
  total.incluidos += valores.incluidos;
}

function preco(total) {
  return total.pendentes && !total.incluidos ? "Em aberto" : faixa(total.minimo, total.maximo);
}

function resumo(id, total) {
  document.getElementById(id + "-total").textContent = preco(total);
  const rotulo = total.incluidos ? "Subtotal parcial · " : "";
  document.getElementById(id + "-nota").textContent = total.pendentes
    ? rotulo + total.pendentes + " a cotar ou revisar"
    : "Itens do orçamento incluídos";
}

function lerGasolina() {
  const km = numero(entrada(combustivel, "rodagem_km"));
  const consumo = numero(entrada(combustivel, "consumo_km_l"));
  const precoLitro = numero(entrada(combustivel, "preco_litro"));
  const valido = km !== null && consumo > 0 && precoLitro !== null;
  const total = acumulador();
  if (valido) {
    const volume = km / consumo;
    const custo = volume * precoLitro;
    total.minimo = total.maximo = custo;
    total.incluidos = 1;
    document.getElementById("litros").textContent = litros.format(volume) + " L estimados";
  } else {
    total.pendentes = 1;
    document.getElementById("litros").textContent = "Preencha os três campos para calcular.";
  }
  document.getElementById("valor-gasolina").textContent = preco(total);
  return total;
}

function lerCusto(ficha) {
  const minimo = entrada(ficha, "minimo");
  const maximo = entrada(ficha, "maximo");
  const quantidade = entrada(ficha, "quantidade");
  const inicio = numero(minimo);
  const fim = maximo.value === "" ? inicio : numero(maximo);
  const unidades = numero(quantidade);
  const vazio = minimo.value === "" && maximo.value === "";
  const invalido = !minimo.validity.valid || !maximo.validity.valid || unidades === null
    || (!vazio && (inicio === null || fim === null || fim < inicio));
  const total = acumulador();
  ficha.dataset.estado = invalido ? "invalido" : vazio ? "pendente" : "valor";
  maximo.setAttribute("aria-invalid", String(fim !== null && inicio !== null && fim < inicio));
  if (invalido || vazio) {
    total.pendentes = 1;
  } else {
    total.minimo = inicio * unidades;
    total.maximo = fim * unidades;
    total.incluidos = 1;
  }
  ficha.querySelector("[data-valor]").textContent = invalido ? "Revisar valores" : vazio ? "A cotar" : preco(total);
  return total;
}

function atualizarOrcamento() {
  const viagem = lerGasolina();
  const compras = acumulador();
  const categorias = {};
  for (const ficha of fichas) {
    const categoria = ficha.dataset.categoria;
    categorias[categoria] ??= acumulador();
    const custo = lerCusto(ficha);
    acumular(categorias[categoria], custo);
    acumular(categoria === "compras" ? compras : viagem, custo);
  }
  for (const [categoria, total] of Object.entries(categorias)) {
    document.querySelector('[data-total-categoria="' + categoria + '"]').textContent = preco(total);
  }
  const geral = acumulador();
  acumular(geral, viagem);
  acumular(geral, compras);
  resumo("viagem", viagem);
  resumo("compras", compras);
  resumo("geral", geral);
  if (compras.pendentes && !compras.incluidos) {
    document.getElementById("geral-total").textContent = "Em aberto";
    document.getElementById("geral-nota").textContent = "Preencha o valor de compras";
  }
}

function horario(total) {
  const dias = Math.floor(total / 1440);
  const horas = String(Math.floor((total % 1440) / 60)).padStart(2, "0");
  const minutos = String(total % 60).padStart(2, "0");
  return horas + ":" + minutos + (dias ? " (+" + dias + "d)" : "");
}

function atualizarTrecho(trecho) {
  const saida = entrada(trecho, "saida").value;
  const direcao = numero(entrada(trecho, "direcao_min"));
  const pausas = numero(entrada(trecho, "pausas_min"));
  const margem = numero(entrada(trecho, "margem_min"));
  const chegada = trecho.querySelector("[data-chegada]");
  const tempos = trecho.querySelector("[data-tempos]");
  if (!saida || [direcao, pausas, margem].includes(null)) {
    chegada.textContent = "Em aberto";
    tempos.textContent = "Preencha o horário e os minutos.";
    return;
  }
  const [hora, minuto] = saida.split(":").map(Number);
  const maisCedo = hora * 60 + minuto + direcao + pausas;
  chegada.textContent = horario(maisCedo) + (margem ? "–" + horario(maisCedo + margem) : "");
  tempos.textContent = Math.floor(direcao / 60) + "h" + String(direcao % 60).padStart(2, "0")
    + " ao volante · " + pausas + " min de pausa · " + margem + " min de margem";
}

function normalizar(valor) {
  return valor.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
}

const consulta = document.getElementById("consulta");
const resultados = document.getElementById("resultados-busca");
const situacaoBusca = document.getElementById("situacao-busca");
const pesquisaveis = [...document.querySelectorAll("[data-busca]")].map((alvo) => ({
  id: alvo.id, titulo: alvo.dataset.busca, texto: normalizar(alvo.dataset.busca + " " + alvo.textContent),
}));

function buscar() {
  const frases = normalizar(consulta.value.trim()).split(/\s+/).filter(Boolean);
  const encontrados = frases.length
    ? pesquisaveis.filter((item) => frases.every((frase) => item.texto.includes(frase)))
    : [];
  resultados.replaceChildren();
  resultados.hidden = !encontrados.length;
  situacaoBusca.textContent = frases.length ? encontrados.length + " resultado(s)" : "";
  for (const encontrado of encontrados) {
    const linha = document.createElement("li");
    const link = document.createElement("a");
    link.href = "#" + encontrado.id;
    link.textContent = encontrado.titulo;
    link.addEventListener("click", () => {
      const alvo = document.getElementById(encontrado.id);
      if (alvo instanceof HTMLDetailsElement) alvo.open = true;
    });
    linha.append(link);
    resultados.append(linha);
  }
}

function baixarDados() {
  const camposInvalidos = fichas.some((ficha) => ficha.dataset.estado === "invalido")
    || entradas.some((campo) => !campo.validity.valid)
    || [...combustivel.querySelectorAll("input"), ...trechos.flatMap((trecho) => [...trecho.querySelectorAll("input")])]
      .some((campo) => campo.value === "");
  if (camposInvalidos) {
    statusEdicao.textContent = "Revise os campos de rota e os valores inválidos antes de baixar.";
    return;
  }
  const atualizados = JSON.parse(JSON.stringify(dados));
  for (const chave of ["rodagem_km", "consumo_km_l", "preco_litro"]) {
    atualizados.transporte[chave] = numero(entrada(combustivel, chave));
  }
  if (atualizados.transporte.preco_litro !== dados.transporte.preco_litro) {
    atualizados.transporte.status = "Preço informado no painel";
    delete atualizados.transporte.fonte;
    delete atualizados.transporte.consultado_em;
  }
  for (const ficha of fichas) {
    const custo = atualizados.custos[Number(ficha.dataset.custo)];
    const quantidade = entrada(ficha, "quantidade");
    if (quantidade.value !== quantidade.defaultValue) custo.quantidade = numero(quantidade);
    const campoMinimo = entrada(ficha, "minimo");
    const campoMaximo = entrada(ficha, "maximo");
    if ([campoMinimo, campoMaximo].every((campo) => campo.value === campo.defaultValue)) continue;
    const minimo = numero(campoMinimo);
    const maximo = numero(campoMaximo);
    custo.valor = maximo === null ? minimo : [minimo, maximo];
    custo.status = minimo === null ? "A cotar" : "Valor informado no painel";
    delete custo.fonte;
    delete custo.consultado_em;
  }
  for (const trecho of trechos) {
    const [dia, indice] = trecho.dataset.trecho.split(",").map(Number);
    const previsao = atualizados.dias[dia].trechos[indice].previsao;
    previsao.saida = entrada(trecho, "saida").value;
    for (const chave of ["direcao_min", "pausas_min", "margem_min"]) {
      previsao[chave] = numero(entrada(trecho, chave));
    }
    if (previsao.direcao_min !== dados.dias[dia].trechos[indice].previsao.direcao_min) {
      previsao.status = "Duração ajustada no painel";
      delete previsao.fonte;
      delete previsao.consultado_em;
    }
  }
  const arquivo = new Blob([JSON.stringify(atualizados, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(arquivo);
  const link = document.createElement("a");
  link.href = url;
  link.download = "viagem-atualizada.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1_000);
  statusEdicao.textContent = "Dados baixados. Use o JSON para gerar novamente o painel quando quiser.";
}

consulta.closest("section").hidden = false;
consulta.addEventListener("input", buscar);
orcamento.addEventListener("input", atualizarOrcamento);
for (const trecho of trechos) {
  trecho.addEventListener("input", () => atualizarTrecho(trecho));
}
document.getElementById("alternativo")?.addEventListener("click", (evento) => {
  entrada(combustivel, "consumo_km_l").value = evento.currentTarget.value;
  atualizarOrcamento();
});
document.getElementById("salvar").hidden = false;
document.getElementById("baixar").addEventListener("click", baixarDados);
document.getElementById("restaurar").addEventListener("click", () => {
  for (const campo of entradas) campo.value = campo.defaultValue;
  atualizarOrcamento();
  for (const trecho of trechos) atualizarTrecho(trecho);
  statusEdicao.textContent = "Valores iniciais restaurados.";
});
atualizarOrcamento();
