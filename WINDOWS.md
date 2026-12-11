# Tibia Bestiary para Windows

> **Versão suspensa.** O foco atual é o serviço online em https://tibiatracker.onrender.com. Não há novas publicações do executável. As instruções abaixo são históricas, para instalações existentes. A instalação do site pelo navegador (PWA) continua disponível.

1. Extraia todo o ZIP para uma pasta no computador.
2. Abra TibiaBestiary.exe. O navegador abre automaticamente.
3. Crie seu personagem em Gerenciar personagens.

Mantenha a janela do programa aberta enquanto usa o tracker. Para encerrar,
pressione Ctrl+C nessa janela. Nao abra duas instancias ao mesmo tempo.
Nao mova apenas o executavel: mantenha a pasta _internal junto dele.

Os dados ficam em %LOCALAPPDATA%\TibiaBestiaryTracker, fora da pasta do programa.
Para atualizar, encerre o programa e extraia a nova versao em outra pasta.
O progresso sera mantido. Os dez ultimos backups de inicializacao ficam em backups.
Para restaurar, encerre o programa, preserve uma copia de bestiary.db e substitua
esse arquivo pelo backup desejado. O JSON exportado e um retrato do progresso,
nao substitui o backup completo do banco.

Internet e necessaria para imagens, sincronizacoes e comparacoes com o Bazar.
O executavel nao possui assinatura digital e pode gerar aviso do Windows.

## Gerar o pacote

Execute o workflow Windows Portable na aba Actions do repositorio no GitHub.
Baixe o artefato TibiaBestiary-Windows ao final. A geracao nao publica uma release.
O catalogo distribuido contem somente criaturas e bosses, sem personagens ou hunts.
Para atualizar esse catalogo a partir da base local, execute python scripts/export_catalog.py
e revise backend/catalog.json antes de enviar ao repositorio.

O pacote precisa de validacao em Windows antes de ser compartilhado como versao final.
