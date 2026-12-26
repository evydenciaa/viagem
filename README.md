# Planejador de viagem de carro

Painel HTML para organizar os dias da viagem, abrir paradas no Waze, ver o corredor no Maps e recalcular o orçamento. O arquivo abre no celular ou computador sem servidor e sem acesso à internet. Os links externos abrem no aplicativo ou site.

## Abrir o painel

Com Python 3 instalado, rode no PowerShell a partir da pasta do repositório.

```powershell
python .\gerar_painel.py .\data\viagem.exemplo.json --saida .\local\exemplo.html
```

Abra `local/exemplo.html`. Para a viagem real, copie o JSON de exemplo para `local/viagem.json` se ainda não tiver um arquivo e rode `python .\gerar_painel.py .\local\viagem.json`. O painel fica em `local/painel.html`.

## Usar a tela

- **Trajetos.** Abra o próximo ponto ou destino no Waze. O Maps mostra os pontos intermediários do corredor. Em **Ajustar tempo**, mude saída, direção, pausas ou margem e veja a nova janela de chegada. Consulte trânsito e horário de saída no Waze.
- **Orçamento.** Mude rodagem, consumo e preço do litro. Abra cada despesa para alterar quantidade e preço unitário. Um teto maior cria uma faixa. Os subtotais mostram as pendências e as compras têm valor próprio.
- **Pesquisa.** Use a busca para localizar um dia, parada, despesa ou fonte. Consulte também [fontes para atualizar a viagem](docs/fontes.md) e o [checklist de estrada e fronteira](docs/checklist.md).
- **Salvar alterações.** Baixe o JSON atualizado no rodapé. Guarde-o em `local/` e use-o como entrada do gerador na próxima vez. Restaurar valores retorna ao cenário incorporado no HTML.

## Editar os dados

| Campo | Uso |
| --- | --- |
| `transporte` | `rodagem_km` inclui ida, volta e deslocamentos locais. Gasolina usa distância ÷ consumo × preço do litro. `consumo_alternativo_km_l` oferece uma simulação. |
| `dias[].trechos[]` | `via` traz até três pontos intermediários no Maps. `pontos` lista paradas para abrir individualmente no Waze. Informe `nome`, `local` e, quando verificadas, `coordenadas` como `[latitude, longitude]`. Use `coordenadas` no próprio trecho para o destino. |
| `dias[].trechos[].previsao` | `km`, `saida` em `HH:MM`, `direcao_min`, `pausas_min` e `margem_min`. Registre `fonte`, `consultado_em` e `status`. |
| `custos[]` | `grupo` é `viagem` ou `compras`. As categorias de viagem são `pedagios`, `hospedagem`, `refeicoes`, `ingressos`, `estacionamento`, `travessia` e `outros`. Informe `valor` em reais, uma faixa `[mínimo, máximo]` ou `null`. Com `quantidade`, o valor é unitário. Sem ela, o valor é o total da linha. |
| `fontes[]` | Inclua `titulo`, `tipo`, `url`, `consultado_em` e `nota`. |

O HTML inclui os dados do JSON. Mantenha o roteiro real, cotações, datas e arquivos baixados em `local/`, ignorada pelo Git. Compartilhe o HTML preenchido pelo canal privado da família.

## Usar com Codex

Abra o Codex no repositório. Use `$pesquisar-viagem` para levantar fontes e `$atualizar-painel` para aplicar a pesquisa. Quando quiser delegar uma parte, peça ao Codex para usar o agente `pesquisador_viagem`. As convenções estão em [AGENTS.md](AGENTS.md). [Guia de AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md) · [Skills](https://learn.chatgpt.com/docs/build-skills) · [Subagentes](https://learn.chatgpt.com/docs/agent-configuration/subagents).
