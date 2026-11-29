(function(root){
 'use strict';
 const controls='https://www.minecraft.net/en-us/article/minecraft-controls';
 const entries=[];
 function add(category,key,description,instructions,origin='Minecraft vanilla',status='Padrão confirmado',source=controls,warning='Pode ser remapeado ou interceptado por mods. Confira Controles.') {entries.push({category,key,description,instructions,origin,status,warning,source});}
 add('Inventário','E','Abrir inventário','Pressione durante o jogo para abrir o inventário.');
 add('Inventário','1–9','Selecionar espaço da barra','Pressione o número correspondente ao espaço desejado.');
 add('Baús e armazenamento','Botão direito','Abrir armazenamento','Mire no baú e interaja; fique com a mão livre se o item interferir.');
 add('Baús e armazenamento','Shift + clique esquerdo','Transferir pilha','No baú aberto, clique na pilha segurando Shift.','Minecraft vanilla','Confirmado','https://bugs.mojang.com/browse/MC-264933','Interfaces de mods podem tratar a transferência de outra forma.');
 add('Fabricação de itens','Botão direito','Abrir bancada','Mire na bancada e interaja para acessar a grade de fabricação.');
 add('Movimentação','W / A / S / D','Mover personagem','Use as teclas para mover-se para frente, lados e trás.');
 add('Movimentação','Espaço','Pular','Pressione no chão para saltar.');
 add('Movimentação','Shift','Agachar','Segure durante o deslocamento.');
 add('Exploração','T','Abrir chat','Abra o chat para digitar os comandos gerados.');
 add('Exploração','TAB','Completar comando','No chat, digite /locate structure ou /locate biome e um espaço; pressione TAB.','Minecraft vanilla','Confirmado','https://www.minecraft.net/en-us/article/minecraft-commands','O contexto do chat e as permissões determinam as sugestões.');
 add('Informações e depuração','F3 + F4','Selecionar modo de jogo','Segure F3 e toque F4 para abrir o seletor; escolha antes de soltar F3.','Minecraft vanilla','Confirmado','https://www.minecraft.net/en-us/article/minecraft-snapshot-20w20a','Exige permissão; notebooks podem exigir Fn.');
 add('Cobblemon','R','Enviar Pokémon selecionado','Use durante o jogo com um Pokémon selecionado na equipe.','Cobblemon 1.8.4','Padrão confirmado','https://gitlab.com/cable-mc/cobblemon/-/blob/1.8.4/common/src/main/kotlin/com/cobblemon/mod/common/client/keybind/keybinds/PartySendBinding.kt','Pode conflitar com receitas; o modpack pode remapear R.');
 add('Visualizador de receitas','Consultar Controles','Ver receita / usos','Em Controles, procure o visualizador instalado (EMI, REI ou JEI); confira a tecla de receitas/usos. Use sobre o item no inventário.','Mod de receitas instalado','Dependente de mod / configurável','https://github.com/emilyploszaj/emi','Não há tecla confirmada para esta instalação do modpack; não presumir R/U.');
 add('Mapa e Waystones','Consultar Controles','Abrir mapa / criar marcador','Procure o nome do mod de mapa em Controles e configure a ação desejada.','Mod de mapa instalado','Dependente de mod / configurável','https://www.lumyverse.com/en/cobbleverse/other-structures/','Não presumir M, J ou B: podem estar ocupados por outros mods.');
 add('Mapa e Waystones','Botão direito (interação)','Usar uma Waystone','Interaja com uma Waystone e escolha um destino disponível na interface.','Waystones','Dependente de mod','https://modrinth.com/mod/waystones','Ativação, custos e destinos dependem da configuração; não existe tecla global garantida aqui.');
 function search(query,category=''){const norm=s=>String(s).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();return entries.filter(x=>(!category||x.category===category)&&norm(Object.values(x).join(' ')).includes(norm(query).trim()));}
 root.CobbleShortcuts={entries,search};if(typeof module!=='undefined'&&module.exports)module.exports=root.CobbleShortcuts;
})(globalThis);
