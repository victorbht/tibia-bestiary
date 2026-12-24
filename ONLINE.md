# Tibia Tracker online

Endereço principal: https://tibiatracker.onrender.com.

O endereço anterior permanece disponível durante a transição. O serviço novo usa
o mesmo banco PostgreSQL e o mesmo projeto Supabase; não é necessário importar
novamente os personagens. Ao trocar o endereço, configure no Supabase:

- Site URL: `https://tibiatracker.onrender.com`
- Redirect URLs: `https://tibiatracker.onrender.com/**`

Mantenha também o endereço anterior entre os redirecionamentos enquanto houver
convites e links de recuperação antigos em circulação.

Esta entrega implementa contas gerenciadas pelo Supabase, convites, isolamento por
proprietario, importacao do retrato offline, perfis publicos opcionais e comparacao
de Bestiary/Bosstiary. Rankings e desafios de kills já estão disponíveis; regras e privacidade são verificadas no servidor.

## Autenticacao

1. Crie um projeto Supabase com autenticacao por e-mail e senha.
2. Desative novos cadastros publicos (Allow new users to sign up).
3. Configure Site URL e Redirect URLs para a URL HTTPS definitiva do tracker.
4. Configure SMTP para entregar convites e recuperacao aos membros.
5. Crie e confirme a primeira conta administradora no painel do Supabase.
6. Preencha as variaveis de backend/.env.online.example no ambiente do servidor.
   BESTIARY_ADMIN_EMAILS deve conter o e-mail dessa conta. Varios admins podem
   ser separados por virgula. As senhas ficam no Supabase, nao no banco do tracker.
7. Nunca coloque SUPABASE_SERVICE_ROLE_KEY no frontend, Git ou mensagens publicas.

O modo online valida cada token no Supabase e verifica a lista de membros ativos
no servidor. Apenas administradores podem convidar e suspender membros. Convites
sao enviados por e-mail; o destinatario define a senha pelo link. Recuperacao usa
o mesmo provedor. A primeira conta administradora e configurada no servidor,
nao pode ser criada pela interface publica.

## Servidor

O Dockerfile compila o frontend com API na mesma origem e inclui somente codigo
e catalogos, sem bancos locais. Exemplo (preencha um arquivo privado de ambiente):

```sh
docker build -t tibia-bestiary .
docker run --env-file /caminho/privado/online.env -p 127.0.0.1:8000:8000 \
  -v tibia-bestiary-online:/data tibia-bestiary
```

Para hospedagem gratuita, use Render Free para a aplicacao e PostgreSQL do
Supabase para persistir os dados. O Render Free perde arquivos locais ao reiniciar:
nao utilize SQLite nesse ambiente. O backend recusa essa configuracao no Render.
O Docker mantem o valor SQLite somente para desenvolvimento local com volume.
O desenvolvimento local pode continuar usando SQLite. A distribuição do executável
Windows está suspensa; as publicações e validações ativas priorizam o serviço online.

## Publicar gratuitamente no Render

1. Entre em https://dashboard.render.com e conecte o repositorio privado
   victorbht/tibia-bestiary. Crie um Blueprint usando render.yaml.
2. O arquivo seleciona explicitamente plan: free e ja configura:
   SUPABASE_URL=https://dtdjjutrcukbjephycvn.supabase.co
   BESTIARY_ADMIN_EMAILS=victorbht@gmail.com
3. No Supabase, abra Connect e copie a conexao Session pooler, porta 5432.
   Use o hostname apresentado pelo painel; nao tente deduzi-lo pelo project ref.
   Substitua a senha, codificando caracteres especiais na URL, e configure essa
   conexao como BESTIARY_DATABASE_URL no Render. O backend usa psycopg e TLS.
4. Configure SUPABASE_ANON_KEY e SUPABASE_SERVICE_ROLE_KEY como segredos no Render.
   Nao envie senha ou service_role pelo chat ou pelo GitHub.
5. Apos o deploy, use a URL HTTPS do Render no Site URL e Redirect URLs do Supabase.
6. Crie/confirme a conta victorbht@gmail.com no painel de Auth do Supabase e entre.

O backend cria suas tabelas no schema tracker, com RLS habilitado e sem politicas
publicas; as consultas usam a conexao privada do servidor, cujo usuario deve ser
o proprietario das tabelas (a conexao postgres do painel). Nao inclua tracker na
lista de schemas expostos pela Data API. A chave anon publica so autentica; nunca
consulta os personagens diretamente. O servidor aplica as permissoes das contas.

Render Free hiberna apos inatividade e o primeiro acesso pode demorar. Supabase
Free possui cotas e pode pausar projetos inativos. Faca backups periodicos do
banco: os planos gratuitos nao substituem uma politica de backup.

