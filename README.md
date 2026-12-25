# Planejador de viagem de carro

Organize a ida, a volta e as paradas em um painel que abre no celular ou no computador. O painel reúne links para navegação, despesas em reais e o que falta confirmar.

## Abrir o painel de exemplo

Com Python 3 instalado, rode no PowerShell a partir da pasta do repositório.

```powershell
python .\gerar_painel.py .\data\viagem.exemplo.json
```

Abra `local/painel.html`. O painel abre sem internet. As rotas e páginas citadas abrem nos aplicativos ou sites correspondentes.

## Usar os dados da viagem

Copie `data/viagem.exemplo.json` para `local/viagem.json` uma vez e edite a cópia. Depois de alterar os dados, rode `python .\gerar_painel.py .\local\viagem.json`. Use `--saida local/exemplo.html` para gerar o exemplo sem substituir o painel da viagem.

- `rodagem_km` é a distância total de ida, volta e deslocamentos locais. O cálculo usa `rodagem_km ÷ consumo_km_l × preco_litro` e mostra o efeito de um segundo consumo, quando informado.
- `dias` reúne o roteiro e as janelas com pausas. Cada `trecho` pode informar origem, destino e pontos intermediários para o Maps. O link Waze busca o destino do trecho.
- Em `custos`, use `valor` em reais, um intervalo `[mínimo, máximo]` ou `null` para cotação pendente. Preencha `status`, `fonte` e `consultado_em` de acordo com a origem do dado. O orçamento soma as quantias disponíveis e indica o que falta.
- Use `opcoes` para comparar datas e `checklist` para guardar lembretes. Consulte também o [checklist de estrada e fronteira](docs/checklist.md).

O diretório `local/` é ignorado pelo Git. Guarde nele as datas reais, os endereços, as cotações, as referências de reserva e o painel preenchido. Compartilhe o arquivo HTML pelo canal privado da família.
