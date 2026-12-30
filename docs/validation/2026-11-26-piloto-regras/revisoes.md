# Revisões da integração

## Rodada 1 — ADJUST, antes da promoção

Candidato `664b862cd3bf8dcba4bc10a586c6411e5af6ca84be80fec37f5bfbcf08c755b0` (22 caminhos de fonte, testes e patch global, congelados por conteúdo e modo). A base registrada antes dos trabalhos contém 17 arquivos de bundle, incluindo a implementação de DAG que já estava presente. Suíte do candidato executada pela coordenação: 97 testes em sandbox, 0 falhas; não substitui a revisão.

O revisor independente Sartre reproduziu três divergências: um cenário histórico em `REMOVED` podia atender uma tarefa material; o guard legado avulso podia exigir o módulo novo diante de prosa comum contendo rule e scenario; e um link auxiliar de arquivo não lido podia impedir a verificação de um plano legado. Nenhuma promoção nessa rodada. Os três casos foram devolvidos a Meitner, responsável pelo guard. A escrita do patch global e dos templates encerrou antes da revisão. Adoção real é prova posterior, separada da revisão de fonte.

## Rodada 2 — ADJUST, antes da promoção

Candidato `37a825e6539009a9cea7031f7cd521785ea6ea252bfeef3d2bb080b11a87510c`. A revisão independente de Anscombe confirmou os três casos anteriores e oito testes focados. Uma variante da mesma obrigação ainda falhava: referência a regra somente em `REMOVED` numa fonte externa podia passar. O executor recebeu o caso para corrigir a distinção entre seção histórica e definição externa vigente. Não houve promoção nesta rodada.

## Rodada 3 — PASS de fonte

O revisor independente Einstein conferiu os bytes e modos dos 22 caminhos do candidato `9b5cd53e1da589330649a2e5cb932a7c87bdb7401dbb229d605800786996ec0b`. Validou as rejeições nas quatro fases para definição ou cenário apenas histórico em documento externo, inclusive `RENAMED`, e os controles positivos para norma externa comum, documento misto e delta vigente. O executor reportou 102 testes verdes em bwrap. O [registro público da promoção](#registro-público-da-promoção) descreve o vínculo com o recibo dos arquivos efetivos. A [prova do CLI](prova-cli.json) confere as instruções de specs, plano e verificação entregues pelo bundle efetivo; não mede comportamento de LLM.

## Regressão sobre o bundle instalado

Montado o próprio diretório de usuário como somente leitura no bwrap, sem copiar/instalar outro bundle. A primeira execução isolou apenas `tests/` e o bundle: três testes de CI não puderam ler `.github/workflows/version-check.yml`. Com a mesma fonte de testes e `.github/` montado somente leitura, a suíte inteira passou: **102 testes, 0 falhas, 112,318 s**. Nenhuma edição de produto entre as execuções. Fonte e destino com 18 arquivos iguais em bytes e modo; removido o cache compilado do guard anterior após identificação e checagem de uso. Nenhum backup criado.

## Correção de roteamento depois da primeira rodada de uso

O OpenCode selecionou documentação de projeto e escreveu diretamente uma spec principal; a leitura consumidora encontrou a divergência correta, mas a produção não cumpriu o fluxo aprovado. O controle editorial foi correto. No mesmo ponto de entrada lido, `project-documentation/SKILL.md`, acrescentou-se o encaminhamento para uma mudança existente ou `openspec-propose` antes de escrever a spec comportamental. A revisão independente de Ramanujan aprovou o patch `30d8849cac0fd16c6699b79bc15c3c2670557e73e4499497e44d5203ecc9109a`. O [recibo da correção](promocao-followup.json) sucede somente a identidade da skill documental; os 18 arquivos do bundle não mudaram. Não se reescreveu o resultado da primeira rodada.

## Registro público da promoção

O recibo original `promocao.json` fica no checkout do operador: contém caminhos
absolutos da máquina e não deve ser publicado nem reescrito. Seu SHA-256 consta
da [releitura do ensaio](adocao/readback.json). O recibo registrou OpenSpec
2.0.0, resolução do bundle pelo usuário, sem sobreposição ou instalação
paralela, e validação do schema sem erros. Estes são resultados históricos,
não uma confirmação da instalação atual. Uma clonagem pública contém esta
nota e as evidências sanitizadas do piloto, não os bytes do recibo original.
