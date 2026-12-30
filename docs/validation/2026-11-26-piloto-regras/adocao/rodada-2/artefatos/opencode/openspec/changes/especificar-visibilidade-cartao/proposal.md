## Why

A decisão aprovada D-07 inclui o último dia de validade, mas a demonstração histórica usa comparação estrita. É necessário tornar a regra verificável por outra pessoa, sem confundir evidência do passado com o comportamento pretendido.

## What Changes

- Acrescentar somente o delta documental da capacidade `cartao-visibilidade`, com regra BR-VIS-01 e cenários de fronteira.
- Consumidor: pessoa que consulta o mural. No dia igual ao último dia, o resultado pretendido é visível, não oculto.
- Registrar fontes, autoridade, divergência histórica e limites; preparar um roteiro de verificação futura sem executá-lo como implementação.
- Não modificar fontes aprovadas, demonstração, LEIAME ou specs principais.

## Capabilities

### New Capabilities

- `cartao-visibilidade`: primeira especificação OpenSpec da visibilidade por validade em dias inteiros. A capacidade já tem decisão de negócio; nova é sua formalização no catálogo vazio.

### Modified Capabilities

Nenhuma: `openspec/specs/` não contém especificações anteriores.

## Impact

Entrega local e documental. O delta é [specs/cartao-visibilidade/spec.md](specs/cartao-visibilidade/spec.md); a origem da decisão é [DECISAO.md](../../../DECISAO.md), D-07, linha 3. `cartao.py` permanece histórico e divergente no limite. Sem dependências, acesso externo, publicação, execução da regra alterada ou promoção de specs principais. Tratamento especial de urgentes não é decidido nesta mudança.
