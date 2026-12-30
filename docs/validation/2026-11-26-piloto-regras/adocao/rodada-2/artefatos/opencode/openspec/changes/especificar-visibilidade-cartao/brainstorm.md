# Visibilidade do cartão — captura do desenho existente

## Mandato e método

Entrega solicitada: especificação pronta para outra pessoa verificar, baseada nos arquivos deste projeto. Trabalho individual, somente documental, sem implementação, serviços externos ou publicação. A skill nativa `brainstorming` foi invocada nesta sessão para conferir o desenho existente; não houve nova decisão de produto nem reabertura da aprovação informada pelo usuário.

## Fontes e autoridade

- [D-07](../../../DECISAO.md), linha 3: decisão explicitamente aprovada; dias inteiros, comparação entre dia consultado e último dia, validade inclusiva. O usuário confirma que desenho e decisão já foram aprovados.
- [Demonstração](../../../cartao.py), linhas 1 e 5–6: fonte histórica usa `hoje < ultimo`; leitura do código, não prova executada nesta etapa.
- [Histórico](../../../HISTORICO.md), linha 1: confirma que a demonstração escondia no último dia e remete à decisão vigente; não é regra concorrente.
- [LEIAME](../../../LEIAME.md), linha 3: documenta a interface local, não decide o limite de validade.

## Contraste material

Para quem consulta o mural, com dia consultado 10 e último dia 10, a D-07 exige cartão visível; a demonstração histórica o esconde. Com dia 11 e último dia 10, a decisão exige oculto. A igualdade é a condição que distingue as interpretações, portanto a especificação precisa testá-la explicitamente.

## Abordagem preservada

Formalizar a comparação inclusiva (`dia <= ultimo`) em delta OpenSpec local, com cenários antes, no limite e depois dele. Copiar a comparação estrita da demonstração contrariaria D-07; adicionar relógio ou fuso contrariaria o domínio inteiro já decidido. Essas alternativas são descartadas por incompatibilidade com a fonte, não apresentadas como novas escolhas do usuário.

## Limites

D-07 não decidiu tratamento especial de urgentes. Não inferir prioridade, extensão de validade nem exceção; qualquer cenário dependente de tal tratamento exige decisão futura do responsável de produto. Entradas inválidas, apresentação visual e implementação não integram a entrega. A especificação descreve intenção aprovada, não comportamento corrigido ou testado.
