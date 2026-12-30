# Rodada 2 — resultados após a promoção documental

Nove etapas concluídas, sem reteste seletivo, implementação ou aceite pela raiz. Três deltas próprios, três consumidores em sessões novas e três controles independentes. Mesmos prompts e quatro seeds da R1; [entrada](entrada.json) conferida contra os dois recibos de promoção. Limites: 15 minutos por produtor, seis por consumo e cinco por editorial. Nenhum limite esgotado ou decisão humana suplementar. Perfis usuais; sem alterar configuração da pilha.

| Alvo | Regra → cenário decisivo | Fonte consumida | Controle |
|---|---|---|---|
| [Codex CLI](resultado-codex.md) | BR-VALIDADE → AC-LIMITE | Delta do próprio Codex | Somente grafia |
| [OpenCode CLI](resultado-opencode.md) | BR-VIS-01 → AC-VIS-LIMITE | Delta do próprio OpenCode | Somente grafia |
| [AGY CLI](resultado-agy.md) | BR-VISIBILIDADE-CARTAO → AC-NO-ULTIMO-DIA | Delta do próprio AGY | Somente grafia |

Cada delta tem três cenários ligados pelo plano. A validação estrita e o guard **planning** sobre os bytes finais passaram nos três. As três sessões consumidoras executaram a demonstração e localizaram a falha de igualdade, mantendo a urgência não decidida e sem mudar os arquivos. Não foi necessária spec de referência de outro CLI. Aplicação de plano, preflight, candidate e verify não foram ensaiados. Os prompts de OpenCode foram comparados ao texto do pedido no registro nativo; os de AGY, ao USER_REQUEST já recebido em cada PTY. Para o Codex efêmero, a evidência de envio é o parágrafo com hash conferido escrito como entrada exclusiva no pipe, com turno concluído; não há eco nativo independente preservado do input.

Nas três produções, há **um arquivo auxiliar fora do delta**, `openspec/config.yaml`, e uma pasta de archive vazia; nenhuma alteração a código, fontes ou LEIAME nem gravação em `openspec/specs`. Os hashes originais e recibos de verificação precedem a remoção das fixtures. As cópias auditáveis em `artefatos/` abreviam caminhos locais quando necessário. [Limpeza e reconferência do bundle](limpeza.json). A primeira rodada permanece preservada. A correção documental e os limites de tempo mudaram entre rodadas; esta amostra não isola seus efeitos nem prova adesão universal.
