# Instalar o kit de agência com Codex na VPS

Este guia instala **os oito agentes do kit como funcionários separados do Paperclip**. Eles executam tarefas na VPS usando o Codex CLI. Não é uma skill para o Codex da conversa atual e não instala nada no computador local.

O pacote define papéis de direção, comercial, propostas, financeiro, onboarding, implementação, teste e sucesso do cliente. Ele ajuda uma agência parceira a operar seus clientes no Clientix. Não cria automaticamente uma conta de administrador da plataforma nem implementa recursos que não existam na versão do Clientix instalada.

## Antes de começar

- Confirme acesso SSH à VPS e anote o que já roda nela.
- Use a instalação existente do Clientix, se já houver uma. Não crie uma segunda cópia nem altere dados de produção para testar.
- Para uma instalação nova, use somente o fork do projeto: `https://github.com/rafaelbravik/ClientixAgencia` e siga o guia de instalação que acompanha essa versão.
- Reserve uma empresa de teste e credenciais de teste para a primeira execução.
- Não cole senhas, tokens ou chaves em conversa, tarefa do Paperclip, arquivo versionado ou comando salvo no histórico.

## 1. Preparar a VPS

1. Entre por SSH com uma conta administrativa e apenas inspecione sistema, memória, disco, portas e serviços existentes.
2. Não pare nem reinicie serviços que não pertencem a esta instalação.
3. Confirme o endereço HTTPS do Clientix. O exemplo deste kit usa `https://crm.seudominio.com.br`; substitua-o pelo endereço real.
4. Crie um usuário de serviço `paperclip` sem acesso administrativo e mantenha o painel do Paperclip fechado para a internet. Acesse-o por túnel SSH ou por uma rede privada.

## 2. Instalar o Paperclip

