---
name: atualizar-painel
description: Atualiza o roteiro estruturado, pontos no Maps e Waze, orçamento e HTML interativo a partir de dados já pesquisados.
---

# Atualizar o painel

1. Leia [o README](../../../README.md) e o JSON que será atualizado. Preserve as escolhas da família e as evidências que ainda se aplicam.
2. Atualize os trechos com destino, pontos de parada e previsão. Use coordenadas verificadas para abrir navegação no Waze. Use a busca por nome quando houver apenas endereço ou nome público. Inclua no Maps os pontos que definem o corredor.
3. Atualize custos com quantidade, valor unitário ou faixa e situação. Para itens pendentes, mantenha o preço vazio no painel e `null` no JSON. Separe despesas da viagem de compras.
4. Gere o HTML com `python gerar_painel.py local/viagem.json` para a viagem real. Use o exemplo do README para validar mudanças no código.
5. Abra o HTML local. Verifique busca, chegada com pausas, links de parada, ajuste de combustível, recálculo de totais e um custo inicialmente pendente. Se forem publicar, confira que o índice do Git contém apenas código, documentação e exemplo.
