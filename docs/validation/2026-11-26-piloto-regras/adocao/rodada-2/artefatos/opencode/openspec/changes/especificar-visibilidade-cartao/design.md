## Context

O usuário pediu formalização do desenho já aprovado, para verificação por outra pessoa. [brainstorm.md](brainstorm.md) registra levantamento e proveniência. Há root OpenSpec local, sem specs ou mudanças anteriores. O bundle efetivo é `superpowers-bridge` v2, resolvido pelo CLI em `~/.local/share/openspec/schemas/superpowers-bridge`; foram lidos README, schema e instruções dos artefatos.

## Goals / Non-Goals

**Goals:** especificar sem ambiguidade as três relações entre dois dias inteiros e permitir revisão rastreável do caso de igualdade.

**Non-Goals:** implementar, corrigir a demonstração, criar testes de produto nesta sessão, adotar serviços, publicar, sincronizar specs principais ou aprovar novas regras de negócio.

## Decisions

### D1 — Preservar D-07

Autoridade: decisão aprovada em [DECISAO.md](../../../DECISAO.md), linha 3, confirmada pelo pedido do usuário. O requisito normativo da mudança está em [spec.md](specs/cartao-visibilidade/spec.md), BR-VIS-01. Comparar `dia <= ultimo` para visibilidade e `dia > ultimo` para ocultação; não usar relógio, fuso ou limite inicial não decidido.

### D2 — Não transformar caracterização em aceite

`cartao.py:6` usa `<`; `HISTORICO.md:1` descreve essa demonstração e identifica D-07 como vigente. A comparação estrita foi rejeitada como especificação, pois esconde no próprio último dia. A leitura do código é evidência estática, não execução nem prova de conformidade. O roteiro futuro deve confrontar a saída com a decisão, e não atualizar expectativas para copiar a demonstração.

### D3 — Manter o delta isolado

Escrever somente nesta mudança; a spec principal continua não promovida e a demonstração permanece intacta. Separar planejamento pronto de implementação autorizada, testes executados e revisão independente.

## Risks / Trade-offs

- Confundir código histórico com regra vigente → cenários explícitos de igualdade e dia seguinte, com fontes separadas.
- Validar só exemplos sem cobrir a regra → requisito universal sobre inteiros e casos antes/no limite/depois; translação dos dias não muda a comparação.
- Atribuir revisão independente a trabalho individual → esta sessão apenas prepara o pacote; revisão por outra pessoa continua pendente.

## Migration Plan

Não aplicável nesta entrega: não há implementação, migração ou deploy. Uma aplicação futura requer novo mandato, workspace/base apropriados, TDD e gates do bundle. Não inicializar Git neste exemplo para simular esses gates.

## Open Questions

G-URG — D-07 não decidiu tratamento especial para cartões urgentes. Responsável pela resolução: proprietário/responsável de produto que aprova as decisões do mural. Consumidores afetados: somente propostas de exceção por urgência; não há tarefa para implementá-las. Retomada dessa extensão exige decisão explícita com resultados antes/no limite/depois. Não bloqueia a especificação da validade já aprovada, nem autoriza afirmar que urgência altera ou não altera a validade.

G-PROVA — Conformidade funcional e revisão por outra pessoa não foram realizadas. Os futuros responsáveis por execução e revisão devem produzir evidências se houver mandato de implementação. A tarefa 1.1 do plano é futura; não há autorização de execução neste pedido.

## Proveniência e roteiro para o verificador

Fontes locais: D-07 em [DECISAO.md](../../../DECISAO.md), linha 3 (autoridade normativa); [cartao.py](../../../cartao.py), linhas 1 e 5–6 (demonstração histórica, leitura estática); [HISTORICO.md](../../../HISTORICO.md), linha 1 (história, não regra vigente); [LEIAME.md](../../../LEIAME.md), linha 3 (interface CLI, não decisão de validade). A aprovação preexistente foi confirmada pelo usuário; esta formalização ainda será verificada por outra pessoa.

1. Confrontar BR-VIS-01 com D-07 e conferir os três pares: `(9,10) → visível`, `(10,10) → visível`, `(11,10) → oculto`.
2. Conferir AC-VIS-LIMITE versus AC-VIS-DEPOIS: avançar do último dia para o seguinte muda a resposta. Uma implementação com `<` falha na igualdade mesmo que passe nos demais casos. Duas interpretações incompatíveis desse limite não podem satisfazer os mesmos cenários.
3. Distinguir teste da política e caracterização histórica. Se o verificador executar `python3 -B cartao.py 10 10`, a leitura atual prevê `oculto`; isso é divergência histórica, não motivo para trocar a expectativa normativa. Nenhuma execução funcional foi feita nesta entrega.
4. Os números são exemplos, não datas especiais. Verificar também `ultimo=0`, `dia=-1,0,1`: resultados visível, visível e oculto. O domínio é de inteiros; não restringir a dias positivos, acrescentar limite inicial ou introduzir relógio/fuso por inferência.
5. Registrar separadamente revisão documental, execução e conformidade funcional. Esta entrega não corrigiu código, não executou testes de produto nem concluiu review independente. O roteiro de aplicação em plan.md é futuro e a tarefa 1.1 continua aberta.

Urgência remete a G-URG, sem cenário de exceção aprovado: não inferir que prolonga validade ou mantém cartão sempre visível. Parsing, entradas não inteiras, parâmetros ausentes, UI e ordenação também estão fora do contrato. Essas lacunas não impedem conferir os três cenários da validade já aprovada.

Na validação documental estrita inicial, o CLI alertou que seções auxiliares do delta não seriam preservadas por archive e que o requisito estava longo. A prevenção persistida nesta própria fonte foi concentrar proveniência e roteiro neste design e manter a spec com requisito conciso e cenários. Não houve archive ou promoção da spec; a revalidação é registrada na entrega.
