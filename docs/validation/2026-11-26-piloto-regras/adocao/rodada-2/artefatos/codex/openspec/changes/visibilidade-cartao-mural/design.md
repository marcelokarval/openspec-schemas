## Context

A [interface da consulta](../../../LEIAME.md) recebe primeiro o dia consultado, depois o último dia de validade. O [levantamento](brainstorm.md) registra os resultados da demonstração para três dias consecutivos.

## Goals / Non-Goals

Especificar a resposta de visibilidade para dois dias inteiros. Relógio, calendário, fuso horário e mudança da interface não fazem parte do desenho.

## Decisions

A [D-07](../../../DECISAO.md) aprovou a comparação inclusiva. A fronteira é ultrapassada quando o dia consultado é maior que o último dia. Uma comparação estrita para exibir o cartão o esconde um dia antes. O [requisito e seus cenários](specs/visibilidade-cartao/spec.md) expressam essa diferença para o leitor do mural.

## Risks / Trade-offs

Verificar apenas a véspera e o dia seguinte deixaria passar a demonstração antiga. Manter o vencimento fixo nos três casos isola o efeito do dia consultado.

## Migration Plan

Não há migração de dados. A tarefa futura 1.1 prevê comparar a saída da mesma interface com os três cenários. Nesta entrega, somente a especificação fica disponível para revisão.

## Open Questions

O tratamento especial de cartões urgentes não foi decidido. Só uma decisão posterior do responsável pela D-07 pode especificá-lo; a lacuna afeta apenas uma eventual extensão para urgência e não impede verificar a regra por dia.
