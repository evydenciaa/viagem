import argparse
import json
from datetime import datetime
from decimal import Decimal, InvalidOperation
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import urlencode, urlsplit


ASSETS = Path(__file__).resolve().parent / "painel"
CATEGORIAS = {
    "pedagios": "Pedágios",
    "hospedagem": "Hospedagem",
    "refeicoes": "Refeições",
    "ingressos": "Ingressos",
    "estacionamento": "Estacionamento",
    "travessia": "Travessia",
    "outros": "Outras despesas",
    "compras": "Compras",
}


def numero(valor):
    resultado = Decimal(str(valor))
    if not resultado.is_finite() or resultado < 0:
        raise ValueError("Use valores numéricos finitos e maiores ou iguais a zero.")
    return resultado


def faixa(valor):
    if valor is None:
        return None
    if isinstance(valor, list):
        minimo, maximo = map(numero, valor)
        if minimo > maximo:
            raise ValueError("O menor valor de uma faixa deve vir primeiro.")
        return minimo, maximo
    quantia = numero(valor)
    return quantia, quantia


def reais(valor):
    return "R$ " + f"{valor:,.2f}".translate(str.maketrans(",.", ".,"))


def moeda(valores):
    minimo, maximo = valores
    if minimo == maximo:
        return reais(minimo)
    return f"{reais(minimo)} a {reais(maximo)}"


def texto(valor):
    return escape(str(valor))


def link(rotulo, url, classe=""):
    endereco = urlsplit(url)
    if endereco.scheme != "https" or not endereco.netloc:
        raise ValueError("Use uma URL HTTPS completa nas fontes.")
    return f'<a class="{classe}" href="{texto(url)}">{texto(rotulo)}</a>'


def fonte(dados, rotulo="Fonte"):
    partes = [texto(dados[chave]) for chave in ("status", "consultado_em") if dados.get(chave)]
    if dados.get("fonte"):
        partes.append(link(rotulo, dados["fonte"]))
    return " · ".join(partes)


def waze(destino, coordenadas=None, rotulo="Abrir no Waze"):
    if coordenadas is None:
        parametros = {"q": destino}
    else:
        latitude, longitude = map(Decimal, map(str, coordenadas))
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError("Use coordenadas válidas nas paradas do Waze.")
        parametros = {"ll": f"{latitude},{longitude}", "navigate": "yes"}
    return link(rotulo, "https://waze.com/ul?" + urlencode(parametros), "botao leve")


def navegacao(trecho):
    destino = trecho["destino"]
    parametros = {"api": 1, "destination": destino, "travelmode": "driving"}
    if trecho.get("origem"):
        parametros["origin"] = trecho["origem"]
    via = trecho.get("via", [])
    if len(via) > 3:
        raise ValueError("Use até três pontos intermediários por link do Maps.")
    if via:
        parametros["waypoints"] = "|".join(via)
    maps = link("Ver trajeto no Maps", "https://www.google.com/maps/dir/?" + urlencode(parametros), "botao leve")
    destino_waze = waze(destino, trecho.get("coordenadas"), "Destino no Waze")
    pontos = trecho.get("pontos", [{"nome": ponto} for ponto in via])
    paradas = []
    for ponto in pontos:
        nome = ponto["nome"]
        local = ponto.get("local", nome)
        tipo = f'<small>{texto(ponto["tipo"])}</small>' if ponto.get("tipo") else ""
        paradas.append(f'<li><span>{tipo}{texto(nome)}</span>{waze(local, ponto.get("coordenadas"), "Waze")}</li>')
    if paradas:
        return f'<div class="acoes">{destino_waze}{maps}</div><ol class="pontos">{"".join(paradas)}</ol>'
    return f'<div class="acoes">{destino_waze}{maps}</div>'


def lista(itens):
    return "<ul>" + "".join(f"<li>{texto(item)}</li>" for item in itens) + "</ul>"


def campo(rotulo, nome, valor, tipo="number", minimo="0", passo="any"):
    valor = "" if valor is None else texto(valor)
    limites = f' min="{minimo}" step="{passo}" inputmode="decimal"' if tipo == "number" else ""
    return (
        f'<label><span>{texto(rotulo)}</span>'
        f'<input type="{tipo}" name="{nome}" value="{valor}"{limites}></label>'
    )


def horario(minutos):
    dias, restante = divmod(minutos, 1440)
    hora, minuto = divmod(restante, 60)
    atraso = f" (+{dias}d)" if dias else ""
    return f"{hora:02d}:{minuto:02d}{atraso}"


