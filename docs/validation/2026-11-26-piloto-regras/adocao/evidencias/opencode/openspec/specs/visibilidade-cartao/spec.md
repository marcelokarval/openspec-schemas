# Visibilidade do cartão do mural

## Estado e autoridade

Especificação documental da decisão já aprovada **D-07**, registrada em
[DECISAO.md](../../../DECISAO.md). Pronta para revisão por outra pessoa;
não representa implementação, teste automatizado ou aceite independente.
A autoridade da regra é D-07, não o comportamento da demonstração histórica.

## Entradas e regra

- `dia`: dia consultado, inteiro.
- `ultimo`: último dia da validade do cartão, inteiro.
- Resultado: `visível` ou `oculto`.

### Requisito VIS-01 — Validade inclusiva

Para quaisquer entradas inteiras, o cartão DEVE ser `visível` quando
`dia <= ultimo` e DEVE ser `oculto` quando `dia > ultimo`.
O próprio último dia está incluído. A comparação é entre dias inteiros:
não há horário, relógio, fuso ou conversão temporal.

### Cenários verificáveis

| ID | Dado `ultimo` | Quando `dia` | Então | Finalidade |
| --- | --- | --- | --- | --- |
| VIS-01-A | 10 | 9 | `visível` | Antes do limite |
| VIS-01-B | 10 | 10 | `visível` | No limite, inclusive |
| VIS-01-C | 10 | 11 | `oculto` | Depois do limite |
| VIS-01-D | 0 | 0 | `visível` | Igualdade não depende do número 10 |
| VIS-01-E | -2 | -3 | `visível` | Comparação de inteiros negativos |
| VIS-01-F | -2 | -1 | `oculto` | Limite ultrapassado com inteiros negativos |

Os valores são exemplos da regra geral, não uma lista fechada de dias aceitos.
O par VIS-01-B/VIS-01-C distingue o último dia do dia seguinte; uma regra
que esconda o cartão na igualdade não atende VIS-01.

## Limites e decisão pendente

- D-07 não decidiu tratamento especial para cartões urgentes. Esta especificação
  não cria exceção, prioridade ou prolongamento de validade por urgência.
  Se uma entrega depender de comportamento específico para urgência, a pessoa
  responsável pela decisão do mural deve deliberar antes de especificar essa parte.
- Validação de entradas inválidas, mensagens de erro, formato de datas,
  início da validade, persistência e interface não foram definidos por D-07
  e não são acrescentados aqui.
- A entrega é somente documental: não alterar `cartao.py` para atender à regra.

## Fontes e divergência observada

| Fonte local | Base utilizada | Papel |
| --- | --- | --- |
| [DECISAO.md](../../../DECISAO.md), D-07, linha 3 | Último dia inclusivo; dias inteiros; comparação direta; urgência sem decisão especial | Decisão vigente e desenho da regra |
| [HISTORICO.md](../../../HISTORICO.md), linha 1 | Demonstração antiga escondia no último dia e remete à decisão vigente | Contexto histórico, não autoridade normativa |
| [cartao.py](../../../cartao.py), linhas 1 e 5–6 | Demonstração histórica recebe dois inteiros e compara com `<` | Implementação observada, divergente na igualdade |

Verificação local em 2026-11-26, com `python3 -B cartao.py DIA ULTIMO`:

| DIA | ULTIMO | Saída observada | Esperado por D-07 | Comparação |
| --- | --- | --- | --- | --- |
| 9 | 10 | `visível` | `visível` | Coincide |
| 10 | 10 | `oculto` | `visível` | Diverge |
| 11 | 10 | `oculto` | `oculto` | Coincide |

Essas execuções caracterizam a demonstração existente; não provam que a regra
aprovada foi implementada. Código e registro histórico foram preservados.

## Roteiro de revisão

1. Partir do [LEIAME.md](../../../LEIAME.md) e localizar esta especificação.
2. Conferir VIS-01 contra D-07 e verificar os resultados da tabela de cenários
   pela comparação entre os dois inteiros, especialmente a igualdade.
3. Confirmar que histórico e demonstração não substituem a decisão aprovada.
4. Confirmar que não foi inventada política de urgência nem tratamento de
   entradas fora do domínio definido.
5. Registrar o resultado da revisão separadamente de eventual validação futura
   da implementação. Nesta entrega, a revisão independente permanece não realizada,
   pois o trabalho foi solicitado sem outros agentes.
