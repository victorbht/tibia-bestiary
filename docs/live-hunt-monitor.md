# Monitor de Hunt Analyser (experimental)

Abra Hunts e tarefas → Monitor ao vivo. Há três layouts, salvos por conta, com fallback neste navegador. A tela auxiliar pode ser aberta antes da captura.

## Captura e XP

Autorize a captura da janela pelo navegador. Marque dois retângulos: Hunt Analyser e o painel do personagem com Experience e o número completo. Level é opcional e, quando presente, precisa conferir com a XP. A barra calcula o nível e a porcentagem a partir da XP total; não soma XP Gain à ficha salva. A leitura acompanha perdas de XP e viradas de nível. Valores não reconhecidos preservam a última leitura, indicando desatualização.

O navegador compartilha a janela inteira, mas apenas os recortes passam pelo OCR local. Não há envio ou armazenamento de imagens/textos, leitura de memória ou controle do cliente. Recursos Tesseract e modelo inglês são servidos pela própria aplicação. O build os baixa com versões e hashes fixos; não há CDN durante a captura. A primeira inicialização pode demorar por causa do modelo local.

## Limitações

Requer navegador de computador com Screen Capture API, como Chrome/Edge. A leitura depende da fonte, escala e visibilidade dos campos em inglês. O intervalo entre leituras é de cinco segundos após cada processamento; não é telemetria instantânea. A rolagem limita as criaturas observadas. Kills válidas são estimadas desde a primeira contagem vista de cada criatura, limitadas pelo Bestiary salvo no início. A demonstração é fictícia.

Uma redução nos contadores pausa o monitor para revisão. Pausar interrompe OCR, mantendo compartilhamento; Encerrar ou fechar interrompe ambos. A sessão fica apenas em memória e se perde ao recarregar. Ao encerrar, informe o intervalo real, reconheça a lista parcial e confira a importação normal antes de aplicar. Não há importação automática nem detalhes de itens capturados.

## Verificação

Testes cobrem interpretação conservadora, XP/nível, perdas, reset, contagens incrementais e revisão. Preferências isoladas por conta e remoção ao excluir conta têm testes de backend. O teste PostgreSQL verifica persistência e RLS. QA em Chrome usa vídeo sintético local para exercitar os dois recortes, OCR real, XP total, contagem incremental e encerramento da mídia. Fontes reais do jogo precisam de validação pelo usuário.
