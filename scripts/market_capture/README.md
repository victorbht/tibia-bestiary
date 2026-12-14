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

Capturas de 1920×1080 do cliente macOS em inglês, com Sell Offers acima de Buy Offers, colunas Piece Price visíveis, lista de itens à esquerda e Create Offer abaixo. O reconhecimento e a API aceitam TC, Gold Token, Silver Token e os 574 materiais de weekly tasks e imbuements, além dos seis scrolls Basic/Powerful de Void, Vampirism e Strike. Os três ativos foram conferidos em capturas reais; os materiais estão em validação experimental por lotes. A região de nomes com baixo contraste é lida novamente ampliada; o texto da busca não é usado para presumir qual item está selecionado.

O parser identifica os cabeçalhos pelas posições, usa apenas células da coluna Piece Price e não confunde Amount ou Total Price com preço unitário. Lê apenas a primeira linha da coluna Piece Price de cada lado: venda com ordenação crescente e compra com ordenação decrescente. Não procura mínimos ou máximos em linhas inferiores. Não garante o melhor preço de todo o Market: é preciso conferir ordenação e rolagem. A primeira linha ilegível ou de baixa confiança exige revisão; linhas inferiores não bloqueiam a cotação; o índice do OCR não é uma probabilidade de acerto.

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

## Lista de alvos e controle de rodadas

`queue.py` gerencia a lista de materiais já catalogados de Weekly/Delivery Tasks e imbuements, sem consultar o cliente e sem publicar preços. O catálogo atual reúne 580 itens únicos (503 weekly, 78 no grupo imbuement incluindo seis scrolls, um material em comum entre weekly e imbuement). Não é uma lista de tasks ativas do personagem nem uma validação nova das fontes. TC/GT/ST não entram nesta fila de materiais.

Exportar lista JSON e planilha CSV:

    python3 scripts/market_capture/queue.py export --output ./market-targets

Iniciar uma rodada com até 20 materiais de imbuement:

    python3 scripts/market_capture/queue.py start --limit 20 --group imbuement

A lista une grupos sem duplicação, prioriza itens nunca concluídos e depois os consultados há mais tempo. Entre itens igualmente recentes, favorece os dois grupos, depois imbuements e weekly. Uma consulta com falha não fica repetindo à frente dos itens ainda não tentados. O histórico de consulta é próprio do mundo informado (`--world Deslumbra` antes do subcomando). Só uma rodada pode estar aberta por mundo.

Registrar a consulta de um item selecionado (tempo medido em segundos):

    python3 scripts/market_capture/queue.py record "Wyrm Scale" --status success --seconds 12

Use `review` para leitura que exige conferência e `failed` para falha. Esses estados são do trabalho de consulta, não comprovam envio ou publicação de uma cotação. No fluxo de materiais do atalho, os resultados de consulta são preenchidos automaticamente; o leitor isolado não altera a fila. Resultados já registrados não são sobrescritos por repetição. Consultas bem-sucedidas são usadas para ordenar a próxima rodada; falhas/revisões permanecem elegíveis.

Consultar o próximo item, contadores, tempos e rodadas recentes:

    python3 scripts/market_capture/queue.py status

Finalizar a rodada, inclusive se interrompida:

    python3 scripts/market_capture/queue.py finish

As pendências são preservadas na rodada encerrada e continuam elegíveis para uma próxima rodada. O histórico fica em `market-collector.db` local (ignorado pelo Git). Use `--db /caminho/arquivo.db` para separar coletores e não exponha esse banco em pasta pública.

Para limitar por tempo, acrescente `--max-minutes` ao início da rodada. Sem medições anteriores, informe uma hipótese explicitamente:

    python3 scripts/market_capture/queue.py --seconds-per-item 10 start --limit 50 --max-minutes 5

Neste exemplo serão selecionados até 30 itens. O limite de tempo é uma estimativa de capacidade, não um cronômetro que controla ou interrompe o jogo. Com medições disponíveis, usa a mediana dos últimos 100 tempos registrados naquele mundo, incluindo tentativas com falha/revisão; a hipótese inicial deixa de ser usada. O tempo decorrido da rodada inclui pausas e é exibido separadamente da soma dos tempos informados. Não há estimativa de duração sem hipótese ou medição.

