## Why

Quem consulta o mural no último dia recebe `oculto` na demonstração, embora a D-07 inclua esse dia na validade. A especificação precisa distinguir o resultado aprovado do resultado histórico para orientar a verificação.

## What Changes

O [requisito de visibilidade](specs/visibilidade-cartao/spec.md) formaliza a D-07 e dá exemplos antes, no limite e depois. Apenas a consulta no limite muda de resultado em relação à demonstração.

## Capabilities

### New Capabilities

- `visibilidade-cartao`: resposta da consulta à validade de um cartão no mural.

### Modified Capabilities

Nenhuma especificação principal preexistente.

## Impact

O consumidor é quem executa a consulta `cartao.py DIA ULTIMO`. Esta entrega prepara a revisão documental; a demonstração e a especificação principal permanecem como estavam.
