import argparse
import json
from decimal import Decimal, InvalidOperation
from html import escape
from pathlib import Path
from urllib.parse import urlencode, urlsplit


def numero(valor):
    resultado = Decimal(str(valor))
    if not resultado.is_finite() or resultado < 0:
        raise ValueError("Use valores numéricos finitos e maiores ou iguais a zero.")
    return resultado


def faixa(valor):
    if not isinstance(valor, list):
        quantia = numero(valor)
        return quantia, quantia
    minimo, maximo = map(numero, valor)
    if minimo > maximo:
        raise ValueError("O menor valor de uma faixa deve vir primeiro.")
    return minimo, maximo


def reais(valor):
    return "R$ " + f"{valor:,.2f}".translate(str.maketrans(",.", ".,"))


def moeda(minimo, maximo):
    if minimo == maximo:
        return reais(minimo)
    return f"{reais(minimo)} a {reais(maximo)}"


def texto(valor):
    return escape(str(valor))


def link(rotulo, url):
    endereco = urlsplit(url)
    if endereco.scheme != "https" or not endereco.netloc:
        raise ValueError("Use uma URL HTTPS completa nas fontes.")
    return f'<a href="{texto(url)}">{texto(rotulo)}</a>'


def navegacao(trecho):
    destino = trecho["destino"]
    parametros = {"api": 1, "destination": destino, "travelmode": "driving"}
    if trecho.get("origem"):
        parametros["origin"] = trecho["origem"]
    pontos = trecho.get("via", [])
    if len(pontos) > 3:
        raise ValueError("Use até três pontos intermediários por link do Maps.")
    if pontos:
        parametros["waypoints"] = "|".join(pontos)
    maps = link("Google Maps", "https://www.google.com/maps/dir/?" + urlencode(parametros))
    waze = link("Buscar no Waze", "https://waze.com/ul?" + urlencode({"q": destino}))
    return f'<p class="links">{texto(destino)} · {maps} · {waze}</p>'


def lista(itens):
    return "<ul>" + "".join(f"<li>{texto(item)}</li>" for item in itens) + "</ul>"


def linha(titulo, descricao, valor, fonte=None, consultado_em=None):
    detalhes = " · ".join(texto(x) for x in (descricao, consultado_em) if x)
    if fonte:
        detalhes += (" · " if detalhes else "") + link("Fonte", fonte)
    return (
        f'<div class="linha"><div>{texto(titulo)}<small>{detalhes}</small></div>'
        f'<strong>{texto(valor)}</strong></div>'
    )


def despesas(custos, grupo, inicial=Decimal(0)):
    minimo = maximo = inicial
    pendentes = 0
    linhas = []
    for item in custos:
        if item["grupo"] not in {"viagem", "compras"}:
            raise ValueError("O grupo do custo deve ser viagem ou compras.")
        if item["grupo"] != grupo:
            continue
        valor = "A cotar"
        if item["valor"] is None:
            pendentes += 1
        else:
            menor, maior = faixa(item["valor"])
            minimo += menor
            maximo += maior
            valor = moeda(menor, maior)
        linhas.append(linha(item["item"], item["status"], valor, item.get("fonte"), item.get("consultado_em")))
    subtotal = "Em aberto" if pendentes and not maximo else moeda(minimo, maximo)
    detalhes = f"{pendentes} a cotar" if pendentes else "Itens listados"
    linhas.append(linha("Subtotal", detalhes, subtotal))
    return "".join(linhas)


