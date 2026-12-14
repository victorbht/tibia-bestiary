# API de cotações por captura

## Coletor do sistema — sem personagem

O fluxo preferencial usa `POST /market/captures/check` e `POST /market/captures`, com `Authorization: Bearer <credencial do coletor>`. Os preços são sempre comunitários, com origem `system_capture` e autoria “Coletor do sistema”. Não pertencem a personagem, não alimentam contribuições pessoais nem badges e permanecem quando um personagem é excluído. O corpo e a validação são os mesmos descritos abaixo. `shared=false` é rejeitado.

Um administrador autenticado pode criar a credencial em `POST /admin/market/collectors`, corpo `{"name":"Coletor Deslumbra","worlds":["Deslumbra"],"expires_in_days":30}`. A resposta mostra o token uma única vez. Guarde-o como `BESTIARY_COLLECTOR_TOKEN` no computador coletor. O banco armazena somente o hash. Validade máxima: 90 dias. A credencial só permite conferir/enviar capturas nos mundos autorizados; não permite ler personagens, conceder conquistas, administrar o sistema ou editar preços. A lista administrativa (`GET /admin/market/collectors`) nunca retorna tokens. `DELETE /admin/market/collectors/{id}` revoga o acesso. Excluir a conta do administrador criador também revoga suas credenciais.

Os registros ficam em tabelas próprias, protegidas por RLS no PostgreSQL. A impressão da imagem é única entre os coletores do sistema, inclusive após troca de credencial. Reenvios com o mesmo conteúdo são ignorados; contexto alterado gera conflito. Um administrador pode retirar um preço incorreto em `DELETE /admin/market/system-quotes/{id}` (ID positivo da cotação do sistema; nas respostas públicas ele é apresentado negativo para evitar colisões). A retirada mantém a impressão e impede recriação por reenvio. Não se altera uma captura silenciosamente.

O Mercado comunitário combina capturas do sistema e contribuições públicas, preservando histórico, paginação, últimas cotações e variações. A revisão do coletor usa somente cotações públicas; não consulta valores privados de jogadores. A interface não exibe criador da credencial, hashes ou IDs internos do coletor.

## Contrato e autenticação do modo pessoal legado

A prévia original é enviada em um envelope `preview`, com `confirmed` e `confirm_unusual` booleanos estritos. `confirmed=true` é obrigatório para gravar. `/check` permite validar sem gravação. O limite é 25 capturas por lote. O servidor exige sessão online autenticada e propriedade do personagem, sem aceitar owner_id informado pelo coletor. O cliente local lê BESTIARY_ACCESS_TOKEN do ambiente; nunca utiliza service_role ou credenciais do jogo. Não segue redirecionamentos para evitar reenviar a autorização a outro destino.

O formato de prévia permanece versão 1 e inclui mundo, fuso, geração e capturas. Aceita TC, Gold Token, Silver Token e os 574 materiais catalogados de weekly tasks e imbuements (577 itens únicos), estado read, escopo visible_offers_only e evidência das duas células numéricas. O leitor atualizado usa a primeira linha de cada lado, com as listas no início e ordenação conferida no cliente; cada evidência cobre essa célula, não as linhas inferiores. Exige preços positivos inteiros, evidências coerentes, OCR >= 0,8, zero linhas incertas, células dentro da imagem, data observada com fuso e não futura, e compra <= venda. São validações de consistência, não certificação da origem de uma imagem que não foi enviada.

## Atomicidade e deduplicação

Todos os candidatos são validados antes de gravar. A mesma checagem de preço atípico do Mercado é aplicada, sem substituição pelo confirmed geral. O servidor retorna 409 com diagnóstico se houver diferenças não confirmadas; nada do lote é inserido. confirm_unusual=true é uma confirmação explícita adicional, não ativada automaticamente pelo uploader.

A trava de escrita existente serializa importações. MarketCaptureReceipt guarda uma impressão única por conta e SHA-256 da imagem, o hash do conteúdo da cotação e a associação com a observação criada. Duplicatas dentro do lote ou reenvios não geram outra cotação. Reusar a imagem com item, mundo, preços ou instante diferentes retorna conflito. Alterar só o nome do arquivo não cria uma nova imagem. O mesmo arquivo pode ser importado por outra conta autenticada, sem acesso ao histórico privado da conta original.

Ao excluir uma observação, a associação do recibo passa a nula: um reenvio retorna previously_deleted e não restaura a cotação. Exclusão de personagem/conta remove os recibos na limpeza dos dados. O coletor não corrige nem exclui cotações silenciosamente.

## Mercado e histórico

A observação tem source=market_capture e conserva o observed_at da captura, separado do created_at do servidor. O compartilhamento segue a política comunitária existente e preserva essa origem nas respostas públicas. Hashes e owner_id não são expostos na listagem comunitária. O recebimento pela API não resolve ordenação ou rolagem do cliente: as ofertas continuam sendo somente as visíveis na captura revisada.

Comandos e exemplos em [Leitor macOS](../scripts/market_capture/README.md). O modo pessoal legado continua disponível por compatibilidade, usando sessão e personagem. O uploader agora usa o coletor impessoal por padrão. Nenhuma credencial de produção foi criada automaticamente.

