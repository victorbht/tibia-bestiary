# Tibia Tracker

## Serviço online

Acesso: [tibiatracker.onrender.com](https://tibiatracker.onrender.com).

Contas por convite, importação do progresso e privacidade dos perfis estão descritas em [ONLINE.md](ONLINE.md). O desenvolvimento ativo prioriza o serviço online; o backend local continua disponível para desenvolvimento. A imagem Docker exige autenticação online.

## Versão portátil para Windows — suspensa

O desenvolvimento e as publicações estão concentrados no serviço online.
A geração do executável Windows está suspensa: atualizações do repositório não
iniciam o empacotamento, e o job manual também está bloqueado.
O código e as instruções históricas em [WINDOWS.md](WINDOWS.md) foram preservados.
A instalação do site como aplicativo pelo navegador (PWA) continua disponível.

Tracker de progresso do Tibia com Bestiary, Bosstiary, hunts, quests, equipamentos, cosméticos, Mercado e comunidade.

## Recursos implementados

- Cadastro de personagem
- Catálogo de criaturas com sincronização pela TibiaData API
- Progresso individual por personagem
- Atualização manual por valor absoluto
- Preview do Hunt Analyser
- Importação incremental do Hunt Analyser
- Histórico de Hunts importadas com detalhe, criaturas sem correspondência e rollback
- Proteção contra importação duplicada por SHA-256
- Histórico de alterações com prévia e confirmação de reversão, protegido contra conflitos posteriores
- Cálculo de progresso, kills restantes e Charm Points conquistados
- Dashboard com resumo e priorização inicial por `kills_restantes / Charm Points`
- Busca, filtros, categorização visual e paginação configurável no catálogo
- Submenu de progresso geral e progresso por classe do Bestiary
- Sprites das criaturas carregados via TibiaData Assets quando disponíveis
- Controle de Echo Warden por criatura, com bônus pela dificuldade: Harmless 1, Trivial 2, Easy 5, Medium 10, Hard 15 e Challenging 30 Charm Points
- Metas diária e semanal persistidas por personagem, com migração opcional da antiga meta do navegador
- Evolução em 7 ou 28 dias: kills válidas de hunts, atividade diária, variação de Charm Points, criaturas completas e Boss Points
- Menu lateral retrátil no computador, com ícones identificados, preferência salva e suporte a movimentos reduzidos
- Objetivos de hunt privados por personagem: estrelas no catálogo e no planejador, progresso dos favoritos e sugestões que combinam objetivos no mesmo respawn

As metas usam kills válidas das hunts ainda registradas, pela data de importação e pelo fuso horário do usuário. A semana vai de segunda a domingo. A evolução do progresso usa o histórico de alterações: ajustes e reversões entram como variações, enquanto o progresso offline inicial não entra como conquista nova. Para personagens anteriores ao histórico, o ponto de partida é o estado anterior às alterações registradas.

Endpoints: `GET/PATCH /characters/{character_id}/goals` e `GET /characters/{character_id}/evolution?days=7&tz=America/Sao_Paulo`. Use `days=28` para o período maior. Zero desativa uma meta.

### Objetivos de hunt

Use a estrela no catálogo ou no card de uma criatura. A área **Objetivos de hunt** mostra os pendentes e completos e reúne até 20 spots já cadastrados com confiança média ou alta. A ordem considera a quantidade de objetivos no respawn, os Charm Points dos objetivos e sua densidade. As criaturas completas continuam salvas, mas não contam como pendentes nem como pontos ainda disponíveis. Reversões do progresso atualizam essa classificação automaticamente.

Nenhum spot é criado como fallback. Uma criatura sem local cadastrado continua na lista com essa indicação. Os Charm Points de um mesmo objetivo podem aparecer em vários spots alternativos; não se deve somar os pontos entre essas opções. A lista é privada mesmo quando o perfil do personagem é público.

- `GET /characters/{character_id}/hunt-objectives`: objetivos com progresso e spots combinados.
- `GET /characters/{character_id}/hunt-objectives/ids`: IDs salvos para marcar as estrelas.
- `PUT /characters/{character_id}/hunt-objectives/{creature_id}`: salva de forma idempotente.
- `DELETE /characters/{character_id}/hunt-objectives/{creature_id}`: remove somente o favorito, preservando o progresso.

## Confiabilidade e próximos passos

- **Minha jornada**, em Progresso ou no Dashboard: objetivos existentes, principal privado por personagem e até três próximas ações. Não infere progresso nem substitui os registros de origem.
- Recuperação de erros por área, consultas com tempo máximo e repetição limitada apenas de leituras; envios nunca são repetidos automaticamente.
- [Backup operacional e restauração isolada](docs/backup-operacional.md). A ferramenta está pronta; destino e ativação em produção serão definidos depois.
- A próxima revisão geral inclui a [avaliação de UI/UX centrada no usuário](docs/proxima-revisao-ui-ux.md).

## Versão do Python

Use Python 3.12 ou 3.13 preferencialmente. Python 3.11 também funciona para a stack atual.

Python 3.14 ainda não é uma boa escolha para este projeto: durante a validação, `pydantic-core==2.33.2` falhou ao compilar porque a versão de PyO3 usada por essa release suporta até Python 3.13.

## Rodar localmente

### Backend

Execute os comandos a partir da pasta `tibia-bestiary/backend`. Rodar `uvicorn app.main:app --reload` a partir da pasta acima causa `ModuleNotFoundError: No module named 'app'`.

```bash
cd tibia-bestiary/backend
python3.13 -m venv .venv  # ou python3.12/python3.11
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python seed.py
uvicorn app.main:app --reload
```

Abra:

- API: http://127.0.0.1:8000
- Swagger: http://127.0.0.1:8000/docs

### Frontend

Em outro terminal:

```bash
cd tibia-bestiary/frontend
npm install
npm run dev
```

Abra:

- App: http://127.0.0.1:5173

O frontend usa `http://127.0.0.1:8000` como API por padrao. Para trocar, defina `VITE_API_BASE_URL`.

## Endpoints principais

### Criar personagem

`POST /characters`

```json
{
  "name": "Meu Knight",
  "world": "Gentebra"
}
```

### Ver Bestiary

`GET /characters/{character_id}/bestiary`

### Dashboard

`GET /characters/{character_id}/bestiary/dashboard`

### Atualização manual

`PATCH /characters/{character_id}/bestiary/{creature_id}`

```json
{
  "kills": 1842,
  "echo_warden_completed": true
}
```

`echo_warden_completed` é opcional. A primeira vitória de cada espécie concede o bônus correspondente à dificuldade, independentemente de o Bestiary já estar completo. A raridade não altera esse bônus. Fonte: [Echo Warden](https://www.tibiawiki.com.br/index.php?stable=1&title=Echo_Warden).

### Preview de Hunt Analyser

`POST /characters/{character_id}/hunt-analyser/preview`

```json
{
  "text": "Killed Monsters:\n  387x werehyaena\n  241x werehyaena shaman"
}
```

O parser também aceita:

- formato completo copiado do Hunt Analyser, incluindo cabeçalho de sessão, XP, loot, supplies, balance e linhas indentadas com entidades HTML como `&#x20;`;
- JSON exportado pelo cliente do Tibia, com campos como `Session start`, `Session end`, `Session length`, `Killed Monsters`, `Loot`, `Supplies` e `Balance`.

### Confirmar importação

`POST /characters/{character_id}/hunt-analyser/import`

Use o mesmo payload do preview.

### Historico de Hunts

`GET /characters/{character_id}/hunt-analyser/imports`

`GET /characters/{character_id}/hunt-analyser/imports/{import_id}`

`DELETE /characters/{character_id}/hunt-analyser/imports/{import_id}/rollback`

O rollback subtrai as kills da hunt importada e remove o registro do histórico. Use para corrigir importações anômalas; se houve edições manuais depois da importação, confira o resultado no dashboard.

### Alterações e recuperação

- `GET /characters/{character_id}/changes?limit=20&offset=0`: lista paginada das alterações.
- `GET /characters/{character_id}/changes/{event_id}`: valores anteriores e posteriores.
- `POST /characters/{character_id}/changes/{event_id}/undo`: restaura o estado anterior e mantém o registro original e a reversão.

O registro começa nesta atualização e cobre ajustes de Bestiary, Echo Warden, Bosstiary, Paw and Fur, importações, edições e remoções de hunts. Para alterações novas, prefira a opção **Alterações e recuperação**: a reversão é atômica e bloqueia conflitos com alterações posteriores nos mesmos registros. Hunts posteriores também bloqueiam reversões anteriores da linha do tempo, preservando o cálculo das importações acumuladas.

As importações do progresso offline são registradas como ponto de partida, sem reversão. Dados anteriores à atualização não ganham reversão retroativa. Consultas e reversões online são restritas ao proprietário do personagem.

### Sincronizar catálogo real

`POST /admin/creatures/sync`

A sincronização usa `https://tibiadata.bytewizards.de/api/v1/bestiary/creatures`, pagina o resultado e faz upsert por nome normalizado. Ela não remove progresso, histórico nem importações existentes.

Quando possível, a sincronização cruza os dados com `https://tibiadata.bytewizards.de/api/v1/creatures` e grava `image_url` apontando para `https://tibiadata.bytewizards.de/api/v1/assets/{assetId}`.

## Próximas etapas

1. Implementar agrupamento das alterações por HuntImport para permitir desfazer uma hunt inteira.
2. Criar frontend web responsivo.
3. Adicionar importação por screenshot/OCR.
4. Evoluir a priorização considerando locais, densidade, kills/h, nível, vocação e eventos.
