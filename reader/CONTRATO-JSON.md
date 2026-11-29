# Contrato JSON — cobbleverse.readonly.snapshot/1.0

Objetivo: permitir que um adaptador de arquivos e um futuro exportador Fabric forneçam a mesma representação. A versão do contrato não é a versão do Toolkit ou do jogo. Schema formal: `snapshot.schema.json`. Validação sem dependências: `reader.validate(document)`.

## Envelope

| Campo | Semântica |
|---|---|
| schema_version | String exata `cobbleverse.readonly.snapshot/1.0` |
| producer | Nome, versão e adapter; `local-files` hoje, outro identificador para futuro Fabric |
| observed_at / finished_at | ISO-8601 com fuso, horário real de leitura; não LastPlayed |
| world.id | ID estável escolhido ou hash do caminho; independente do nome, seed e UUID do jogador |
| world.identity_method | `supplied` ou `canonical-path-hash` |
| world.name, minecraft_version, data_version | Campos com disponibilidade extraídos de level.dat |
| world.cobblemon_version | Versão do JAR da instalação; não prova versão usada em todos os saves antigos |
| world.storage_settings | Somente campos permitidos de configuração; credenciais Mongo não são exportadas |
| world.mod_files | Nome do JAR → versão interna observada |
| world.host_uuid | UUID do host em Data.Player quando disponível, senão null |
| consistency | Verificação dos arquivos, problemas de descoberta, limitação de atomicidade |
| sources | IDs locais, escopo world/profile, caminho relativo, formato, horário, tamanho, mtime, hash e estado |
| players | Objeto indexado pelo UUID canônico de cada jogador descoberto |

Não se usa nickname como chave. `usercache.json` só associa nomes aos UUIDs descobertos no mundo; sua lista não é usada para inventar participantes. UUIDs online/offline distintos não são unificados pelo nome.

## Disponibilidade

Cada campo extraído tem `{status, value, reason, sources}`. `available` indica valor interpretado no formato suportado; `partial` contém apenas a parte confiável e explica a lacuna; `unavailable` tem `value: null`. `sources` referencia IDs em `sources`, ou `discovery` para ambiguidade na descoberta. `reason` pode ser null.

Um array disponível vazio é diferente de null: equipe vazia é conhecida, arquivo ausente não é. Zero só é válido quando demonstrado, como Pokédex existente com speciesRecords vazio. Para os **indicadores**, qualquer status diferente de available exige value null, nunca zero ou limite inferior disfarçado de resultado completo.

## Jogador

- `uuid`, `nickname`: identidade e nome de cache quando unívoco.
- `party`, `pc`: value contém capacity (slots da equipe ou número de caixas) e pokemon. Slots e caixas são **zero-based** como o NBT. Entradas vazias não aparecem na lista.
- Pokémon normalizado: uuid, species com namespace, level, slot, box (null na equipe), form, shiny, details e status. details preserva atributos adicionais observados; não é necessário aos indicadores.
- `pokedex`: captured_species deduplicadas por espécie e records originais. Uma forma com knowledge OWNED registra a espécie como capturada. SEEN não conta. Formas adicionais não incrementam o total.
- `currently_owned_species`: lista diagnóstica de espécies atualmente na equipe/PC. Nunca substitui captured_species_count. Não é um quarto indicador de progressão.
- `administrative`: posição, dimensão, inventário, Ender Chest, nível de experiência, saúde, modo de jogo, stats, advancements e dados adicionais Cobblemon, cada qual com disponibilidade. Inventários preservam componentes 1.21.1; não se resolve todo item customizado para descrição humana.
- `player_data_source`: origem escolhida. Para o host integrado, Data.Player é preferido e comparado com playerdata. Campos divergentes são marcados parciais.

## Exatamente três indicadores

1. **captured_species_count**: tamanho do conjunto de speciesRecords com pelo menos uma forma OWNED. Não é advancementData.totalCaptureCount, que conta eventos; não é número de Pokémon em posse.
2. **current_max_level**: máximo do Level atual dos Pokémon da equipe e PC completos. Não utiliza highestLevel da Pokédex, experiência Minecraft, BackupStore ou backups. Armazenamento incompleto/duplicado ou nenhum Pokémon: null.
3. **active_party_mean_level**: soma dos níveis atuais / quantidade de slots ocupados da equipe válida. Slots vazios são ignorados, Pokémon desmaiados continuam na equipe. Equipe vazia: null (média indefinida).

Exemplo didático (não é um snapshot real), com proveniência omitida neste trecho:

```json
{"captured_species_count":{"status":"available","value":3},"current_max_level":{"status":"available","value":40},"active_party_mean_level":{"status":"available","value":20.0}}
```

## Histórico e evolução do contrato

Tabela SQLite snapshots: world, player, observed_at, fingerprint, payload. A chave é mundo/UUID/horário. payload contém versão, IDs, horário e os três indicadores com disponibilidade. Apenas a última observação de cada par é comparada; estados que retornam depois de uma mudança são novos registros. Não há interpolação nem importação de LastPlayed como histórico de progressão.

A leitura atual do banco não depende de um mod. `validate` e `save_snapshot` podem receber o mesmo envelope de outro adaptador; esse adaptador deve usar o mesmo world.id e semântica dos indicadores, além de declarar sua origem. Um produtor futuro pode informar consistência atômica apenas se realmente a garantir. Versões major desconhecidas são rejeitadas. A V1.4A não expunha endpoints. A integração opcional V1.4B está descrita abaixo; não há contas ou sincronização remota.


## Transporte local V1.4B

O contrato de snapshot e os cálculos permanecem inalterados. `reader/server.py` apenas adapta o leitor existente para HTTP em 127.0.0.1:

- `GET /api/session`: token da sessão e lista de mundos autorizados (id/name).
- `GET /api/state?world=ID`: snapshot válido anterior, prévia parcial quando não há anterior, last_success, last_attempt, status e error. Estados: unread, saved, fresh, partial, stale, error. saved não indica leitura nova.
- `POST /api/refresh`, JSON `{ "world": "ID" }`: chama snapshot/validate/save_snapshot. Exige token, Origin exata e Content-Type application/json. Leituras simultâneas retornam 409.
- `GET /api/history?world=ID`: projeção do SQLite existente: rows de player, nickname, observed_at e values contendo exatamente as três chaves de indicadores; updated_at indica a última leitura válida. Indisponibilidade é null. Não expõe equipe, espécies, inventário ou coordenadas nessa rota.

APIs de dados exigem X-Toolkit-Token. O frontend do gráfico seleciona explicitamente as três métricas e descarta o UUID antes de desenhar o Canvas. Esse transporte é opcional; o HTML anterior continua independente via file://. Um futuro adaptador pode fornecer o mesmo contrato, mas nenhum mod/exportador Fabric foi implementado.
