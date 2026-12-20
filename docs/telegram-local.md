# Telegram no Clientix Agência

Em **Administração → Recursos opcionais**, ligue **Telegram · bot e conta por telefone**. O recurso usa a chave de módulo existente `canal_bot`. Em **Conexões → Telegram**, um administrador da empresa pode conectar um bot, contas por telefone ou ambos.

## Bot

Crie um bot próprio com o BotFather e cole o token na tela do CRM. Em localhost, use um bot sem webhook ativo e sem outro processo lendo a fila de atualizações. O receptor local usa `getUpdates`. Em HTTPS público, a conexão registra o webhook como antes. Para conferir, abra o bot por outra conta, toque em Iniciar, envie uma mensagem de texto e responda pelo Inbox.

## Conta por telefone

1. Obtenha as credenciais de um aplicativo em [my.telegram.org/apps](https://my.telegram.org/apps). Em **Administração → Configuração da instalação → Telegram por telefone**, grave o API ID e o API Hash. Essas credenciais são compartilhadas pelas empresas desta instalação.
2. Use uma conta dedicada a atendimento. As novas mensagens privadas poderão ser lidas pela equipe com acesso ao Inbox. O receptor ignora grupos, bots, mensagens próprias e a conta de serviço 777000. Não importa o histórico anterior.
3. Em **Conexões → Telegram**, informe o telefone com DDI, confirme o código recebido e, se solicitado, a senha de duas etapas. O desafio expira em cinco minutos. Se o Telegram exigir verificação adicional por e-mail, esse fluxo não está disponível.
4. Aguarde a indicação de conexão, envie uma mensagem de outra conta e confira a resposta no aplicativo. Para retirar o acesso, desconecte no CRM e encerre a sessão correspondente em **Telegram → Configurações → Dispositivos**.

## Execução

A instalação local usa o script `iniciar-deskcomm.sh` na pasta superior. Na execução manual, além do Next.js e dos serviços de banco e Redis, rode `node --import tsx --env-file=.env.local scripts/canais-locais.ts` na raiz do repositório. Se o worker de agentes deste código já estiver ativo, ele inclui o receptor. Use somente um receptor por instalação.

A identidade numérica do bot e a referência `user:<id>` da conta têm namespaces diferentes dentro do canal Telegram. O login temporário usa Redis e a sessão persistente é cifrada e vinculada à empresa, à conta e ao aplicativo. Evite copiar credenciais ou sessões entre ambientes.
