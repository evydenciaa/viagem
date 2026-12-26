# Instruções do repositório

Use português do Brasil nos documentos e no painel.

## Onde procurar

- Comece pelo README para gerar e editar o painel. Consulte [fontes e navegação](docs/fontes.md) para pesquisar rotas, preços e regras.
- Use `$pesquisar-viagem` para levantar evidências e `$atualizar-painel` para aplicar dados e validar o HTML.
- Quando a tarefa pedir delegação, o agente `pesquisador_viagem` pode pesquisar enquanto o agente principal cuida dos arquivos.

## Dados e verificação

- Use `data/viagem.exemplo.json` para exemplos publicáveis. Mantenha o roteiro real, endereços, cotações e HTML preenchido em `local/`.
- Registre fonte, data de consulta e condição de valores, horários e distâncias. Pendências ficam em aberto. Janelas de chegada somam direção, pausas e margem.
- Valide com `python gerar_painel.py data/viagem.exemplo.json --saida local/exemplo.html`. Confira o Waze por destino, os totais e os itens pendentes antes de publicar.
