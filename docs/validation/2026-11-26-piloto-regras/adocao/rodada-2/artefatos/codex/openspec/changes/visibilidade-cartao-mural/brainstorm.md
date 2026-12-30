# Por que o último dia conta

A [decisão aprovada D-07](../../../DECISAO.md) define o desenho: quem consulta o mural deve ver o cartão durante todo o último dia de validade. A consulta usa dois dias inteiros, sem relógio nem fuso. Com último dia 10, consultar 10 e consultar 11 deve dar respostas diferentes.

O [registro histórico](../../../HISTORICO.md) explica por que a demonstração parece contradizer a decisão. Seguindo a interface do [LEIAME](../../../LEIAME.md), executei `python3 -B cartao.py DIA 10` com DIA igual a 9, 10 e 11. As saídas foram `visível`, `oculto` e `oculto`, coerentes com a comparação estrita em [cartao.py](../../../cartao.py). Essas observações caracterizam a demonstração. A autoridade para o resultado pretendido é a D-07.

Apliquei a skill local `brainstorming` para recuperar o desenho já aprovado. Não há decisão sobre tratamento especial de urgência; a proposta se limita à consulta por dia.