A título de simulação, 580 itens a 10 segundos cada levam 1h36min40s; isso não é um benchmark. Os tempos reais passam a ser medidos nas rodadas do atalho. O reconhecimento e a API usam o mesmo catálogo fechado de materiais. A inclusão no catálogo não garante a leitura de todos os nomes na interface: nomes truncados e primeiras ofertas ilegíveis continuam pendentes. A fila não agenda execuções.

## Leitura contínua — sem selecionar arquivos

Abra `Iniciar Leitor Market.command` na Mesa, ou execute:

    python3 scripts/market_capture/watch.py

O leitor cria e acompanha `~/Desktop/capturas-market` e mantém os resultados em `~/Desktop/market-preview-auto`. No seletor de captura do macOS, escolha salvar nessa pasta. Cada PNG/JPEG novo é processado após permanecer estável por duas verificações (intervalo de 2 segundos). Os arquivos que já estiverem na pasta também são considerados. Não é necessário selecionar nomes no Terminal ou reiniciar o comando para cada imagem.

Abra `~/Desktop/market-preview-auto/preview.html`: a página atualiza a cada 5 segundos enquanto estiver aberta. Mostra as últimas 200 leituras; o banco local preserva todo o histórico. `review.json` lista as leituras pendentes desse recorte. O leitor compila o reconhecimento uma vez ao iniciar, em vez de recompilar para cada captura. Arquivos idênticos não são relidos, mesmo renomeados ou após reiniciar. Arquivos de leitura inválida ficam para revisão, sem tentativas infinitas. Arquivos maiores que 30 MB e links simbólicos são ignorados.

Ctrl+C encerra o leitor e preserva o histórico. A pasta de resultados é vinculada à pasta de entrada, mundo e fuso para evitar mistura de cotações. Use outra saída para outro mundo:

    python3 scripts/market_capture/watch.py /caminho/capturas \
      --world Antica --output /caminho/resultados-antica

Sem --apply, este modo faz apenas leitura local. Com --apply, envia automaticamente as leituras válidas pela API, sem selecionar itens ou fazer screenshots no jogo. Aceita os três ativos e os materiais do catálogo habilitado. Nenhuma alteração na configuração global de screenshots do macOS é feita automaticamente.

## Consulta dos itens dentro do cliente — experimental

`client.py` agora pesquisa nomes no Market, localiza e clica no resultado com o nome exato e salva uma imagem completa da janela quando o nome daquela linha confere com o alvo. A rodada é iniciada pelo operador e termina por quantidade ou duração. Não cria/aceita ofertas, não faz login, não desloga, não executa anti-inatividade e não possui mecanismos de ocultação. A consulta dos três ativos já foi validada pelo operador no cliente real. Os materiais estão em validação experimental; os testes automatizados usam cliente simulado e evidências OCR de referência. Não há garantia de compatibilidade com regras ou mecanismos de detecção do jogo.

Na Mesa, abra **Consultar Market.command**. O atalho pede a seleção de um mundo autorizado antes de cada rodada, com opções para os três ativos e lotes de materiais. Primeiro escolha **1 — Calibrar**; depois, em outra execução, **2 — Consultar**. A opção 3 mostra o plano sem enviar comandos ao cliente.

Antes da calibração, abra o Market com um item selecionado e os blocos Sell Offers, Buy Offers e Create Offer visíveis. O Terminal precisa de permissão de **Acessibilidade** e **Gravação de Tela** em Ajustes do Sistema → Privacidade e Segurança. Se o sistema negar o acesso, conceda a permissão e execute novamente; ela não é concedida pelo programa.

A calibração pede dois pontos. Para cada um, pressione Enter no Terminal, volte ao Tibia e, em até cinco segundos, posicione o mouse sobre:

1. o centro do campo de texto Search;
2. o centro da primeira linha da lista Items, ao lado do sprite, onde o resultado será selecionado.

Não clique em Accept ou Create. O programa só aceita pontos na coluna esquerda, fora dos controles de oferta. Depois de cada contagem, volte ao Terminal para continuar. O arquivo `~/Desktop/market-client.json` registra as coordenadas e a geometria da janela. Se mover ou redimensionar a janela, trocar a escala/interface ou mudar a disposição do Market, calibre novamente. Mudanças internas que preservem o tamanho da janela também exigem nova calibração.

Comandos equivalentes:

    python3 scripts/market_capture/client.py plan
    python3 scripts/market_capture/client.py calibrate
    python3 scripts/market_capture/client.py run

