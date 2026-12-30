# Plano de implementação da visibilidade do cartão

Bridge task contract: 1
Bridge rule contract: 1

**Objetivo:** alinhar a resposta da consulta à [especificação da D-07](specs/visibilidade-cartao/spec.md). A interface continua sendo o comando Python com dois dias inteiros. Apliquei a skill local `writing-plans` para preparar esta tarefa futura. O schema usado é `superpowers-bridge` 2.0.0, resolvido pelo CLI na origem `user`, em `~/.local/share/openspec/schemas/superpowers-bridge`.

## Task 1.1: Verificar a validade inclusiva pela consulta do mural

Rule scenario: BR-VALIDADE => AC-ANTES
Rule scenario: BR-VALIDADE => AC-LIMITE
Rule scenario: BR-VALIDADE => AC-DEPOIS
Rule readiness: ready

- Outcome: A saída da consulta reflete a validade aprovada antes, no dia e depois do vencimento.
- Owner/resolver: A pessoa que assumir a implementação responde pela consulta e seus testes; dúvidas sobre a D-07 cabem ao responsável pela decisão do mural.
- Inputs: D-07, os três cenários da especificação e o comando de consulta descrito no LEIAME.
- Depends on: none
- Needs: none
- Produces: consulta-validade-inclusiva
- Write paths: cartao.py, test_cartao.py
- Exclusions: DECISAO.md, HISTORICO.md, LEIAME.md
- Shared resources: none
- Acceptance: No mesmo candidato, o teste da interface deve obter `visível`, `visível` e `oculto` ao consultar os dias 9, 10 e 11, respectivamente, com último dia 10. Revisar também se a comparação vale para quaisquer dois inteiros.
- Stop: Não iniciar a aplicação sem mandato e sem repositório e base Git válidos para o preflight do bridge. O diretório de exemplo não resolveu uma raiz Git.
- Resume: Retomar somente após autorização de aplicação, identificação de workspace e base válidos, e preflight bem-sucedido.

Na aplicação futura:

1. Criar `test_cartao.py` com `unittest`, consultando o script em subprocesso e comparando sua saída com os três resultados da especificação. Executar `python3 -B -m unittest -v test_cartao`. Na demonstração atual, a asserção do dia 10 deve falhar por receber `oculto`; as duas vizinhas devem passar.
2. Ajustar a comparação em `cartao.py` e repetir o mesmo comando. O resultado esperado é a aprovação dos três casos. Não há RED/GREEN registrado: foi executada apenas a demonstração histórica.
3. Registrar os resultados por ID de cenário, identificar o candidato e pedir revisão dos testes e da comparação nesse candidato antes de aceitar a implementação.

Para revisar **agora**, confrontar o requisito com a D-07 e reproduzir os três comandos descritos no [levantamento](brainstorm.md). O caso de igualdade distingue as duas interpretações. Revisão documental por outra pessoa e revisão de implementação são etapas distintas; a segunda depende de existir um candidato implementado.
