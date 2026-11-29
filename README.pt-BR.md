# Cobbleverse Toolkit V1.6F

[English](README.md)

Toolkit independente para Windows, com interface em português brasileiro. Gera comandos, consulta uma Pokédex local, organiza projetos e lê dados salvos sem alterar os mundos. Não é um produto oficial nem endossado por Minecraft, Pokémon, Cobblemon, Modrinth ou Cobbleverse.

## Cobertura da distribuição pública

**O snapshot privado do modpack não está incluído.** A base pública contém 1.025 espécies parcialmente documentadas do Cobblemon 1.8.4, sob MPL-2.0. Nenhuma tem cobertura completa do modpack. Foram excluídos overrides do datapack Cobbleverse, variantes de outros mods, configurações locais de produção e preços predefinidos. Os dois escopos de spawn usam regras do Cobblemon base. Drops são candidatos a produção, não rendimentos comprovados de pastagem. Informe taxas medidas e preços manualmente. Veja [cobertura](docs/DATA-COVERAGE.md) e [licenças](THIRD-PARTY-NOTICES.md).

## Funcionalidades

- Editor Pokémon, exploração, comandos do mundo, favoritos e histórico contextuais.
- Pokédex e coleção, atalhos, guias de automação, infraestrutura e estimativas econômicas.
- Leitura de mundos e jogadores, monitoramento de sessões e seleção manual alternativa.
- Equipe e PC com imagens locais opcionais e tratamento de formas com viés evolutivo regional.
- Três indicadores: espécies capturadas, maior nível atual entre equipe/PC e média da equipe ativa. Valores desconhecidos não viram zero; espécies em posse são diferenciadas de capturas registradas.
- Gráficos locais e PNG restrito aos três indicadores.

![Editor vazio, sem dados pessoais](docs/screenshots/editor.png)

As capturas usam dados vazios/sintéticos e o fallback próprio, sem redistribuir artes Pokémon.

![Administração com dados sintéticos](docs/screenshots/administration-synthetic.png)

## Requisitos, instalação e utilização

Windows x64, .NET Framework 4.8 e Microsoft Edge WebView2 Runtime instalados. O pacote inclui Python 3.12.10 e bibliotecas do SDK WebView2; não exige instalar Python para executar. Após instalar os pré-requisitos, funciona offline, sem conta ou servidor externo.