Após iniciar uma rodada, há cinco segundos para voltar ao Tibia. Mantenha o Market aberto. Trocar de aplicativo interrompe a rodada; não há retomada automática. Ctrl+C também encerra. Um arquivo chamado `STOP` na pasta de saída interrompe a próxima etapa; remova-o antes de iniciar outra rodada. Apenas um controlador pode ser aberto por usuário de macOS.

As capturas completas e verificadas entram em `~/Desktop/capturas-market`, a mesma pasta do leitor contínuo. O nome inclui data/hora reais da observação no fuso configurado. `client-run.json` informa itens capturados, pendências, motivo de parada e tempos medidos. Imagens de seleção incorreta ficam fora da pasta observada. A associação de pasta/mundo/fuso é preservada em `.market-client-context.json`; use outra pasta para outro mundo. O leitor contínuo interrompe o processamento caso essa associação não confira.

Para consultar materiais da lista de alvos:

    python3 scripts/market_capture/queue.py export --output ./market-targets
    python3 scripts/market_capture/client.py plan --items ./market-targets/targets.json --limit 20
    python3 scripts/market_capture/client.py run --items ./market-targets/targets.json --limit 20 --max-minutes 5

`--settle 2` define uma espera fixa de dois segundos após a busca e após a seleção, antes de verificar o resultado. Pode ser aumentado para conexões lentas. O limite de duração é conferido entre etapas; uma leitura em andamento pode levar até o timeout do OCR para terminar. A rodada não percorre páginas/rolagens nem garante o melhor preço global.

A pesquisa, o reconhecimento e a API aceitam a lista fechada de materiais. `client.py` isolado somente captura imagens; o fluxo `material_workflow.py` registra os resultados na fila e aciona o leitor/remetente. Uma captura confirmada não comprova publicação: consulte `delivery.json` para envios e revisões. Nomes devem ser reconhecidos integralmente na lista de itens; o texto de Search não substitui essa confirmação.

### Intervalos entre consultas

A rodada usa, por padrão, uma pausa sorteada entre **3 e 7 segundos** antes de pesquisar o próximo item. Essa pausa é adicional à espera fixa `--settle` e ao tempo do OCR. Não há pausa extra antes do primeiro item ou após o último.

    python3 scripts/market_capture/client.py run --interval-min 3 --interval-max 7

Para uma pausa fixa, informe mínimo e máximo iguais. Para desativar, use ambos em zero. Valores devem estar entre 0 e 60 segundos, com mínimo menor ou igual ao máximo. `plan` mostra a faixa sem controlar o cliente, e `client-run.json` registra as pausas sorteadas e se chegaram ao fim.

Durante a pausa, foco, janela, arquivo STOP e limite de duração continuam sendo verificados, em intervalos de até 0,25 segundo. Intervalos variáveis mudam o ritmo da rodada; não garantem camuflagem, conformidade com as regras do jogo ou proteção contra detecção pelo BattlEye.

### Quando a calibração não reconhece o Market

O aviso agora identifica o cabeçalho ausente ou ambíguo. O leitor tenta recuperar cabeçalhos com ampliação e contraste; preços numéricos não são substituídos por essas tentativas. Leituras repetidas do mesmo cabeçalho na mesma posição são agrupadas; dois painéis distintos continuam sendo rejeitados.

A calibração verifica a autorização de Gravação de Tela antes da leitura. Autorizar a abertura do `.command` não concede essa permissão. Quando ausente, o programa pede que o Terminal seja autorizado em Ajustes do Sistema → Privacidade e Segurança → Gravação de Tela. Se o macOS pedir, encerre e reabra o Terminal após mudar a permissão.

Se a leitura falhar, `~/Desktop/market-client-diagnostics` recebe `capture.png`, `ocr.json` e `report.json`. O relatório mostra qual cabeçalho não foi reconhecido e as confianças/posições encontradas. A imagem pode conter outras informações da janela do Tibia; os arquivos permanecem locais, com permissões restritas, sem envio ao tracker. Uma calibração com falha não substitui a configuração válida existente.

Para gerar um diagnóstico sem marcar os pontos e sem controlar o jogo, use a **opção 4** do atalho ou:

    python3 scripts/market_capture/client.py diagnose

Após a contagem de cinco segundos, deixe o Market em primeiro plano, com Sell Offers, Buy Offers e Create Offer visíveis. O diagnóstico não pesquisa itens, não clica, não digita e não grava uma nova calibração. Para uma análise posterior, confira a imagem local e compartilhe somente o que desejar; não há compartilhamento automático.