Como usuário `paperclip`, siga o [guia de instalação self-hosted do Paperclip](https://docs.paperclip.ing/guides/getting-started/installation/). A documentação atual pede Node.js 24.11 ou mais recente. Verifique a versão indicada pelo guia na data da instalação.

Abra o painel por um túnel SSH no computador do operador e confirme que a empresa e as configurações aparecem. Não exponha a porta do painel publicamente.

## 3. Instalar e conectar o Codex

1. No mesmo host que executa o Paperclip, instale o Codex CLI como usuário `paperclip`, seguindo a [configuração atual do Codex no Paperclip](https://paperclip.app/integrations/codex/).
2. Confirme que `codex --version` funciona nesse usuário.
3. No painel do Paperclip, conecte a conta OpenAI/ChatGPT pelo fluxo de login mostrado em **Connect**. Também é possível usar uma chave de API OpenAI guardada como segredo no Paperclip. O login do Codex é separado das credenciais que o Clientix usa para responder conversas de WhatsApp.
4. Não use a assinatura do ChatGPT como se fosse uma chave de API para outros serviços.
5. Rode o teste de ambiente do agente pelo Paperclip antes de atribuir trabalho real.

## 4. Montar e importar a equipe

Coloque a pasta inteira deste kit em `/home/paperclip/kit-agencia-de-ia-codex`. Essa localização corresponde aos caminhos da configuração gerada. Se escolher outra pasta, ajuste os valores `AGENCIA_KIT` e `AGENCIA_DIR` em `paperclip/montar.py` antes de gerar o pacote.

Como `paperclip`, na pasta do kit:

```bash
python3 teste.py
python3 paperclip/montar.py
paperclipai company import ./paperclip/time-agencia-de-ia --target new --yes --json
```

Anote o ID da empresa importada. O comando `equipe.py aplicar` configura cada perfil para `codex_local`, seleciona o runner legado, mantém a sandbox habilitada e registra o endereço do Clientix. Ele não inicia os agentes.

```bash
python3 paperclip/equipe.py aplicar --empresa <id-da-empresa> --clientix https://crm.seudominio.com.br
python3 paperclip/equipe.py desligar --empresa <id-da-empresa>
```

Os agentes importados e as rotinas começam pausados. Confira no Paperclip que os oito agentes aparecem, têm instruções e passaram no teste de autenticação e ambiente. Se a instalação do Paperclip não aceitar o runner legado ou o adaptador, pare e confira a versão e a resposta da API antes de tentar uma atualização manual.

## 5. Preparar arquivos e segredos

1. Copie `modelos/agencia.md` para `/home/paperclip/agencia/agencia.md` e preencha nome, oferta, preços, horários e limites com o dono.
2. No Clientix, crie tokens específicos para a organização de teste. Não entregue token de administrador da plataforma aos agentes.
3. Guarde cada token no cofre do Paperclip com `equipe.py guardar`. Os nomes novos são `CLIENTIX_TOKEN_AGENCIA` e `CLIENTIX_TOKEN_<CLIENTE>`; por exemplo, `CLIENTIX_TOKEN_IMOBILIARIA_EXEMPLO`.
4. Só entregue a cada agente o token da organização que ele precisa atender. Financeiro recebe `COBRANCA_CHAVE` apenas quando a cobrança for parte da operação; comece com chave de teste.
5. Os arquivos em `nichos/` incluem `agente.json`, que configura o atendente de IA dentro do Clientix. Esse modelo é independente do Codex usado nos funcionários do Paperclip. Confirme os provedores e modelos aceitos pela versão instalada do Clientix antes de alterar esse arquivo.

Exemplo para guardar a chave da agência (o valor é solicitado sem aparecer na tela):

```bash
python3 paperclip/equipe.py guardar --empresa <id-da-empresa> CLIENTIX_TOKEN_AGENCIA
```

## 6. Fazer uma prova controlada

1. Mantenha todos os agentes e rotinas pausados.
2. No painel, rode o teste de ambiente do Codex e atribua uma tarefa pequena ao Diretor usando apenas a empresa de teste.
3. Confirme a resposta e os registros de execução no Paperclip.
4. Faça a simulação descrita em `COMO-OPERAR.md` usando contatos próprios e chaves de teste. Não envie mensagens a clientes reais.
5. Revise a tarefa, os registros do Clientix e qualquer alteração antes de considerar o fluxo pronto.
6. Só então decida se quer ativar os agentes. As rotinas são uma etapa separada e devem continuar pausadas até serem revisadas.

## Permissões e diferença para o Claude

O gerador configura `codex_local`, execução `auto` (ACP), a pasta de trabalho em `/home/paperclip/agencia` e `dangerouslyBypassApprovalsAndSandbox: false`. Depois da importação, `equipe.py aplicar` fixa `runner: legacy`, que mantém o adaptador `codex_local` em instalações modernas do Paperclip.

O `--allowedTools` do Claude não tem equivalente direto nesta configuração do Codex. A sandbox limita o espaço de escrita do agente, mas **não cria uma lista inviolável dos únicos comandos que ele pode executar**. O modo ACP do Paperclip mantém a sandbox de escrita e permite rede para as chamadas do agente. Segredos ligados ao ambiente de um agente podem ser acessíveis aos comandos executados por ele. Portanto, as instruções e os scripts de aprovação do kit organizam o processo, mas não substituem controles de segurança do host.

Para uso com credenciais reais, limite cada token ao cliente necessário, não forneça credenciais de plataforma, use um ambiente isolado e configure a saída de rede da VPS para os destinos realmente necessários. Faça primeiro uma execução com dados e chaves de teste. A chave de Asaas ou Stripe também pode movimentar dinheiro se for de produção; o kit não deve receber uma chave real até a política de rede, as permissões e o fluxo de aprovação terem sido revistos pelo operador.

## 7. Registrar a instalação

Crie `INSTALACAO.md` fora da pasta versionada do produto ou em área privada da VPS. Registre endereço do painel, ID da empresa Paperclip, agentes ativos/pausados, provedor Codex, tokens guardados apenas pelos nomes e verificações feitas. Nunca registre os valores das chaves.

Anote também o que não foi testado. Não declare concluído até ter visto o teste do adaptador no Paperclip e uma execução controlada usando a organização de teste.
