# Protótipo macOS: capturas do Market → prévia

Lê imagens já capturadas, usando Apple Vision localmente. Não inicia o Tibia, não pesquisa itens no cliente, não envia teclas ou cliques, não executa anti-inatividade e não registra preços no servidor.

## Executar

Requer macOS, Python 3.11+ e Swift nas ferramentas de desenvolvimento da Apple (`xcrun swiftc`). Na raiz do repositório:

    python3 scripts/market_capture/preview.py \
      --world Deslumbra \
      --timezone America/Sao_Paulo \
      --output ./market-preview \
      "/caminho/captura-tibia-coins.png" \
      "/caminho/captura-gold-token.png" \
      "/caminho/captura-silver-token.png"

O comando compila o leitor em uma pasta temporária e produz preview.html e preview.json. O JSON é uma prévia, não um formato de importação automática. O campo requires_confirmation continua verdadeiro mesmo quando a leitura foi reconhecida. O programa não exige credenciais de jogo ou do tracker e não faz chamadas de rede.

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

Próxima etapa: integrar a prévia ao editor do Mercado com seleção de personagem/mundo, revisão e a checagem de preço atípico já existente. A automação de interação com o cliente não faz parte deste protótipo.
