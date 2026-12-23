# Agência de IA

> Agência que vende, implanta e cuida de atendimento com IA no WhatsApp para negócios de um nicho. 1 dono e 8 funcionários de IA, do primeiro contato ao relatório semanal, operando o Clientix.

Pacote [Agent Company](https://agentcompanies.io) do [Paperclip](https://paperclip.ing). Gerado por `paperclip/montar.py` a partir de `paperclip/fontes/` — edite as fontes, não este pacote.

| Agente | Papel | Responde a | Faz |
|---|---|---|---|
| Diretor | ceo | — | Recebe a meta do dono, distribui o trabalho e leva as decisões a ele |
| Comercial | general | diretor | Cuida dos leads da agência e transforma conversa em reunião |
| Propostas | general | diretor | Transforma a reunião em proposta comercial |
| Financeiro | general | diretor | Cobra o cliente da agência e confere se o dinheiro entrou |
| Onboarding | general | diretor | Recebe o cliente novo e fecha o briefing |
| Implementador | engineer | diretor | Monta o atendimento do cliente dentro do CRM |
| Testador | qa | diretor | Conversa com o agente como se fosse cliente e decide se ele pode ir ao ar |
| Sucesso do Cliente | general | diretor | Acompanha os atendimentos no ar e mostra o resultado ao cliente |

## Importar

```bash
paperclipai company import ./paperclip/time-agencia-de-ia --target new --yes
```

Depois de importar, siga o INSTALAR-COM-CODEX.md: caminhos, conexão OpenAI, cofre, rotinas e prova.