### Nome digitado pela metade

O controlador agora mantém cada tecla pressionada por 40 ms e aguarda 80 ms antes da próxima. Também há pequenas esperas entre focar Search, selecionar o conteúdo anterior e apagá-lo. Isso evita despejar a sequência inteira de eventos enquanto o campo ainda está atualizando a busca. São esperas para processamento da interface, sem garantia de aceitação pelo cliente ou de proteção contra detecção.

A confirmação do nome completo continua obrigatória antes de selecionar o resultado. Se a busca ou seleção falhar, a rodada guarda a última captura e o OCR em uma subpasta datada de `market-client-diagnostics`; `client-run.json` registra `failed_stage` e `diagnostic_report`. Uma busca parcial, como “Ti”, não gera uma cotação nem passa para o próximo item. Não é necessário recalibrar pontos válidos apenas para receber esse ajuste: encerre e reabra o atalho para recompilar o controlador atualizado.

### Primeira oferta de cada lado

A leitura considera somente a primeira linha visível de Piece Price em Sell Offers e Buy Offers. As listas precisam estar no início, com venda em ordem crescente e compra em ordem decrescente, para que essas linhas representem as melhores ofertas. A ordenação deve ser conferida no cliente; o OCR não a certifica lendo o restante da tabela.

Problemas em linhas inferiores não bloqueiam a leitura. A primeira linha ausente, ilegível, de baixa confiança ou com leituras divergentes permanece pendente; não há substituição pela segunda linha. A evidência informa uma linha lida por lado e zero incertezas apenas quando a primeira célula passou nas validações. Compra maior que venda continua sendo rejeitada.

Reinicie o leitor contínuo após atualizar. A versão do interpretador é registrada no cache local; imagens ainda disponíveis na pasta são reprocessadas uma vez quando essa versão muda, sem duplicar registros ou apagar o histórico. Capturas ausentes da pasta conservam o resultado anterior. Nenhum desses passos publica preços na API.

## Envio automático ao tracker

### Configuração inicial

1. No site, entre com a conta administradora e abra Administração → Coletores de mercado. Crie uma credencial limitada a Deslumbra e copie a chave mostrada uma única vez.
2. Na Mesa, abra Consultar Market.command e escolha **5 — Configurar envio automático**. Cole a chave no campo privado do Terminal (o texto não aparece). Não envie a chave pelo chat. O programa confere mundo e política de horários na API antes de salvar.
3. A chave fica no Chaves do macOS, vinculada à origem HTTPS da API. A configuração sem segredo fica em `~/Library/Application Support/TibiaTracker/market-collector.json`. O macOS pode pedir autorização para o programa acessar o Chaves.

A opção **2** agora executa consulta → captura → leitura → envio quando essa configuração está ativa. Sem configuração, continua apenas capturando e informa que o envio não foi ativado. A opção **6 — Ler e enviar capturas continuamente** acompanha a pasta de imagens e envia novas leituras válidas. Esse leitor não controla o jogo. Não mantenha dois leitores usando a mesma pasta de resultados.

Comandos equivalentes:

    python3 scripts/market_capture/configure.py --world Deslumbra
    python3 scripts/market_capture/workflow.py --world Deslumbra --limit 3
    python3 scripts/market_capture/watch.py --world Deslumbra --apply

A opção 6 também considera capturas antigas da pasta que ainda não tenham sido enviadas. A fila local registra confirmações por imagem e destino; uma nova execução não repete envios concluídos. O servidor também deduplica reenvios, inclusive se uma resposta se perder depois da gravação. Remoções administrativas não são recriadas.

### Falhas e revisão

As evidências e os preços continuam validados no servidor. Somente `status=read` é enviado automaticamente; leituras incertas ficam separadas. Preços atípicos ficam em revisão, sem `confirm_unusual` automático. Falhas de conexão/HTTP 429/5xx são repetidas com espera progressiva, até cinco minutos entre tentativas; revogação ou expiração interrompe o envio até nova configuração.

A prévia local mostra enviadas, duplicatas, pendências e revisões, com um resumo em `delivery.json`. O banco `watch.db` mantém o estado da fila sem credenciais. O token não aparece nos relatórios nem em argumentos de processos. `BESTIARY_COLLECTOR_TOKEN` continua disponível para configurações avançadas e tem prioridade sobre o Chaves.

