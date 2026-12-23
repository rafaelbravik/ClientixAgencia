# Compatibilidade do kit com Codex, Paperclip e Clientix

## Cópia adaptada no projeto

A cópia de trabalho está em `kit-agencia-de-ia-codex/`. O arquivo original `kit-agencia-de-ia.zip` permanece como referência em Downloads; a cópia adaptada deve ser transferida para a VPS antes de importar a equipe.

| Parte | Estado nesta cópia |
|---|---|
| Oito agentes e instruções | Adaptados para operar como agentes Paperclip com Codex CLI. |
| `paperclip/montar.py` | Gera `codex_local` e configura a sandbox; não inclui flags específicas do Claude. |
| `paperclip/equipe.py aplicar` | Confere o Codex CLI, configura `runner: legacy`, mantém a sandbox e salva endereço/paths no Paperclip. |
| `bin/crm.py` | Usa `CLIENTIX_URL` e `CLIENTIX_TOKEN_*`; aceita os nomes antigos `DESKCOMM_*` durante migração. |
| Login do Codex | Continua pendente na VPS: deve ser feito pelo fluxo de conexão do Paperclip, sem colocar chaves no repositório. |
| Tarefas e rotinas | Só ficam ativas depois de importação e ativação explícita no Paperclip. |

## Limite de permissões do Codex

O kit original usava `--allowedTools` do Claude para tentar restringir comandos. Essa flag não funciona com Codex. O adaptador Codex pode manter a sandbox de escrita do workspace, mas isso não cria uma lista de comandos inviolável. No modo ACP, o Paperclip permite rede durante a execução; segredos atribuídos ao agente podem chegar aos comandos executados por ele.

Assim, a aprovação que `bin/crm.py` e `bin/cobranca.py` verificam é uma regra do fluxo normal do agente, não uma barreira contra uma chamada direta feita por um comando. Para dados reais, configure tokens mínimos por organização e controle de saída de rede na VPS. Não entregue aos agentes credenciais globais do administrador da plataforma.

## Escopo dos agentes

O kit organiza operação comercial e implantação de atendentes de IA dentro do Clientix: funil, briefing, configuração do atendente, teste, acompanhamento, propostas e cobrança da agência. Não adiciona por si só funções de administrador da plataforma, criação de planos para revendedores nem recursos novos ao produto. Confirme capacidades no código e no painel antes de atribuir acesso ou anunciar uma função.

## CRM e atendente de WhatsApp

Os funcionários do Paperclip usam Codex. O `nichos/imobiliaria/agente.json` configura o atendente que responde aos clientes dentro do Clientix e ainda traz um provedor/modelo de exemplo separado. Não altere esse provedor para Codex sem validar o contrato e os modelos aceitos pela versão instalada do Clientix.

## O que ainda não foi feito

- O pacote não foi instalado nem autenticado em uma VPS.
- Nenhuma organização, conexão, token, provedor de cobrança ou rotina foi criado no Paperclip.
- Nenhum teste de execução foi feito contra a instalação local do Clientix. A prova deve acontecer primeiro com tenant e chaves de teste.
