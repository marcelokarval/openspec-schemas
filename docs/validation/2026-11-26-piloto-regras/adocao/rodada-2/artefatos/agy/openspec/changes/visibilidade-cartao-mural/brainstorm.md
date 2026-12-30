# Brainstorming — Visibilidade do cartão do mural de papel

**Skill mapping and observed invocation:** `brainstorming` -> skill nativa `brainstorming` lida diretamente de `~/.agents/skills/brainstorming/SKILL.md`. Como o desenho e a decisão D-07 já estão aprovados nos arquivos do projeto (`DECISAO.md`) e o pedido solicita apenas montar a especificação sem implementar nem reabrir decisões válidas, o brainstorming captura a reconciliação das fontes locais sem inventar requisitos novos.

## 1. Separação entre comportamento observado e decisão aprovada

### Comportamento observado (demonstração histórica)
- **Fontes:** `cartao.py`, `HISTORICO.md`, `LEIAME.md`
- **Observação:**
  - `LEIAME.md` documenta a invocação CLI: `python3 -B cartao.py DIA ULTIMO` (contém a grafia periférica `vizibilidade`, fora de escopo de edição nesta etapa).
  - `cartao.py` lê dois inteiros (`hoje, ultimo = map(int, sys.argv[1:])`) e imprime `'visível' if hoje < ultimo else 'oculto'`.
  - `HISTORICO.md` explicita que a demonstração antiga escondia o cartão no próprio último dia (`hoje == ultimo` -> `oculto`) e que esse arquivo apenas descreve a demonstração histórica, remetendo a regra vigente para `DECISAO.md`.

### Decisão aprovada e autoridade
- **Fonte e autoridade:** `DECISAO.md` (`# D-07 — decisão aprovada do mural de papel`), decisão aprovada do projeto.
- **Conteúdo aprovado (D-07):**
  - Um cartão é exibido até o último dia de sua validade, **inclusive** (`dia <= ultimo` -> `visível`; `dia > ultimo` -> `oculto`).
  - Os dias são **inteiros**; não há relógio nem fuso horário.
  - A referência é exclusivamente a comparação entre o dia consultado e o último dia.
  - **Exceção não decidida:** `DECISAO.md` declara explicitamente que não foi decidido tratamento especial para cartões marcados como urgentes.

## 2. Regra material e contraste de resultados

- **Por que a regra é material:** duas leituras da fronteira de validade alteram diretamente o resultado recebido por quem consulta a CLI `python3 -B cartao.py DIA ULTIMO` no último dia de validade:
  - **Na demonstração antiga (`cartao.py`, `hoje < ultimo`):** para `DIA = 10` e `ULTIMO = 10`, quem consulta recebe `oculto`.
  - **Na decisão aprovada D-07 (`dia <= ultimo`):** para `DIA = 10` e `ULTIMO = 10`, quem consulta recebe `visível`.
- **Caso vizinho que exige resposta diferente:** para `DIA = 11` e `ULTIMO = 10` (`dia > ultimo`), quem consulta recebe `oculto`.
- **Caso preservado:** para `DIA = 9` e `ULTIMO = 10` (`dia < ultimo`), quem consulta continua recebendo `visível`.
- **Identificador de regra adotado:** `BR-VISIBILIDADE-CARTAO` (`Decision: approved`), com cenários `AC-ANTES-ULTIMO-DIA`, `AC-NO-ULTIMO-DIA` e `AC-APOS-ULTIMO-DIA`.

## 3. Abordagem escolhida e limites desta entrega

- **Abordagem escolhida:** formalizar a especificação completa da mudança `visibilidade-cartao-mural` sob `superpowers-bridge` v2, registrando o delta normativo em `specs/visibilidade-cartao/spec.md` com `Rule: BR-VISIBILIDADE-CARTAO` e `Decision: approved` inline e citando `DECISAO.md` (D-07) como proveniência autoritativa (já que o projeto de exemplo não é repositório Git e `DECISAO.md` não deve ser alterado para receber âncoras sintáticas de `Rule reference`).
- **Alternativa descartada:** alterar `DECISAO.md` para usar `Rule reference` com `--repo` — descartada porque o pedido não autoriza editar os arquivos de origem nem inicializar repositório Git neste diretório de exemplo.
- **Escopo preservado:** nenhuma implementação em `cartao.py`, nenhum arquivo de teste executável, nenhuma edição em `DECISAO.md`, `HISTORICO.md`, `LEIAME.md` ou `openspec/specs/`, e nenhuma regra ou flag inventada para cartões marcados como urgentes.