O servico de e-mail padrao do Supabase so envia para membros da organizacao do
projeto. Para convidar os membros da guild por e-mail, configure SMTP proprio.
Isso nao exige alterar o plano do Supabase, mas o provedor escolhido deve ter
limites e custos verificados separadamente.

## Migracao

No offline, exporte o personagem em JSON. No online, use **Importar progresso offline**
na tela inicial ou **Minha conta → Importar progresso**. Confira o personagem,
os totais na prévia e confirme. O formato aceito e
schema_version 1 do tracker, com data de exportacao. IDs locais, campos de
proprietario e totais declarados sao ignorados. Os nomes sao resolvidos no
catalogo online; entradas desconhecidas bloqueiam a confirmacao, evitando perder
progresso silenciosamente. Nome ja cadastrado e arquivo ja importado sao recusados.

A importacao e atomica e cria outro personagem, sem sobrescrever um cadastro.
O retrato importado fica identificado como baseline em SnapshotImport. Nao cria
hunts nem pontuacao retroativa. O usuario deve passar a usar o online como fonte
principal; sincronizacao bidirecional e historico completo de hunts nao foram
implementados. Os arquivos offline permanecem intactos.

## Visibilidade

Novos personagens criados online começam públicos; importações respeitam a opção escolhida. Em Configurações → Privacidade, ajuste a visibilidade de cada personagem. Somente membros autenticados e ativos podem ver perfis
publicos. A listagem omite personagens privados de outras contas, e os endpoints
de perfil/comparacao recusam o acesso direto. Perfis nao expõem e-mails, hunts
ou loot. Publicar o progresso nao permite a outro membro editar o personagem.
O dono pode retirar a visibilidade a qualquer momento. Informacoes ja vistas por
outro membro nao podem ser apagadas do dispositivo desse membro.

## Validacao

Testes locais usam respostas simuladas do Supabase para verificar autorizacao,
privacidade e migracao. Convites reais, SMTP, recuperacao e HTTPS precisam de
validacao no projeto Supabase configurado antes de disponibilizar aos membros.

### Cotações comunitárias

No serviço online, `BESTIARY_MARKET_SHARED=1` é o padrão: ofertas de compra e venda são publicadas com personagem autor, mundo e data. A inicialização inclui os registros anteriores de forma idempotente, mantendo as datas observadas. Contas em exclusão, personagens sem proprietário, registros removidos e valores apenas de referência pessoal ficam de fora. O campo `reference_price` nunca entra na resposta comunitária. O autor pode corrigir ou excluir suas observações. `BESTIARY_MARKET_SHARED=0` desliga a publicação automática e retorna ao controle individual; não retira contribuições já publicadas. O modo offline não publica cotações.

### Stamina por personagem e Web Push

`CharacterStamina` salva um registro privado por personagem. `PushDevice` guarda inscrições autorizadas por conta; `StaminaDelivery` é a fila persistente por personagem, revisão e dispositivo. VAPID e token interno ficam em `tracker.staminapushconfig`, com RLS e sem exposição nas respostas. A inicialização gera as chaves uma única vez. `RENDER_EXTERNAL_URL` ou `BESTIARY_PUBLIC_URL` define a origem HTTPS.

No Supabase, a inicialização tenta habilitar `pg_cron` em `pg_catalog` e `pg_net` em `extensions`, criar `tracker.wake_stamina_delivery()` e agendar `tracker-stamina-push` a cada minuto. A função chama o endpoint interno somente quando há entregas vencidas, inclusive para acordar o serviço gratuito. O token dedicado autoriza apenas o processamento da fila; nunca é uma chave Supabase. O trabalhador do aplicativo funciona como complemento enquanto o servidor está ativo. O estado público `stamina_push_ready` informa se a instalação do agendamento concluiu. Se faltar permissão para instalar extensões, a interface não promete avisos em segundo plano; habilite as extensões como proprietário do banco e reinicie o serviço.

Inscrições aceitam somente endpoints HTTPS de provedores suportados (Google FCM, Mozilla, Apple e Windows), com chaves P-256 válidas. O envio não segue redirecionamentos. Expiração 404/410 remove o dispositivo e suas entregas; falhas temporárias têm tentativas limitadas. Marcar retorno ao jogo ou substituir o registro cancela os trabalhos antigos; uma notificação já aceita pelo provedor pode não ser retraída. A exclusão da conta remove inscrições e entregas imediatamente. Não há cache offline de dados dos personagens.

### Recuperação e operação

A ferramenta de backup do schema `tracker` e o teste de restauração isolada estão documentados em [Backup operacional](docs/backup-operacional.md). Destino, retenção e execução de produção continuam pendentes por decisão do usuário. O backup do tracker não substitui o plano de recuperação de Auth/Storage/configurações do Supabase.

Minha jornada e seu objetivo principal são privados por personagem e não entram no perfil público. As gravações usam revisão para detectar alterações concorrentes.
