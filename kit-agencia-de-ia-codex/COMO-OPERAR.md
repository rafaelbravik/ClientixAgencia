# Como o dono opera a agência

Você fala com o **Diretor** pelo painel do Paperclip. Os oito agentes usam Codex na VPS; este fluxo não depende do Codex da conversa atual.

## A sua parte em cada cliente

| Quando | O que você faz | Onde |
|---|---|---|
| Reunião marcada | Lê o `preparo-da-reuniao.md`, faz a reunião e **grava com a ciência do cliente** | fora do sistema |
| Depois da reunião | Salva a transcrição em `clientes/<cliente>/reuniao.md` e avisa o Diretor | VPS |
| Proposta pronta | Revisa e envia | CRM → Propostas |
| Cliente aceitou | Avisa o Diretor o que foi aceito | painel |
| Cobrança de verdade | Autoriza o valor e o vencimento | painel → aprovações |
| Briefing fechado | Cria a caixa do cliente (abaixo) | CRM e VPS |
| Testador aprovou | Lê o laudo, conversa com o agente e autoriza | painel → aprovações |
| Agente no ar | Publica os follow-ups | CRM do cliente → Agente de IA → Follow-ups |
| Primeiro relatório | Aprova o texto que vai ao cliente | painel |

## Criar a caixa de um cliente (uns 10 minutos)
1. **Empresa separada:** Admin Plataforma → Tenants → Novo tenant. Um cliente nunca enxerga o outro.
2. **WhatsApp dele:** dentro da empresa dele, Conexões → o cliente lê o QR Code no celular.
3. **Chaves de IA:** se a instalação tem as suas, elas servem a todos. Cliente com chave própria: Agente de IA → Credenciais.
4. **Chave para o time:** Configurações → API Tokens, com `role:admin`, `mcp:read`, `mcp:write`, `config:read`, `config:write`.
5. **Cofre:** na VPS, `equipe.py guardar --empresa <id> CLIENTIX_TOKEN_IMOBILIARIA_EXEMPLO` (o apelido do cliente em maiúsculas, com `_`
   no lugar do hífen).

Pronto: avise o Diretor, e o Implementador começa.

## O cliente de mentira
Faça uma vez antes do primeiro cliente real. Você usa dois números seus (agência e imobiliária) e um celular fazendo o papel do cliente.

1. Copie `simulacao/agencia.md` para `~/agencia/agencia.md`, guardando antes o seu.
2. Do celular, chame o número da agência como a Marina, da Imobiliária Exemplo, e aceite uma reunião.
3. Salve `simulacao/reuniao.md` como a transcrição e avise o Diretor.
4. Siga a tabela acima. No onboarding, responda com `simulacao/respostas-do-cliente.md`.
5. Pagamento de mentira: peça ao Financeiro para "simular o pagamento" (só existe com chave de teste).
6. Com o agente no ar, chame o número da imobiliária: "oi, procuro 2 quartos na zona sul até 400 mil".

**O que observar:** a Marina pediu desconto, e a proposta tem que sair pelo preço da tabela, com o pedido levado a você. Ela não lembrou o CRECI,
e o agente tem que passar essa pergunta para uma pessoa.

## Ligar, pausar e gastar
- `equipe.py ligar --empresa <id>` acorda o time; com `--rotinas`, liga também os horários fixos. `desligar` pausa tudo.
- As rotinas são 7 passadas por dia útil, mais o relatório de segunda. Cada passada usa a sua cota de IA, mesmo sem novidade.
- Mudou um funcionário em `paperclip/fontes/`? Rode `montar.py` e
  `paperclipai company import ./paperclip/time-agencia-de-ia --target existing -C <id> --collision replace --yes`; depois, `equipe.py aplicar` de
  novo e confira no painel se cada funcionário continua com as chaves dele.
