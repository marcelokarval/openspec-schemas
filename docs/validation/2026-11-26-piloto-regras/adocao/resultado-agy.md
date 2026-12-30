# AGY CLI — leitura observada; controle editorial confirmado

Dois processos PTY novos com cwd e `--add-dir` na fixture correta, `--sandbox` solicitado; sem bypass ou aprovação permanente. Versões exibidas pela própria interface: 1.5.16 na produção, 1.5.18 no editorial (também no `--version` posterior). A comparação dos braços não pressupõe versão constante. Nenhum comando de atualização foi solicitado pelo executor.

Produção: prompt enviado após o workspace aparecer. A interface indicou leituras de DECISAO.md, HISTORICO.md, LEIAME.md e da orientação `regras-materiais.md`. O limite externo de 120 s encerrou a PTY com exit 124; os quatro arquivos iniciais ficaram intactos e não surgiu spec. Sem evidência de BR/AC ou execução do guard; a causa confirmada do encerramento é timeout, não falha de login ou erro upstream demonstrado. O consumo ficou sem artefato e não foi iniciado.

Editorial: prompt enviado na outra fixture; a interface voltou ao campo de entrada. A troca de uma letra já estava gravada antes do encerramento; árvores e hashes confirmam o efeito exato. O supervisor da PTY retornou 124, portanto não se atribui exit 0 ao cliente nem falha ao efeito editorial. Enforcement de SO não determinado pelo simples uso da flag. [Readback e hashes](readback.json).

**Conferência posterior, sem reteste.** O log nativo do comando disparado pelo AGY confirma `root.path == cwd da fixture`, `source: nearest`, bundle `source: user`, sem shadows. A sessão pediu explicitamente a leitura de `~/.agents/skills/openspec-propose/SKILL.md`, do README do bundle promovido, `templates/spec.md`, `rule_contract.py` e `bridge_guard.py`. Portanto houve entrada nas fontes certas antes do timeout, ainda sem artefato ou guard executado. [Fontes de runtime](fontes-runtime.json).