def orcamento(dados):
    transporte = dados["transporte"]
    km = numero(transporte["rodagem_km"])
    consumo = numero(transporte["consumo_km_l"])
    preco = numero(transporte["preco_litro"])
    if not consumo:
        raise ValueError("O consumo deve ser maior que zero.")
    litros = km / consumo
    gasolina = litros * preco
    referencia = f"{km:g} km · {consumo:g} km/L · {litros:.1f} L · {reais(preco)}/L"
    notas = linha("Gasolina", referencia, reais(gasolina), transporte.get("fonte"), transporte.get("consultado_em"))
    if "consumo_alternativo_km_l" in transporte:
        alternativo = numero(transporte["consumo_alternativo_km_l"])
        if not alternativo:
            raise ValueError("O consumo alternativo deve ser maior que zero.")
        notas += linha("Gasolina em outro cenário", f"{alternativo:g} km/L · fora do subtotal", reais(km / alternativo * preco))
    return (
        "<section><h2>Orçamento da viagem</h2>"
        + notas + despesas(dados["custos"], "viagem", gasolina)
        + "</section><section><h2>Compras</h2>"
        + despesas(dados["custos"], "compras")
        + "</section>"
    )


def roteiro(dados):
    dias = []
    for dia in dados["dias"]:
        trechos = "".join(navegacao(trecho) for trecho in dia.get("trechos", []))
        referencias = " · ".join(link(nome, url) for nome, url in dia.get("referencias", {}).items())
        referencias = f'<p class="links">{referencias}</p>' if referencias else ""
        dias.append(
            f'<article><p class="data">{texto(dia["dia"])}</p><h3>{texto(dia["titulo"])}</h3>'
            + lista(dia["agenda"]) + trechos + referencias + "</article>"
        )
    return "".join(dias)


def opcoes(dados):
    alternativas = dados.get("opcoes", [])
    if not alternativas:
        return ""
    linhas = "".join(linha(item["periodo"], item["avaliacao"], item["compras"]) for item in alternativas)
    return f"<section><h2>Comparação de datas</h2>{linhas}</section>"


ESTILO = """
*{box-sizing:border-box}
body{margin:0;background:#eef3f5;color:#16262e;font:1rem/1.55 system-ui,sans-serif}
main{max-width:920px;margin:auto;padding:2.5rem clamp(1rem,4vw,2.8rem)}
h1,h2,h3,p{margin:0}h1{line-height:1.12;font-size:clamp(2rem,6vw,3rem);margin-bottom:.6rem}
h2{margin-bottom:.85rem;font-size:1.4rem}h3{font-size:1.15rem}
header{background:#123a3b;color:#fff;padding:clamp(1.2rem,4vw,2rem);border-radius:1rem}
nav{display:flex;gap:.5rem 1.1rem;flex-wrap:wrap;margin-top:1.2rem}nav a{color:#daf9ee}
section{margin:1.15rem 0;padding:clamp(.9rem,3vw,1.5rem);border:1px solid #d1dfe4;border-radius:.9rem;background:white}
article,.linha{padding:.8rem 0;border-top:1px solid #e0e9eb}
article:first-of-type,.linha:first-of-type{border-top:0}
article p.data{font-size:.9rem;font-weight:700;color:#275c60}
.linha{display:flex;flex-wrap:wrap;align-items:start;gap:.2rem 1rem;justify-content:space-between}
small{display:block;color:#455e67}.links{margin:.5rem 0 0}
a{color:#065f58;text-underline-offset:.15em}ul{padding-left:1.3rem;margin:.4rem 0}
"""


def painel(dados):
    titulo = texto(dados["titulo"])
    descricao = texto(dados.get("descricao", ""))
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<style>{ESTILO}</style>
</head>
<body><main>
<header><h1>{titulo}</h1><p>{descricao}</p>
<nav aria-label="Seções"><a href="#roteiro">Roteiro</a><a href="#orcamento">Orçamento</a><a href="#checklist">Checklist</a></nav>
</header>
{opcoes(dados)}
<section id="roteiro"><h2>Roteiro</h2>{roteiro(dados)}</section>
<div id="orcamento">{orcamento(dados)}</div>
<section id="checklist"><h2>Checklist</h2>{lista(dados["checklist"])}</section>
</main></body></html>
"""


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
