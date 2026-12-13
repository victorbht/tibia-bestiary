# Protótipo macOS: capturas do Market → prévia

O comando preview.py lê imagens já capturadas, usando Apple Vision localmente, e produz uma prévia sem gravar no servidor. O comando upload.py, descrito abaixo, pode enviá-la diretamente à API. Esses comandos não iniciam o Tibia, não pesquisam itens no cliente, não enviam teclas ou cliques e não executam anti-inatividade.

## Executar

Requer macOS, Python 3.11+ e Swift nas ferramentas de desenvolvimento da Apple (`xcrun swiftc`). Na raiz do repositório:

    python3 scripts/market_capture/preview.py \
      --world Deslumbra \
      --timezone America/Sao_Paulo \
      --output ./market-preview \
      "/caminho/captura-tibia-coins.png" \
      "/caminho/captura-gold-token.png" \
      "/caminho/captura-silver-token.png"

O comando compila o leitor em uma pasta temporária e produz preview.html e preview.json. O JSON é uma prévia e, por si só, não grava cotações. O envio confirmado é feito separadamente pelo uploader. O campo requires_confirmation continua verdadeiro mesmo quando a leitura foi reconhecida. O programa não exige credenciais de jogo ou do tracker e não faz chamadas de rede.

## O que foi calibrado

Capturas de 1920×1080 do cliente macOS em inglês, com Sell Offers acima de Buy Offers, colunas Piece Price visíveis, lista de itens à esquerda e Create Offer abaixo. TC, Gold Token e Silver Token são os únicos itens identificados nesta etapa. A região de nomes com baixo contraste é lida novamente ampliada; o texto da busca não é usado para presumir qual item está selecionado.

O parser identifica os cabeçalhos pelas posições, usa apenas células da coluna Piece Price e não confunde Amount ou Total Price com preço unitário. Escolhe o menor preço de venda e o maior preço de compra reconhecidos entre linhas visíveis. Não garante o melhor preço de todo o Market: é preciso conferir ordenação e rolagem. Linhas ilegíveis ou de baixa confiança exigem revisão; o índice do OCR não é uma probabilidade de acerto.

O mundo é informado pelo usuário. O horário é inferido do nome do arquivo no padrão YYYY-MM-DD … HH.MM.SS e do fuso passado ao comando; precisa ser conferido. A coluna Ends At contém vencimentos e nunca fornece o horário da observação. Sem horário reconhecido, a prévia é marcada para revisão. Layouts diferentes, texto oculto e imagem comprimida podem impedir a extração.

## Calibração de 13/12/2026 — Deslumbra

| Item | Compra (gp/un.) | Venda (gp/un.) | Horário da captura (São Paulo) |
| --- | ---: | ---: | --- |
| Tibia Coin | 47.290 | 49.300 | 01:13:03 |
| Gold Token | 50.028 | 57.757 | 01:13:32 |
| Silver Token | 50.152 | 58.499 | 01:13:51 |

Os seis valores foram extraídos pelo leitor e conferidos visualmente nas três imagens. Os testes usam somente cabeçalhos, nomes dos itens e células numéricas necessárias, sem imagens completas, nomes de jogadores ou dados do personagem.

A prévia pode ser enviada pela API, conforme a seção abaixo. A automação de interação com o cliente não faz parte deste protótipo.

## Envio direto à API — sem botão no site

A API recebe a prévia gerada pelo leitor. Configure `BESTIARY_ACCESS_TOKEN` no ambiente do coletor com o access token da sessão autenticada do tracker. O token é temporário; quando expirar, a chamada falha e precisa ser renovado. Não use a chave administrativa do Supabase ou senhas do Tibia. O script não grava nem imprime o token, e não segue redirecionamentos HTTP.

Escolha explicitamente o ID do personagem de destino. Por exemplo, substitua 123 pelo ID correto:

    python3 scripts/market_capture/upload.py ./market-preview/preview.json --character-id 123

Sem `--apply`, somente valida o lote; não grava. Depois de conferir a resposta, o comando abaixo confirma item, mundo, horário e preços e registra as capturas:

    python3 scripts/market_capture/upload.py ./market-preview/preview.json --character-id 123 --apply

Esse comando pode ser encadeado pelo próprio coletor após gerar o arquivo. A opção `--apply` é a confirmação explícita via API, sem interface web. Preços atípicos não são confirmados silenciosamente: confira a resposta de revisão e, somente se a diferença for real, acrescente `--confirm-unusual`.

Endpoints:

- `POST /characters/{id}/market/captures/check`: validação e diagnóstico sem gravação.
- `POST /characters/{id}/market/captures`: gravação confirmada em lote.
- Corpo: `{"preview": <conteúdo de preview.json>, "confirmed": true, "confirm_unusual": false}`.
- Cabeçalho: `Authorization: Bearer <access token da sessão>`.

O envio é autenticado e restrito aos personagens da conta. Repetir uma imagem na mesma conta não cria outra cotação, inclusive se selecionar outro personagem seu. Usar a mesma imagem com preços, mundo ou horário diferentes gera conflito e exige editar o registro original. Uma cotação excluída não é recriada por reenvio. Falhas de validação ou revisão impedem a gravação de todo o lote.

O servidor valida limites, fuso, data futura, evidências numéricas, confiança mínima e ofertas cruzadas. Nesta versão aceita somente os três itens calibrados. Cotações recebem a origem `market_capture`; compras/vendas seguem a política comunitária existente. Não são enviadas imagens completas nem credenciais do Tibia. O hash serve para deduplicação, não como prova de autenticidade da imagem. O coletor ainda recebe imagens já capturadas; não controla o cliente do jogo.
