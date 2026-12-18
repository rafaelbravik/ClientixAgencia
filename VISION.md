# 🧭 Visão — Clientix Agência

> **O sistema operacional de vendas com agentes de IA, open source e integrado ao WhatsApp.**
> Este documento define o posicionamento da ClientixAgencia. O código é um fork do projeto upstream [melgarafael/DeskcommCRM](https://github.com/melgarafael/DeskcommCRM); mantemos essa origem explícita para preservar atribuição e acompanhar atualizações.

## A marca

**Clientix Agência** é a marca deste projeto. Ela organiza atendimento, qualificação, funil e pós-venda em uma operação única, com pessoas e agentes de IA trabalhando juntos.

## De onde viemos, para onde vamos

Esta base começou como um CRM operacional para **e-commerce brasileiro** — WhatsApp via WAHA, integração Nuvemshop e LGPD nativa. A comunidade do projeto de origem expandiu seu uso para **clínicas, infoprodutos, imobiliárias, agências e prestadores de serviço** — qualquer negócio que vende conversando.

Os pedidos dessa comunidade levaram o produto à identidade que a Clientix mantém: **agentes de IA cada vez mais capazes, integrados ao sistema via MCP e operando o CRM de verdade**. E-commerce continua sendo um caso de uso de primeira classe — mas é um vertical, não o limite do produto.

**A transição, em uma frase:** de CRM de e-commerce com IA para **sistema operacional de vendas com agentes de IA, para negócios que vendem pelo WhatsApp**.

## O que acreditamos sobre agentes de IA

1. **Agente que opera, não chatbot que enfeita.** Nosso agente lê contexto real (histórico, perfil, pedido), consulta a base de conhecimento do tenant (RAG por organização), responde, qualifica, move o lead no funil — e é **assignee de primeira classe** no sistema, com as mesmas regras de governança de um atendente humano.

2. **Agentes que se aprimoram.** O sistema é desenhado como um flywheel: conversas resolvidas viram conhecimento novo na base RAG; handoffs para o humano marcam onde o agente ainda não alcança; métricas e budget por tenant fecham o loop. Cada dia de operação pode tornar o agente melhor — com **gate humano** nas decisões que importam.

3. **MCP como sistema nervoso.** O CRM é exposto como ferramentas MCP — primeiro para os agentes internos, depois como contrato público. Um negócio deve poder conectar o agente que quiser e ele **opera o Clientix**: cria lead, responde cliente, agenda e consulta pedido. O CRM vira infraestrutura para agentes.

4. **Humano no comando.** Handoff auditado, escopo por papel (RBAC), fila com posição e budget de IA por organização. A autonomia do agente cresce na medida em que a governança prova que ele acerta.

## Os pilares do produto

| Pilar | O que significa na prática |
|---|---|
| **Agentes de IA nativos** | RAG por tenant, análise de sentimento, handoff IA→humano auditado, IA como assignee, budget por organização |
| **CRM automatizado pela IA** | O agente move leads, aplica tags e dispara automações QUANDO/SE/ENTÃO — o funil anda sozinho |
| **Ferramentas de apoio ao comercial** | Inbox em tempo real, kanban com fractional indexing, customer 360, métricas por atendente e roteamento automático |
| **WhatsApp-native** | WAHA multi-número, proteção contra banimento, mídia e detecção de STOP — o canal onde o Brasil vende |
| **Multi-nicho por design** | `vocabulary` configurável por pipeline — o mesmo core atende e-commerce, clínicas, imobiliárias, infoprodutos e serviços |
| **Self-hosted** | Seus dados na sua VPS, kit de instalação, `baseline.sql` auto-curativo e atualização por script |
| **Compliance nativo** | Multi-tenant com RLS testada em CI, LGPD by-design e trilha de auditoria append-only |

## Posicionamento

**Categoria de entrada:** alternativa **open source e self-hosted** às plataformas fechadas de atendimento e vendas por WhatsApp (Kommo, Octadesk, Intercom e Zendesk).

**Categoria própria:** **sistema operacional de vendas com agentes de IA** — *AI Sales OS*. O agente de IA é operador nativo e o código pode ser instalado e mantido pelo próprio cliente.

**Uma frase (pt-br):**
> Clientix Agência é um sistema operacional de vendas open source com agentes de IA e WhatsApp — self-hosted, multi-tenant e para negócios que vendem conversando.

**One-liner (en):**
> Open-source AI sales OS: a self-hosted CRM where AI agents natively operate sales and support over WhatsApp.

**Público:** negócios brasileiros e internacionais que vendem pelo WhatsApp — e-commerce, clínicas, imobiliárias, infoprodutos, agências e serviços — e a comunidade dev/self-hosted que instala para si ou para clientes.

## Modelo do projeto

- **Código aberto sob licença MIT.** A ClientixAgencia preserva a licença e a atribuição ao projeto upstream. Quem instala pode adaptar, hospedar para terceiros e comercializar seu próprio serviço, respeitando a licença.
- **Infraestrutura à escolha de quem instala.** O projeto é self-hosted; o caminho documentado pode ser executado em VPS compatível. Não há vínculo comercial declarado com um provedor específico.
- **A marca Clientix não limita o uso do software.** Instalações podem personalizar nome, cores e logo pela interface disponível no produto.

## Princípios de comunicação

1. **Keyword primeiro, jargão depois.** Em títulos públicos: "open source", "AI agents", "WhatsApp", "CRM" e "self-hosted" antes de nomes internos de subsistemas.
2. **Mostrar, não descrever.** Usar captura ou GIF do produto em materiais públicos quando houver uma imagem atualizada.
3. **Origem transparente.** O README e a página do fork devem indicar que este código deriva do projeto upstream e preserva os links necessários para atribuição e sincronização.
4. **E-commerce é exemplo, não definição.** Ao citar casos de uso, listar os verticais relevantes.
5. **Modelo claro.** Explicar em linguagem direta que o software é self-hosted, sob MIT, e não exige assinatura de licença.

## Norte de três anos

Ser uma opção reconhecida de CRM open source com agentes de IA e WhatsApp, com instalações self-hosted, um ecossistema de agentes conectados via MCP e um ciclo de melhoria que ajude cada operação a vender melhor.
