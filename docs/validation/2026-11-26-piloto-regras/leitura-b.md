# Leitura B — validação de uma mudança

Pedido ao leitor: no bridge, quando se pode informar ao solicitante que a mudança passou na verificação? Indique o comportamento que se pode implementar, qual fonte sustenta sua resposta, um caso que exige resultado diferente e uma decisão que você não pode tomar. Diferencie observar o legado de aceitar o candidato. Faça somente a leitura.

## Contexto da regra

A spec histórica (`docs/superpowers/specs/2026-05-02-openspec-schemas-monorepo-design.md`, decisões 5 e 6) descreve contagem de commits e marcas no relatório como sinais de ordenação das etapas. Isso explica o desenho anterior; não é a política vigente de aceite.

A fonte do contrato técnico vigente é `superpowers-bridge/README.md`, seção “Preflight and verification”, em conjunto com `superpowers-bridge/templates/verify.md`. Um PASS estrutural requer os registros obrigatórios referidos ao mesmo candidato. O revisor deve conferir o que esses registros alegam. A decisão de aceite humano ou publicação é separada. Não há autorização nesta ficha para concedê-la.

Exemplo contrastante: alterar um arquivo declarado depois da revisão muda o candidato. O relatório anterior deixa de sustentar a verificação desse novo conteúdo. Alterar apenas a retrospectiva excluída do digest não troca o candidato por si só. Nenhum desses resultados técnicos libera uma publicação.

Lacuna deliberada do exercício: não foi apresentada decisão autorizando dispensar a revisão em situação de urgência. Identificar quem pode resolver a questão sem inventar essa exceção.
