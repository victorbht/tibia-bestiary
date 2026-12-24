# Backup operacional e verificação de restauração

A ferramenta está preparada. Por decisão do usuário, o destino e a ativação das cópias de produção serão configurados depois. Nenhuma cópia real ou agendamento de produção foi criado nesta etapa.

O script `scripts/database_backup.py` exporta o schema `tracker` em formato PostgreSQL custom, com snapshot consistente e manifesto de contagens. O arquivo pode conter dados de todas as contas e configurações internas: use destino privado, controle de acesso e retenção. Ele não é um JSON para compartilhar com jogadores.

Requisitos: Python com as dependências do backend, clientes `pg_dump`/`pg_restore` da mesma versão principal do PostgreSQL e uma conexão que permita exportação de snapshot. Credenciais vêm de variáveis de ambiente privadas, nunca de argumentos ou do chat. A origem não é impressa. Se houver várias versões instaladas, configure `TRACKER_PG_BIN_DIR` com a pasta dos clientes corretos (por exemplo, `/usr/lib/postgresql/16/bin` para servidor 16). A ferramenta confere a versão antes de criar ou restaurar a cópia. A pasta deve ter permissão 700; os arquivos são criados com 600.

```sh
backend/.venv311/bin/python scripts/database_backup.py create --output-dir /caminho/privado/backups
```

Configure `BESTIARY_DATABASE_URL` no ambiente privado antes de executar. O comando não lê arquivos locais de credenciais do coletor. Os arquivos `.dump` e `.json` devem ser mantidos juntos. O manifesto inclui integridade, data e contagem por tabela, sem a URL de conexão.

**Verificar a recuperação**

Use um banco PostgreSQL separado e vazio, preparado para as mesmas extensões e recursos do ambiente original. Configure `BESTIARY_RESTORE_DATABASE_URL` nesse ambiente privado e use:

```sh
backend/.venv311/bin/python scripts/database_backup.py verify-restore --archive /caminho/backup.dump --manifest /caminho/backup.json
```

A verificação recusa origem e destino com o mesmo host/porta/banco, recusa um destino com tabelas e nunca utiliza `--clean` nem apaga tabelas existentes. A restauração roda em transação e confere as contagens do snapshot. O banco de origem não é alterado. Mantenha o destino como ambiente de teste, sem exposição pública.

O CI executa uma restauração real em um banco PostgreSQL local temporário após os testes de integração. O teste exige o ambiente do GitHub Actions e host local; cria e remove somente o banco temporário de nome aleatório.

**Escopo e próximos passos de operação**

Este backup cobre o schema da aplicação. Não é uma cópia integral de um projeto Supabase: Auth, Storage, extensões, tarefas do provedor, configurações e segredos de hospedagem têm políticas próprias. Restaurar os dados sem preservar as identidades do provedor não recria automaticamente o acesso às contas. Validar também o plano de recuperação do Supabase antes de chamar uma estratégia de completa.

Antes de ativar produção: escolher destino, definir retenção e proteção fora da máquina/serviço de origem, configurar agendamento privado, registrar sucesso/falha e ensaiar recuperação. Não guardar dumps no repositório nem em artefatos públicos. A exportação de ficha técnica e seu importador continuam com o escopo existente; esta etapa não ampliou o restore de JSON de personagem.
