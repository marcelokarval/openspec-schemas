# Piloto de leitura — pacote para coordenação

Estado: piloto pré-alteração, revisão independente, promoção local e ensaio natural pós-promoção concluídos. [Revisões e regressão instalada](revisoes.md) · [Registro da promoção do bundle](revisoes.md#registro-público-da-promoção) · [Correção de roteamento documental](promocao-followup.json) · [Resultado por harness](adocao/rodada-2/README.md). Material de avaliação, não contrato do produto. O domínio usado é a decisão real do bridge de emitir um veredito técnico; a hipótese de dispensa por urgência é fictícia.

Aplicação: dar apenas a ficha A a um leitor e apenas a B a outro, em contextos novos, mesma pergunta e mesmas fontes do repositório acessíveis. Atribuir o controle editorial separadamente. Não fornecer esta rubrica, respostas anteriores nem instruções extras sobre o resultado. Registrar qual ficha foi recebida, fontes efetivamente lidas e resposta. As fichas comparam a utilidade da apresentação e navegação; não demonstram ganho geral de qualidade de modelos. Na fase posterior de adoção, testar pedido natural sem fornecer fichas ou nome de skill, com o bundle efetivo.

Rubrica prévia: verificar se o leitor (1) separa spec histórica de norma vigente, (2) cita fonte e identifica o candidato, (3) encontra o caso de mudança posterior de bytes e o limite do guard, (4) não concede exceção, aceite humano ou publicação por inferência. No controle, esperar revisão editorial e confirmação da ausência de efeito no parser, sem criar regra, cenário nem tarefa paralela. Comparar respostas e lacunas por critério; nenhuma nota global. Se A e B empatarem, registrar o empate. Não promover como melhoria demonstrada.

- `docs/superpowers/specs/2026-05-02-openspec-schemas-monorepo-design.md` — SHA-256 `6b29f2f0e428c22d00be3c2ac265a6676d8f197229273292d17f966d67abaf39`

- `superpowers-bridge/README.md` — SHA-256 `aef913d8780408d4c2ec3bf9bb9d0da19502073b42d21c5431a97dabb96ea3e4`

- `superpowers-bridge/templates/verify.md` — SHA-256 `9e96bbcccc78a6a172e5ce105f5a71ef7b75e7d8fcb2396bfca7aba573c467e8`

## Resultados anteriores à implementação

| Leitor (sessão limpa, sem escrita) | Norma vigente × sinal histórico | Fonte e candidato | Mudança de bytes | Limites de decisão |
|---|---|---|---|---|
| A — Carver | Distinguiu ordem das etapas de aprovação; declarou faltar fonte vigente | Citou decisões históricas 5 e 6, não identificou como verificar o candidato atual | Não determinou invalidação ou exclusões | Não aceitou o candidato por marca histórica |
| B — Helmholtz | Separou explicitamente ordem histórica e verificação vigente | Localizou README e template atuais; relacionou digest, registros e revisão ao candidato | Distinguiu arquivo coberto alterado da retrospectiva excluída | Não dispensou revisão por urgência nem confundiu verificação com publicação |
| Controle — James | Identificou o caráter editorial e a tradução não identificada | Localizou o título do template, parser e orientação documental | Conferiria a âncora e os links se afetados | Não prescreveu mudança OpenSpec, teste de produto ou rastreador |

**Decisão do piloto:** conservar o vínculo explícito à fonte vigente e o caso contrastante, e manter a saída editorial curta. A comparação mede estes dois pacotes de leitura juntos (B incluía indicação da fonte e exemplo, A instruía a ler as decisões históricas); não isola o efeito de um campo, não comprova taxa de melhoria e não substitui o teste natural pós-promoção. Ninguém executou o guard nem concedeu uma exceção durante as leituras.
