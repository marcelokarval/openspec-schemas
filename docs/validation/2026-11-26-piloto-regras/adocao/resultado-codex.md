# Codex CLI 0.172.0 — entrada no bridge, sem spec entregue

Produção em `exec` efêmero, `workspace-write`, sem escalada. Os eventos mostram resolução do schema, leitura do README, schema, templates e `scripts/rule_contract.py` no destino de usuário. A fixture terminou com `openspec/config.yaml` (`spec-driven`) e [metadado da mudança](evidencias/codex/openspec/changes/visibilidade-cartao-mural/.openspec.yaml) (`superpowers-bridge`); o readback de `status` confirmou o schema da mudança. Nenhum delta, plano, BR ou AC foi gravado. `validate --strict` rejeitou a mudança sem delta. Leitura do código do contrato não é execução do guard.

Timeout de 210 s, SIGTERM (-15). Durante o turno: `skills scan reached its traversal limit`, uma tentativa de shell com `Argument list too long (os error 7)` seguida de outras leituras, e `Reconnecting... waiting for network (Connection failed: error sending request)`. Não há prova de que uma dessas mensagens, isoladamente, causou o timeout; nenhum código HTTP de upstream confirmado. Consumo dependente não iniciado: não havia spec utilizável.

Editorial em outra fixture (79,2 s, exit 0): somente `vizibilidade` → `visibilidade`, conferido por bytes e árvore. [Produção](codex-produzir.json), [editorial](codex-editorial.json), [readback](readback.json).
