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

## Envio do sistema por API — sem personagem

Um administrador cria uma credencial de coletor limitada a Deslumbra pela [API administrativa](../../docs/market-capture-api.md). Configure-a no ambiente como `BESTIARY_COLLECTOR_TOKEN`. Não use token do jogo nem chave administrativa do Supabase. A credencial tem validade e pode ser revogada; nenhum segredo é incluído nos relatórios.

Para validar a prévia existente sem gravar:

    python3 scripts/market_capture/upload.py ./market-preview/preview.json

Para registrar após conferir mundo, preços e horário:

    python3 scripts/market_capture/upload.py ./market-preview/preview.json --apply

Os preços entram no Mercado comunitário como **Coletor do sistema**, sem personagem ou conquistas pessoais. A mesma imagem não é duplicada por reenvio, mesmo com outra credencial. Cotação retirada pelo administrador não é recriada por reenvio. HTTP 401 indica credencial inválida, expirada ou revogada; 403 indica mundo não autorizado. O uploader não segue redirecionamentos.

## Pasta → leitura → API em um comando

Coloque as capturas já feitas em uma pasta exclusiva do mundo configurado. Mantenha no nome de cada arquivo a data e a hora originais (`YYYY-MM-DD … HH.MM.SS`). O mundo não é detectado na imagem. Para ler a pasta e conferir pela API:

    python3 scripts/market_capture/collect.py ./capturas-deslumbra \
      --world Deslumbra --output ./market-preview

Acrescente `--apply` para autorizar o envio das leituras válidas. O comando processa a pasta uma vez e termina; pode ser iniciado manualmente ou chamado por outro processo. Não controla o jogo, não faz capturas nem evita desconexão.

O resultado inclui prévia HTML/JSON, `review.json` com leituras incertas, lotes de até 25 itens e `result-N.json` com as respostas da API. Somente imagens com estado `read` seguem para a API. Os horários e evidências ainda são validados no servidor. Falhas em um lote impedem sua gravação integral, sem desfazer lotes anteriores já concluídos. Retorno 2 sinaliza leituras pendentes ou falhas; retorno 0 sinaliza conclusão sem pendências. Repetir o comando é seguro contra duplicação no servidor.

Preços atípicos ficam pendentes, nunca são aprovados automaticamente pelo comando de pasta. Após conferir a diferença, envie **o lote indicado** com `upload.py --apply --confirm-unusual`. Nenhuma imagem completa é enviada, apenas valores e evidências numéricas. Hashes deduplicam arquivos; não certificam autenticidade da captura. Ordenação e rolagem continuam limitando os preços ao conteúdo visível.

Compatibilidade: `upload.py --character-id ID` mantém o modo pessoal antigo, com `BESTIARY_ACCESS_TOKEN` da sessão. Não é necessário para o coletor do sistema.
