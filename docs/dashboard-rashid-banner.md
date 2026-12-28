# Banner do personagem e Rashid

O banner do Dashboard usa as sete artes enviadas pelo usuário, copiadas sem modificar os arquivos:

| Cidade | Imagem recebida |
|---|---|
| Liberty Bay | Foto 1 |
| Svargrond | Foto 2 |
| Ankrahmun | Foto 3 |
| Port Hope | Foto 4 |
| Darashia | Foto 5 |
| Edron | Foto 6 |
| Carlin | Foto 7 |

A escolha usa `city` e `next_reset_at` do endpoint existente `/daily-rashid`. O frontend não possui uma segunda tabela de dias da semana, nem calcula o server save a partir do fuso do navegador. A arte ilustrativa não fornece coordenadas do NPC.

`useDailyRashid` atende tanto o banner quanto a referência expandida: atualização periódica, ao retornar à aba e no vencimento indicado pelo servidor. Uma resposta anterior válida pode ser reutilizada durante falhas temporárias; depois do vencimento, a cidade deixa de ser apresentada como atual. Falhas de imagem também preservam um fundo neutro e os botões de perfil/localização. O cache guarda apenas a referência pública do NPC, sem contas ou credenciais; respostas antigas de requisições concorrentes são descartadas.

Nome, vocação, level e mundo vêm do personagem selecionado. O nome abre o mesmo perfil já acessível pelo cabeçalho; o bloco do Rashid abre Hoje em Tibia, com localização, requisito, fonte e próxima troca. A informação repetida do cabeçalho e o card separado do Rashid ficam substituídos no Dashboard; as outras páginas mantêm seus controles.

A fonte atual foi preservada. O banner permanece escuro em ambos os temas para manter contraste sobre a arte. No celular, o enquadramento usa a parte direita do cenário e uma altura menor. Apenas a imagem da cidade atual é solicitada pelo elemento de imagem; as sete artes não são incorporadas ao JavaScript como base64.

Validação: sete associações de cidade/arquivo, imagens originais, viewports de 320 a 1366 pixels, fonte herdada, perfil do personagem atual, acesso aos detalhes, troca automática no server save, vencimento, retomada após falha e imagem indisponível. O fluxo completo usa uma conta e um banco sintéticos; nenhum dado de produção é alterado.
