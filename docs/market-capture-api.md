# API de cotações por captura

## Contrato e autenticação

A prévia original é enviada em um envelope `preview`, com `confirmed` e `confirm_unusual` booleanos estritos. `confirmed=true` é obrigatório para gravar. `/check` permite validar sem gravação. O limite é 25 capturas por lote. O servidor exige sessão online autenticada e propriedade do personagem, sem aceitar owner_id informado pelo coletor. O cliente local lê BESTIARY_ACCESS_TOKEN do ambiente; nunca utiliza service_role ou credenciais do jogo. Não segue redirecionamentos para evitar reenviar a autorização a outro destino.

O formato de prévia permanece versão 1 e inclui mundo, fuso, geração e capturas. Só aceita TC, Gold Token e Silver Token, estado read, escopo visible_offers_only e evidência das duas células numéricas. Exige preços positivos inteiros, evidências coerentes, OCR >= 0,8, zero linhas incertas, células dentro da imagem, data observada com fuso e não futura, e compra <= venda. São validações de consistência, não certificação da origem de uma imagem que não foi enviada.

## Atomicidade e deduplicação

Todos os candidatos são validados antes de gravar. A mesma checagem de preço atípico do Mercado é aplicada, sem substituição pelo confirmed geral. O servidor retorna 409 com diagnóstico se houver diferenças não confirmadas; nada do lote é inserido. confirm_unusual=true é uma confirmação explícita adicional, não ativada automaticamente pelo uploader.

A trava de escrita existente serializa importações. MarketCaptureReceipt guarda uma impressão única por conta e SHA-256 da imagem, o hash do conteúdo da cotação e a associação com a observação criada. Duplicatas dentro do lote ou reenvios não geram outra cotação. Reusar a imagem com item, mundo, preços ou instante diferentes retorna conflito. Alterar só o nome do arquivo não cria uma nova imagem. O mesmo arquivo pode ser importado por outra conta autenticada, sem acesso ao histórico privado da conta original.

Ao excluir uma observação, a associação do recibo passa a nula: um reenvio retorna previously_deleted e não restaura a cotação. Exclusão de personagem/conta remove os recibos na limpeza dos dados. O coletor não corrige nem exclui cotações silenciosamente.

## Mercado e histórico

A observação tem source=market_capture e conserva o observed_at da captura, separado do created_at do servidor. O compartilhamento segue a política comunitária existente e preserva essa origem nas respostas públicas. Hashes e owner_id não são expostos na listagem comunitária. O recebimento pela API não resolve ordenação ou rolagem do cliente: as ofertas continuam sendo somente as visíveis na captura revisada.

Comandos e exemplos em [Leitor macOS](../scripts/market_capture/README.md). O token de sessão expira; uma credencial exclusiva e revogável para coleta contínua fica como melhoria futura, sem ampliar permissões nesta entrega. Não foram criadas chaves administrativas ou credenciais duradouras automaticamente.