def trecho_html(trecho, dia, indice, previsao):
    origem = trecho.get("origem")
    destino = trecho["destino"]
    percurso = f"{origem} → {destino}" if origem else destino
    navegadores = navegacao(trecho)
    if not previsao:
        return f'<div class="trecho"><h4>{texto(percurso)}</h4>{navegadores}</div>'

    saida = datetime.strptime(previsao["saida"], "%H:%M")
    direcao = int(numero(previsao["direcao_min"]))
    pausas = int(numero(previsao["pausas_min"]))
    margem = int(numero(previsao["margem_min"]))
    chegada = saida.hour * 60 + saida.minute + direcao + pausas
    janela = f"{horario(chegada)}–{horario(chegada + margem)}" if margem else horario(chegada)
    horas, minutos = divmod(direcao, 60)
    distancia = f'{numero(previsao["km"]):g} km' if "km" in previsao else ""
    resumo = f"{horas}h{minutos:02d} ao volante · {pausas} min de pausa · {margem} min de margem"
    campos = (
        campo("Saída", "saida", saida.strftime("%H:%M"), "time")
        + campo("Direção (min)", "direcao_min", direcao, passo="1")
        + campo("Pausas (min)", "pausas_min", pausas, passo="1")
        + campo("Margem (min)", "margem_min", margem, passo="1")
    )
    return f"""
<div class="trecho" data-trecho="{dia},{indice}">
  <div class="entre"><h4>{texto(percurso)}</h4><span class="metrica">{texto(distancia)}</span></div>
  <div class="chegada">
    <span>Chegada estimada</span>
    <strong data-chegada>{janela}</strong>
    <small data-tempos>{resumo}</small>
  </div>
  <details class="ajustes"><summary>Ajustar tempo</summary><div class="campos">{campos}</div></details>
  <small class="origem">{fonte(previsao, "Roteamento de referência")}</small>
  {navegadores}
</div>"""


def roteiro(dados):
    dias = []
    for indice, dia in enumerate(dados["dias"]):
        trechos = "".join(
            trecho_html(trecho, indice, posicao, trecho.get("previsao"))
            for posicao, trecho in enumerate(dia.get("trechos", []))
        )
        referencias = " · ".join(link(nome, url) for nome, url in dia.get("referencias", {}).items())
        referencias = f'<p class="referencias">{referencias}</p>' if referencias else ""
        dias.append(
            f'<article class="dia" id="dia-{indice}" data-busca="{texto(dia["dia"])} · {texto(dia["titulo"])}">'
            f'<p class="data">{texto(dia["dia"])}</p><h3>{texto(dia["titulo"])}</h3>'
            + lista(dia["agenda"]) + trechos + referencias + "</article>"
        )
    return "".join(dias)


def ficha_custo(item, indice, valores, quantidade, categoria):
    valor = moeda(tuple(v * quantidade for v in valores)) if valores else "A cotar"
    minimo, maximo = valores if valores else (None, None)
    unidade = f'Quantidade ({item["unidade"]})' if item.get("unidade") else "Quantidade"
    campos = (
        campo(unidade, "quantidade", quantidade)
        + campo("Preço unitário (R$)", "minimo", minimo)
        + campo("Teto unitário (R$)", "maximo", maximo if minimo != maximo else None)
    )
    nome = texto(item["item"])
    return f"""
<details id="custo-{indice}" class="custo" data-custo="{indice}" data-categoria="{categoria}" data-busca="{nome}">
  <summary class="entre"><span>{nome}</span><strong data-valor>{valor}</strong></summary>
  <div class="campos">{campos}</div>
  <small class="origem">{fonte(item)}</small>
</details>"""


def somar(destino, valores, quantidade=1):
    if valores is None:
        destino[2] += 1
    else:
        destino[0] += valores[0] * quantidade
        destino[1] += valores[1] * quantidade
        destino[3] += 1


def rotulo_total(total):
    if total[2] and not total[3]:
        return "Em aberto"
    return moeda(total[:2])


def pendencias(total):
    quantidade = total[2]
    if quantidade:
        rotulo = "Subtotal parcial · " if total[3] else ""
        return f"{rotulo}{quantidade} a cotar"
    return "Itens do orçamento incluídos"