Baixe o [release V1.6F](https://github.com/eduvolski-sketch/cobbleverse-toolkit/releases/tag/v1.6f), confira o SHA-256 fornecido, extraia o ZIP inteiro em uma pasta gravável e abra `CobbleverseToolkit.exe`. Mantenha as dependências e a pasta `toolkit/` juntas.  Não sobrescreva uma instalação pessoal sem backup.

No painel, selecione o mundo descoberto no Modrinth e o jogador. Atualize manualmente ou use o monitoramento. Se a descoberta falhar, selecione a pasta pela alternativa nas configurações. A leitura reflete o último salvamento do Minecraft. As ferramentas também abrem por `toolkit/index.html`; administração e catálogo automático de imagens dependem do serviço local.

Configurações, dados do navegador e snapshots ficam em `%LOCALAPPDATA%/CobbleverseToolkit`. O aplicativo reutiliza dados existentes nesse local; não é uma segunda instalação isolada por padrão. Use exportação/importação para transferir dados entre file:// e desktop, que têm armazenamentos distintos. Não compartilhe essa pasta, mundos ou exportações administrativas brutas. O serviço escuta somente `127.0.0.1`, mas não protege contra programas maliciosos no mesmo computador. Não há telemetria do Toolkit; diagnósticos/atualizações do Windows e WebView2 têm regras próprias.

## Adicionar imagens

Ao lado do executável, use `assets/pokemon/normal/` e `assets/pokemon/shiny/`, inicialmente vazias. Aceita PNG, WEBP, JPG e JPEG. Exemplos: `0001 Bulbasaur.png`, `001-BULBASAUR.webp`, `Galarian Ponyta.png` e `Charizard Mega X.png`. Ignora maiúsculas, prefixos numéricos e pontuação. Ambiguidades são informadas, sem escolha arbitrária. A pasta determina se a imagem é shiny. Formas bias confirmadas podem usar a imagem base da mesma espécie como aproximação identificada; variantes regionais verdadeiras, Mega e Gigantamax não recebem esse fallback. Clique em **Atualizar catálogo** após adicionar arquivos. O Toolkit não baixa, renomeia nem altera imagens. Cabe ao usuário obter autorização para usar ou compartilhar as artes.

## Compilação e testes

Instale Python 3.12, Node.js (para testes) e as ferramentas de compilação .NET Framework do Windows. Execute na pasta do repositório:

```powershell
python tools/prepare_dependencies.py ../deps
python desktop/build.py ../deps ../dist/Cobbleverse-Toolkit-V1.6F
node --test tests/*.test.cjs
python -m unittest discover -s reader -p "test_*.py"
python -m unittest discover -s desktop -p "test_*.py"
python -m unittest discover -s tests -p "test_*.py"
python tests/desktop-lifecycle-v16f.py ../dist/Cobbleverse-Toolkit-V1.6F/CobbleverseToolkit.exe
python tests/desktop-bias-v16f.py ../dist/Cobbleverse-Toolkit-V1.6F/CobbleverseToolkit.exe
```

A preparação baixa somente dois arquivos fixados em `dependencies.json`, confere SHA-256 e extrai as bibliotecas. O destino de compilação deve estar vazio e fora do repositório. Não há download em execução. Feche outras instâncias antes dos testes desktop. Eles usam mundos sintéticos e estado isolado; não execute os testes de inserção de imagens na distribuição pessoal. Exclua capturas/relatórios gerados dos arquivos-fonte publicados. A base legível incluída permite compilar sem o jogo. Para regenerá-la opcionalmente com seu JAR compatível: `python tools/build_public_catalog.py CAMINHO_DO_JAR .`.

## Compatibilidade e limitações

Alvo: Minecraft Java 1.21.1, Fabric, Cobbleverse 1.8.0 e Cobblemon 1.8.4; não representa garantia para toda configuração. **Multiplayer real ainda não foi homologado integralmente.** Testes desktop com mundos sintéticos não certificam comportamento no Minecraft real. Não inclui mod Fabric, escrita nos mundos, nuvem, contas ou ranking. O executável não possui assinatura digital e pode apresentar aviso do Windows SmartScreen. Pokédex parcial; links externos exigem internet. O link antigo “Fontes e cobertura” dentro da Pokédex não é servido pelo HTTP restrito; consulte `docs/DATA-COVERAGE.md` na pasta extraída.

## Créditos e relatos de problemas

Código próprio sob [MIT](LICENSE); dados derivados do Cobblemon e fixture correspondente sob MPL-2.0; tabela de tipos com aviso MIT do Pokémon Showdown. Python e componentes Microsoft mantêm suas licenças. O ZIP **não é integralmente MIT**. Consulte [avisos de terceiros](THIRD-PARTY-NOTICES.md). Marcas pertencem aos seus titulares.

Use [Issues do repositório](https://github.com/eduvolski-sketch/cobbleverse-toolkit/issues). Informe versões, passos, comportamento esperado e obtido, com exemplo sintético ou anonimizado. Não envie mundos, UUIDs reais, inventários, coordenadas, credenciais, caminhos pessoais ou logs sem revisão. Para vulnerabilidades, use o relato privado do GitHub na aba Security. Não há compromisso com atualizações periódicas.

Consulte os exemplos de [nomenclatura de imagens](docs/LOCAL-IMAGES.md): Galar, Alola, Hisui, Paldea, Mega X e Mega Y.

Fonte correspondente MPL-2.0: [catálogo legível na tag v1.6f](https://github.com/eduvolski-sketch/cobbleverse-toolkit/blob/v1.6f/js/pokedex-data.js), também incluído em `toolkit/js/pokedex-data.js`; [extrator](https://github.com/eduvolski-sketch/cobbleverse-toolkit/blob/v1.6f/tools/build_public_catalog.py).