No modo de rodada única (`--once --apply`), o leitor aguarda até 90 segundos adicionais por tentativas de envio, útil quando a hospedagem está iniciando. `--delivery-wait` ajusta esse tempo entre 0 e 300 segundos. Se terminar com pendências, elas permanecem para a próxima rodada ou para a opção 6. Manter a opção 6 aberta permite continuar tentando; encerrar o programa interrompe as tentativas locais.

### Horários

Somente coletas do sistema usam janelas alinhadas de 10 minutos no tracker. O servidor arredonda os campos de observação e criação dessas cotações, inclusive no histórico antigo. API, exportações, gráficos e detalhes informam a precisão aproximada; exemplos de rótulos são “há menos de 10 minutos” e “há cerca de 20 minutos”. Contribuições manuais dos usuários preservam seus horários exatos.

Capturas, nomes dos arquivos e prévias **locais** conservam os horários originais para conferência e deduplicação. Eles não são publicados como horários exatos. A imagem completa não é enviada à API. O coletor confirma que o servidor suporta essa política antes de iniciar o envio automático.

## Rodadas de weekly tasks e imbuements

Com o envio automático já configurado, reabra **Consultar Market.command**:

- **7:** até 10 materiais de imbuement, limite de 5 minutos.
- **8:** até 10 materiais de weekly tasks, limite de 5 minutos.
- **9:** até 20 materiais alternando os dois grupos, limite de 10 minutos.

Deixe o Market aberto e volte ao Tibia durante a contagem de cinco segundos. As permissões e a calibração existentes são reutilizadas. Nenhuma rodada começa automaticamente. A lista corresponde ao catálogo, não às tasks ativas do personagem.

Antes da primeira rodada de materiais, encerre qualquer leitor antigo com Ctrl+C. O fluxo exige servidor com `capture_catalog_version >= 2`. Um leitor contínuo atualizado pode compartilhar o trabalho; um leitor antigo, de outro mundo ou sem envio bloqueia a rodada antes de pesquisar. Sem leitor contínuo, o próprio fluxo lê e envia ao terminar.

A fila preserva os itens ainda não consultados em caso de interrupção. Repita a mesma opção para retomá-los. Ao terminar o lote, a execução seguinte seleciona itens ainda não concluídos ou consultados há mais tempo. Há uma rodada ativa por mundo. Ao escolher outro grupo, a rodada anterior é pausada; voltar ao grupo retoma os itens pendentes. Nenhum item precisa ser descartado para alternar os grupos. Itens que exigem revisão são registrados sem inventar preços; as imagens válidas anteriores à parada seguem para leitura e envio.

Relatórios separados por rodada ficam em `~/Library/Application Support/TibiaTracker/market-rounds`. O histórico da fila permanece em `market-collector.db`; o histórico de envio continua em `~/Desktop/market-preview-auto/watch.db`. Uma nova versão do parser relê as imagens uma vez, mantendo confirmações de envio e deduplicação.

Para conferir o próximo lote sem controlar o jogo nem abrir uma rodada:

    python3 scripts/market_capture/material_workflow.py --group all --limit 20 --plan

Para iniciar pelo Terminal, com a mesma contagem para voltar ao Tibia:

    python3 scripts/market_capture/material_workflow.py --group all --limit 20 --max-minutes 10

Os horários comunitários do coletor continuam aproximados em janelas de 10 minutos; as contribuições manuais preservam o horário exato.

## Vários mundos com a mesma credencial

Em Administração → Coletores de mercado, marque **Autorizar todos os mundos** ao criar uma credencial. Para uma credencial existente, use **Autorizar todos os mundos** no cartão dela: a chave, a validade e o histórico são preservados. Somente administradores podem alterar essa autorização; o computador coletor não consegue ampliar seu próprio acesso. Revogação e expiração continuam valendo. A lista global é resolvida pelo catálogo de mundos do tracker, incluindo novos mundos quando a lista for atualizada; nomes fora da lista são recusados.

No atalho **Consultar Market.command**, escolha a operação e depois o mundo pelo número ou nome na lista. Enter confirma o último mundo usado, se ele continuar autorizado. Uma rodada consulta apenas o mundo selecionado. A escolha não troca o personagem no Tibia: antes da contagem, entre no personagem do mundo correspondente e abra o Market. O mundo não é identificado pela imagem. Para coletar em outro mundo, encerre a rodada e abra o atalho novamente.

