## Why

A demonstração histórica em `cartao.py` oculta o cartão no próprio último dia de validade (`hoje < ultimo`), contrariando a decisão aprovada D-07 em `DECISAO.md`, que determina exibição até o último dia, inclusive. Formalizar essa regra como especificação verificável antes da implementação elimina ambiguidade de fronteira e prepara a verificação independente sem alterar o comportamento do código nesta etapa.

## What Changes

**Visibilidade do cartão na consulta CLI (`cartao.py`)**
- From: Demonstração histórica (`cartao.py` + `HISTORICO.md`) retorna `oculto` quando o dia consultado é igual ao último dia de validade (`hoje < ultimo`).
- To: Regra aprovada D-07 (`DECISAO.md`, especificada na seção canônica `specs/visibilidade-cartao/spec.md`) retorna `visível` quando o dia consultado é menor ou igual ao último dia de validade (`dia <= ultimo`) e `oculto` quando é estritamente maior (`dia > ultimo`), usando dias inteiros sem relógio nem fuso.
- Reason: Alinhar a especificação do sistema à decisão vigente aprovada em `DECISAO.md` (D-07), separando o registro histórico da regra válida.
- Impact: Não altera código nesta etapa; impactará apenas a CLI `python3 -B cartao.py DIA ULTIMO` em implementação futura autorizada. Cartões marcados como urgentes não possuem tratamento especial decidido em D-07 e permanecem fora deste escopo.

## Capabilities

### New Capabilities
- `visibilidade-cartao`: Regra de visibilidade do cartão do mural de papel por comparação de dias inteiros entre o dia consultado e o último dia de validade (D-07).

### Modified Capabilities
Nenhuma capacidade existente alterada (`openspec/specs/` permanece sem promoção nesta etapa).

## Impact

- `cartao.py`: consumidor da regra na CLI `python3 -B cartao.py DIA ULTIMO` (não modificado nesta etapa de especificação).
- `DECISAO.md` e `HISTORICO.md`: fontes locais de autoridade e histórico preservadas intactas.
- `LEIAME.md`: documentação periférica de uso preservada intacta nesta etapa (observada grafia `vizibilidade` fora de escopo).
- `openspec/specs/`: permanece vazia nesta etapa; promoção/sincronização não autorizada aqui.
- Ambiente e integrações: diretório de exemplo sem repositório Git (`.git`) e sem serviços externos ou publicação.
