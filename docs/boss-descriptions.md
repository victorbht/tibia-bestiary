# Descrições dos bosses em português

O catálogo `backend/app/data/boss_references_pt.json` guarda snapshots públicos de referência e suas versões em português. Contém os 316 bosses atualmente cadastrados na base usada nesta preparação. Campos que não existem na fonte continuam ausentes; cobertura de tradução não significa que todos os bosses tenham uma estratégia fornecida pela fonte.

Cada entrada mantém o texto original limpo, localização, observações, estratégia, tipo de aparição, dados de combate, fonte, data da fonte e data de preparação. Nomes protegidos e valores numéricos são preservados. Foram removidas legendas e nomes de arquivos de galerias do texto corrido. Trechos pendentes foram revisados e salvos; `reviewed_fields` identifica os campos com revisão adicional, sem apresentar todas as traduções automáticas como revisão humana integral.

## Consulta pelo usuário

`GET /bosses/{id}/details` entrega a versão salva em português. O frontend realiza uma chamada e permite alternar para o original já incluído na resposta. Não chama tradutor nem disponibiliza um botão de retradução. O endpoint legado `/reference` continua disponível para o original.

Para bosses incluídos no snapshot, a consulta não depende da disponibilidade do tradutor nem da API de origem. Para nomes novos ainda não publicados, a referência pode ser consultada na API pública, mas somente traduções já persistidas no cache legado são aproveitadas; não há geração de tradução durante a requisição. Trechos pendentes são identificados e não são exibidos em inglês sob a opção Português.

O cache público `ReferenceTranslation` foi preservado sem migração de chave ou descarte dos dados existentes. Metadados e chaves ficam em `reference_language.py`, que não contém cliente de tradução. O módulo de tradução é usado somente pela manutenção.

## Manutenção fora do site

`scripts/build_boss_references.py` recebe um JSON com nomes públicos, consulta as referências e prepara traduções fora do fluxo do usuário. Não precisa de banco de personagens ou credenciais do jogo. Seu cache de fontes é um arquivo local separado; o artefato publicado contém apenas dados públicos. A tradução automática nessa etapa usa o provedor antigo, com verificações de números e termos protegidos. A revisão deve ocorrer antes de publicar uma nova versão.

    PYTHONPATH=backend backend/.venv311/bin/python scripts/build_boss_references.py /caminho/nomes.json

Entradas já publicadas são mantidas. `--retry-partial` tenta apenas campos pendentes e preserva os demais. Para atualizar a fonte ou refazer uma entrada, prepare uma cópia do catálogo para revisão com `--output` e `--sources`; não modifique o arquivo de produção automaticamente. Revise o relatório de falhas e os campos pendentes, fontes e números antes de substituir o catálogo versionado. Alterações nas mecânicas exigem nova preparação; o snapshot não promete atualização em tempo real.

Fontes originais: API pública TibiaData / TibiaWiki, com URL e data em cada entrada. O arquivo mantém os originais e a atribuição, sem utilizar dados privados de personagens, progresso ou hunts.

## Estratégias e mecânicas

A revisão de combate utiliza um guia estruturado independente do texto traduzido. Veja [a cobertura e os critérios de revisão](boss-combat-review.md). Texto ausente ou “consulte a quest” nunca é tratado como ausência de mecânica. O original continua disponível separadamente, sem substituir o guia em português.