As pastas de Deslumbra continuam sendo `~/Desktop/capturas-market` e `~/Desktop/market-preview-auto`, preservando dados anteriores. Os demais mundos usam `~/Desktop/capturas-market-worlds/<mundo>` e `~/Desktop/market-preview-worlds/<mundo>`. Os nomes de pasta são minúsculos. A fila já mantém rodadas e prioridade independentes por mundo. Cada leitor acompanha apenas a pasta do mundo escolhido, inclusive ao enviar pendências.

O campo `world` na configuração local agora é apenas a preferência de seleção; a autorização efetiva sempre vem do servidor. `workflow.py`, `material_workflow.py`, `client.py` e `watch.py` aceitam `--world` e usam as mesmas pastas por mundo quando não há uma pasta explícita. A calibração geométrica da janela pode ser reutilizada se a interface não mudar.

## Retorno ao menu, seleção exata e limpeza

Ao terminar ou interromper uma ação, pressione Enter para voltar ao menu e escolher outra operação; **0** encerra o atalho. A opção 6 é contínua: Ctrl+C encerra o leitor e devolve o controle ao menu. Nenhuma consulta nova começa sem escolher a operação e o mundo.

A seleção percorre os nomes visíveis da lista de resultados, sem rolar automaticamente. Assim, Compass pode ser selecionado na segunda linha, sem ser confundido com Chargeable Compass. Nomes em duas linhas, como Broken Shamanic Staff, são lidos em conjunto. O campo Search nunca é prova de seleção. Cada captura automática recebe metadados locais com nome, posição da linha, mundo e hash da imagem; o leitor valida essa associação antes de reconhecer os preços. Arquivos antigos sem esses metadados continuam exigindo o resultado único na primeira linha.

A recuperação de uma primeira célula numérica ilegível usa recortes ampliados da mesma célula. Duas leituras precisam concordar, sem conflito com números confiáveis da leitura original. Não usa a segunda oferta como substituta e não estima valores ausentes.

Depois que o servidor confirma uma cotação como aceita ou duplicada, o leitor remove a imagem correspondente e seus metadados locais. A remoção confere o hash: arquivos alterados, links simbólicos e caminhos fora da pasta de capturas não são apagados. Cotações pendentes, preços atípicos e leituras incertas conservam as imagens para revisão. O banco de recibos e os relatórios JSON leves são preservados para evitar reenvios e permitir auditoria. Os recortes temporários do OCR são removidos ao final de cada leitura. Diagnósticos de falhas são mantidos para investigação.

O coletor exige 1 GB livre antes de iniciar e interrompe se o espaço cair abaixo da reserva durante a rodada. Falta de espaço ao salvar o relatório não transforma itens não consultados em concluídos; o envio não é iniciado nessa situação. Libere pelo menos 2 GB e retome a opção desejada.

## Central de coleta no Terminal

Reabra **Consultar Market.command** para carregar a Central. O menu separa Coletar, Acompanhar e Preparar; os atalhos 1–9 continuam disponíveis. Durante uma coleta, um bloco de orientações permanece acima da barra: mundo selecionado, abertura do Market, aviso para voltar ao Tibia, contagem de início e interrupção com Ctrl+C. Essas instruções não são tratadas como logs. Os números mostram somente os itens daquela ação; uma imagem capturada não é contada como enviada até haver recibo local confirmado pela API.

Ao terminar: **Enter** volta ao menu, **D** mostra os detalhes técnicos guardados neste computador, **F** prepara uma nova consulta somente dos itens com falha ou revisão da última rodada do mundo escolhido, e **0** encerra. Repetir falhas exige confirmar o mundo e voltar ao Tibia na contagem. Não mistura personagens ou mundos, não reinicia toda a lista e não aprova preços incertos. Consultas interrompidas ainda pendentes na fila completa continuam sendo retomadas pelas opções habituais 7–9. A repetição por F é uma ação independente; o relatório anterior permanece no histórico.

Novas opções: **10** repete as falhas; **11** tenta enviar capturas e sincronizar resumos pendentes; **12** abre o último resumo local daquele mundo. A opção 6 continua sendo um leitor de pasta, sem controle do jogo: é possível alternar janelas durante a leitura. Ctrl+C encerra os processos daquela ação e retorna ao menu. Configuração e calibração mantêm seus assistentes interativos.