## Envio automático e política de horários

`GET /market/collector` aceita somente a credencial do coletor e retorna mundos, validade, origem `system_capture` e `timestamp_precision_seconds=600`, `capture_catalog_version=2` e os grupos `anchors`, `weekly_task`, `imbuement`, sem dados de personagens. O remetente verifica esse contrato antes de publicar. O administrador cria/revoga as chaves em Administração → Coletores de mercado; a criação continua restrita no servidor e o token aparece somente na resposta inicial.

O leitor `watch.py --apply` publica leituras válidas de forma idempotente, com fila local persistente, novas tentativas para falhas transitórias e revisão obrigatória de leituras incertas/preços atípicos. `workflow.py` une consulta e envio após configuração local. A credencial é guardada no Chaves do macOS e não vai para relatórios.

`SystemMarketQuote.observed_at` e `created_at` são armazenados em janelas alinhadas de 10 minutos. Uma atualização idempotente cobre registros antigos dessa tabela sem modificar MarketObservation ou SharedMarketQuote. O horário exato recebido é usado transitoriamente na validação e no hash de deduplicação; não é persistido nesses campos de cotações do sistema.

A resposta comunitária informa `timestamp_precision=10_minutes`, início em `observed_at`, fim exclusivo em `observed_window_end` e rótulo de recência. `created_at` também é aproximado. Esses horários representam intervalos, não o instante exato da consulta. Históricos, últimas cotações, variações e referências de revisão usam a mesma precisão. Não são expostos nome de arquivo, hash da captura ou identidade do coletor nos feeds comunitários.

Contribuições manuais, inclusive de administradores, preservam a precisão original. O critério é a origem do registro, não o papel da conta. Prévia e diagnóstico locais continuam exatos e não são publicados pelo feed.

## Autorização para todos os mundos

`POST /admin/market/collectors` também aceita `all_worlds: true`, omitindo `worlds` ou enviando uma lista vazia. A autorização é global, mas não permite nomes de mundo arbitrários: o servidor consulta a lista de mundos do tracker. Novos mundos ficam autorizados quando entram nessa lista. Para escopo restrito, use `all_worlds: false` e `worlds` com ao menos um nome. Enviar lista não vazia junto com `all_worlds: true` é rejeitado.

`PATCH /admin/market/collectors/{id}` altera somente o escopo com o mesmo formato; exige sessão administradora, preserva chave/hash, validade, estado ativo e histórico, e nunca retorna o token. A credencial de coleta não pode chamar esse endpoint. Para voltar ao escopo restrito, envie `{"all_worlds":false,"worlds":["Deslumbra"]}`.

A lista administrativa informa `all_worlds: true` e `worlds: []` para o escopo global. `GET /market/collector` informa `all_worlds` e expande `worlds` com os nomes atuais permitidos; os clientes devem validar o mundo escolhido nessa resposta antes de controlar o jogo. O remetente continua usando um mundo explícito por envio.

## Relatórios de rodadas e monitor administrativo

`POST /market/collector/runs` usa a credencial de coleta e o mesmo escopo de mundo. O corpo contém `run_key` opaco, `world`, `group` (`anchors`, `imbuement`, `weekly_task`, `all`), `sequence` crescente, `status` (`running`, `completed`, `partial`, `interrupted`) e até 100 itens únicos com `name`, `state` e `issue` opcionais. Estados: `pending`, `captured`, `sent`, `duplicate`, `needs_review`, `failed`. Motivos são códigos fechados (`selection`, `reading`, `price`, `connection`, `storage`, `interrupted`, `capture`, `authorization`, `unknown`). Nomes e grupos são validados contra o catálogo. Conclusão exige que todos os itens estejam confirmados.

Campos extras são recusados, inclusive horário do cliente, logs e caminhos locais. O servidor define e aproxima `started_at` e `updated_at` em janelas de 10 minutos. Uma repetição da mesma sequência/conteúdo é idempotente; sequência anterior é ignorada e contexto ou conteúdo divergente na mesma sequência gera 409. Uma rodada concluída não volta a estar em execução. Esses relatórios nunca criam cotações nem pontos pessoais. A tabela `collectorrun` segue o esquema privado/RLS.

`GET /admin/market/collector-monitor` exige sessão administradora. Aceita `world`, `group`, `state` (`all`, `fresh`, `stale`, `missing`), `q` e `offset`. Retorna cobertura dos itens, página de 25 itens e até 20 rodadas recentes. Atualidade significa preço confirmado do sistema nas últimas 24 horas; cotações retiradas não entram. A resposta não expõe token, identidade do computador, hash, chave da rodada ou logs. O andamento é declarado pelo coletor e a cobertura vem da tabela real de preços. A credencial do coletor não dá acesso de leitura a essa API administrativa.

`GET /market/collector` anuncia `run_reporting_version=1`. O armazenamento local do Terminal preserva resumos não confirmados para reenvio posterior, sem enviar horário exato, IP, arquivos ou diagnósticos ao endpoint de relatórios.