def orcamento(dados):
    transporte = dados["transporte"]
    km = numero(transporte["rodagem_km"])
    consumo = numero(transporte["consumo_km_l"])
    preco = numero(transporte["preco_litro"])
    if not consumo:
        raise ValueError("O consumo deve ser maior que zero.")
    litros = km / consumo
    gasolina = litros * preco
    alternativo = transporte.get("consumo_alternativo_km_l")
    if alternativo is not None and not numero(alternativo):
        raise ValueError("O consumo alternativo deve ser maior que zero.")
    botoes = f'<button type="button" id="alternativo" value="{texto(alternativo)}">Simular {texto(alternativo)} km/L</button>' if alternativo else ""
    km_referencia = texto(transporte.get("nota", "Inclua ida, volta e deslocamentos locais."))
    campos = (
        campo("Rodagem total (km)", "rodagem_km", km)
        + campo("Consumo (km/L)", "consumo_km_l", consumo, minimo="0.01")
        + campo("Gasolina (R$/L)", "preco_litro", preco)
    )
    gasolina_html = f"""
<section class="categoria" id="gasolina" data-busca="Gasolina e combustível">
  <div class="entre"><h3>Gasolina</h3><strong id="valor-gasolina">{reais(gasolina)}</strong></div>
  <div class="campos">{campos}</div>
  <div class="entre"><small id="litros">{litros:.1f} L estimados</small>{botoes}</div>
  <small>{km_referencia}</small>
  <small class="origem">{fonte(transporte, "Referência de preço")}</small>
</section>"""
    totais = {categoria: [0, 0, 0, 0] for categoria in CATEGORIAS}
    grupos = {categoria: [] for categoria in CATEGORIAS}
    viagem = [gasolina, gasolina, 0, 1]
    for indice, item in enumerate(dados["custos"]):
        grupo = item["grupo"]
        if grupo not in {"viagem", "compras"}:
            raise ValueError("O grupo do custo deve ser viagem ou compras.")
        categoria = "compras" if grupo == "compras" else item.get("categoria", "outros")
        if categoria not in grupos or (categoria == "compras" and grupo != "compras"):
            raise ValueError(f"Categoria de custo inválida: {categoria}.")
        valores = faixa(item["valor"])
        quantidade = numero(item.get("quantidade", 1))
        somar(totais[categoria], valores, quantidade)
        if grupo == "viagem":
            somar(viagem, valores, quantidade)
        grupos[categoria].append(ficha_custo(item, indice, valores, quantidade, categoria))

    categorias_html = []
    for categoria, rotulo in CATEGORIAS.items():
        if grupos[categoria]:
            categorias_html.append(
                f'<section class="categoria" id="cat-{categoria}"><div class="entre"><h3>{rotulo}</h3>'
                f'<strong data-total-categoria="{categoria}">{rotulo_total(totais[categoria])}</strong>'
                f'</div>{"".join(grupos[categoria])}</section>'
            )

    compras = totais["compras"]
    geral = [a + b for a, b in zip(viagem, compras)]
    compras_em_aberto = compras[2] and not compras[3]
    valor_geral = "Em aberto" if compras_em_aberto else rotulo_total(geral)
    nota_geral = "Preencha o valor de compras" if compras_em_aberto else pendencias(geral)
    resumo = (
        f'<div><span>Viagem, sem compras</span><strong id="viagem-total">{rotulo_total(viagem)}</strong>'
        f'<small id="viagem-nota">{pendencias(viagem)}</small></div>'
        f'<div><span>Compras</span><strong id="compras-total">{rotulo_total(compras)}</strong>'
        f'<small id="compras-nota">{pendencias(compras)}</small></div>'
        f'<div><span>Com compras</span><strong id="geral-total">{valor_geral}</strong>'
        f'<small id="geral-nota">{nota_geral}</small></div>'
    )
    return resumo, gasolina_html + "".join(categorias_html)


def opcoes(dados):
    alternativas = dados.get("opcoes", [])
    if not alternativas:
        return ""
    linhas = "".join(
        f'<li><strong>{texto(item["periodo"])}</strong><span>{texto(item["compras"])}</span>'
        f'<small>{texto(item["avaliacao"])}</small></li>' for item in alternativas
    )
    return f'<details class="bloco"><summary>Comparar datas</summary><ul class="opcoes">{linhas}</ul></details>'


def fontes(dados):
    fichas = []
    for indice, item in enumerate(dados.get("fontes", [])):
        titulo = item["titulo"]
        fichas.append(
            f'<li id="fonte-{indice}" data-busca="{texto(titulo)}">'
            f'{link(titulo, item["url"])}<small>{texto(item["tipo"])}'
            f' · {texto(item["consultado_em"])} · {texto(item["nota"])}</small></li>'
        )
    if fichas:
        return '<h3>Fontes consultadas</h3><ul class="fontes">' + "".join(fichas) + "</ul>"
    return ""


def painel(dados):
    resumo, custos = orcamento(dados)
    return Template((ASSETS / "index.html").read_text(encoding="utf-8")).substitute(
        titulo=texto(dados["titulo"]),
        descricao=texto(dados.get("descricao", "")),
        resumo=resumo,
        roteiro=roteiro(dados),
        opcoes=opcoes(dados),
        custos=custos,
        fontes=fontes(dados),
        checklist=lista(dados["checklist"]),
        estilo=(ASSETS / "painel.css").read_text(encoding="utf-8"),
        script=(ASSETS / "painel.js").read_text(encoding="utf-8"),
        dados=json.dumps(dados, ensure_ascii=False, default=float).replace("<", r"\u003c"),
    )


def main():
    parser = argparse.ArgumentParser(description="Gera um painel de viagem HTML que abre sem internet.")
    parser.add_argument("config", type=Path, help="Arquivo JSON do roteiro.")
    parser.add_argument("--saida", type=Path, default=Path("local/painel.html"))
    args = parser.parse_args()
    if args.config.resolve() == args.saida.resolve():
        parser.error("Use arquivos diferentes para a configuração e a saída.")
    try:
        dados = json.loads(args.config.read_text(encoding="utf-8-sig"), parse_float=Decimal)
        conteudo = painel(dados)
        args.saida.parent.mkdir(parents=True, exist_ok=True)
        args.saida.write_text(conteudo, encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError, InvalidOperation) as erro:
        parser.exit(1, f"Erro ao gerar o painel: {erro}\n")
    print(f"Painel salvo em {args.saida}.")


if __name__ == "__main__":
    main()