Logs e resumos ficam em `~/Library/Application Support/TibiaTracker/console-runs`, com permissões restritas. O Terminal mostra etapas e indicadores; erros técnicos e JSON completos são guardados para a opção D. Sem conexão, os resumos continuam locais para tentativa posterior pela opção 11. Isso não muda o envio de preços: o remetente e sua deduplicação permanecem os mesmos. As capturas confirmadas continuam sendo removidas automaticamente.

## Monitor no tracker

Em **Administração → Monitor de coleta**, administradores acompanham as rodadas enviadas pela nova Central e a cobertura de preços por mundo/grupo. A página atualiza a cada 30 segundos e funciona em telas pequenas. Cotações das últimas 24 horas são classificadas como atualizadas; as demais aparecem como antigas ou ainda não coletadas. Essa cobertura usa os preços confirmados do sistema, inclusive os anteriores à Central. Os históricos de rodadas começam com o uso da nova Central; os relatórios antigos não são convertidos automaticamente.

Cada rodada mostra enviados, já registrados, aguardando e itens para revisar, com um motivo resumido. O andamento é informado pelo coletor; o quadro de cobertura consulta os preços efetivamente gravados. O servidor recebe somente mundo, grupo, estados e códigos de motivo: não recebe logs, caminhos de arquivos, nomes de computadores, imagens ou horários exatos. As datas das rodadas são armazenadas em janelas de 10 minutos. As contribuições manuais de preços preservam a precisão habitual. Uma chave do coletor não pode consultar o painel administrativo.

### Nomes próximos ao sprite e leituras alternativas

A região de nomes é separada da coluna do sprite/contador. Letras reconhecidas sobre o contador, como CO, não entram no nome de Tibia Coins. Para uma linha que aparece em várias passagens de OCR, o leitor conserva alternativas reais da imagem e combina linhas quebradas apenas com alinhamento compatível. O nome precisa corresponder exatamente ao catálogo; alternativas que resultem em dois nomes válidos diferentes exigem revisão. Não completa nomes a partir do texto pesquisado e não faz aproximação de letras. A opção D omite os marcadores internos `@tracker` da apresentação dos detalhes; o log local original permanece disponível para diagnóstico.


### Descartar leituras locais pendentes

Use **13 — Gerenciar / descartar leituras pendentes** na Central de Coleta.
Escolha o mundo, informe o número da leitura (ou **T** para todas) e confirme
com **S**. Enter ou qualquer outra resposta na confirmação cancela a exclusão.
Encerre primeiro o leitor contínuo com Ctrl+C. A ação funciona sem conexão e
não altera cotações já enviadas. Remove somente capturas e metadados cujo hash
continua correspondente à leitura descartada; mantém um registro local mínimo
para não reler nem enviar a mesma imagem restaurada ou renomeada. O histórico
das rodadas e os comprovantes de envios anteriores são preservados.

A versão 7 da leitura ajusta a altura da primeira linha usando os cabeçalhos
alinhados da tabela, evitando perder preços em janelas com fontes maiores.
Preços ausentes, ilegíveis ou conflitantes continuam exigindo revisão; linhas
posteriores não substituem a primeira. Reinicie leitores abertos para carregar
a atualização e use a opção 11 para reler as capturas salvas e sincronizar.


### Gerenciar pendências pelo tracker

Administradores podem abrir **Monitor de coleta → Rodadas recentes**, expandir
uma rodada e usar **Descartar** na leitura ou **Descartar pendências** na rodada.
A confirmação solicita o descarte; não indica que o arquivo já foi apagado.
O monitor mostra **Descarte aguardando coletor** até a confirmação do computador.
O leitor atualizado, aberto na opção 6 ou pela sincronização 11, consulta os
pedidos antes de ler/enviar as capturas. Reinicie leitores antigos após atualizar.
Não existe controle remoto de teclado ou do jogo por esse fluxo.

Os pedidos são restritos ao coletor, mundo, rodada e item correspondentes. O
computador reconhece a rodada pelo seu registro privado e cancela só o hash
associado à captura. Nenhum caminho, hash de imagem ou horário exato é exposto
no monitor. Uma máquina sem a rodada local não confirma a exclusão. Cotações
já enviadas são preservadas e informadas como tal. Falhas de conexão mantêm o
pedido e seu comprovante local para uma nova tentativa sem repetir a exclusão.


### Nomes longos e ausência de ofertas

A versão 8 recorta a coluna real do nome a partir dos cabeçalhos e do primeiro
texto visível, evitando cortar palavras ou incluir o contador do sprite. O OCR
dessa área pode usar o catálogo fechado completo como vocabulário; o nome
pesquisado nunca completa uma leitura parcial nem identifica sozinho o item.
Os preços continuam sem correção linguística e exigem leitura numérica exata.

Tabelas sem ofertas são classificadas separadamente como **Sem ofertas visíveis**.
A ausência de texto reconhecido não basta: o leitor também verifica uma área
uniforme e escura em três colunas das primeiras linhas. A observação é enviada separadamente como liquidez; um lado vazio não recebe
preço zero nem entra na contagem de erros. Se a
imagem ou o preço forem ilegíveis, permanece **Revisar**. Reinicie leitores
abertos e use 11 para reprocessar as capturas existentes com esta versão.


### Caixas de OCR sobrepostas em nomes quebrados

A versão 9 compara as alternativas reais de cada linha ao unir nomes quebrados,
permitindo uma pequena sobreposição entre as caixas das letras. A união de todas
as alternativas podia inflar a primeira linha e separar incorretamente palavras
já reconhecidas, como “blemished” e “spawn abdomen”. A comparação continua
exigindo o nome completo do catálogo, alinhamento e proximidade entre linhas;
linhas distantes ou um nome incompleto não são completados a partir da busca.


### Continuar após uma falha individual

Uma falha ao localizar ou confirmar o nome de um item deixa somente esse item
em **Revisar**. O diagnóstico fica salvo no computador e nenhuma captura sem
validação entra na pasta de envio. A rodada consulta os itens seguintes e seu
resumo distingue os enviados dos que precisam de revisão. A opção 10 ou F
permite repetir as falhas da última rodada depois, sem repetir os acertos.

Antes de prosseguir, o coletor reconfirma foco, janela, Market, calibração,
espaço livre, limite de tempo e arquivo STOP. Falhas nessas verificações,
problemas no controle da janela e interrupção pelo operador encerram a rodada.
Um resultado ambíguo como Blood Onyx não é substituído por Blood Onyx Core.


### Scrolls e comparação de imbuements

A opção **14** consulta os seis scrolls **Basic/Powerful** de **Void, Vampirism e
Strike**. Eles também participam da fila de imbuements e da rodada mista. Uma
rodada de outro grupo é pausada e pode ser retomada sem perder o andamento.
O catálogo 3 é necessário tanto no leitor quanto no servidor. Os nomes e sprites
usam as referências existentes e https://tibia.gg/en/wiki/imbuement-scrolls.

Na calculadora online, escolha o **mundo de referência** e veja a última oferta
de venda conhecida ao lado de cada campo. O botão **Usar** aplica somente aquela
referência. Não há preenchimento automático; os preços continuam livres para
simulações. Trocar a referência não altera valores digitados nem o personagem.
Referências antigas ou com ausência posterior de ofertas recebem aviso. Ofertas
de compra não são usadas como custo de aquisição. As taxas de fabricação e a alternativa
com Gold Tokens continuam incluídas; o scroll pronto não recebe taxa do shrine.

### Disponibilidade de ofertas e filtros de preço

A API do coletor recebe **Sem ofertas de compra**, **Sem ofertas de venda** ou
**Sem ofertas dos dois lados** como observações comunitárias de liquidez. Elas
não são preços zero nem falhas de OCR. O envio exige nome confirmado, declaração
do lado comprovadamente vazio e evidência numérica de qualquer lado preenchido.
Horários do sistema continuam arredondados a 10 minutos. Após confirmação do
envio, as capturas podem ser limpas mantendo o comprovante local.

O Mercado mostra essas observações em **Lacunas de ofertas**, com filtros por
item e tipo de ausência. Uma observação posterior com ofertas substitui o estado
atual, preservando o histórico. Ausência não garante demanda nem margem de lucro.
Dados antigos não são usados como ofertas disponíveis se uma observação mais
recente indica que aquele lado está vazio. Preços atípicos continuam para revisão.

Os filtros rápidos separam **Para comprar / ofertas de venda** de **Para vender /
ofertas de compra**, cada um com altas e baixas próprias. Variação compara as duas
últimas observações do mesmo item e mundo; não representa necessariamente um dia.
