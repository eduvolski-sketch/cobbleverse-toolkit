const {test}=require('node:test'),assert=require('node:assert/strict'),{resolver}=require('../js/pokemon-images.js'),data=require('../js/pokedex-data.js');const r=resolver(data.species);
for(const name of ['0001 Bulbasaur.png','001-Bulbasaur.png','Bulbasaur.png','0001_BULBASAUR.png','arte 001 Búlbasaur final v2.PNG'])test(name,()=>assert.equal(r.identify(name,false),'bulbasaur||normal'));
for(const [name,id,form]of [['Ponyta Galar','ponyta','galar'],['Ponyta Galarian','ponyta','galar'],['Galarian Ponyta','ponyta','galar'],['Raichu Alola','raichu','alola'],['Growlithe Hisui','growlithe','hisui'],['Charizard Mega X','charizard','megax'],['Charizard Mega Y','charizard','megay'],['Venusaur Gigantamax','venusaur','gmax']])test(name,()=>assert.equal(r.identify('render 009 '+name+' imagem final',false),[id,form,'normal'].join('|')));
test('Mewtwo never resolves as Mew',()=>assert.equal(r.identify('0150 Mewtwo shiny render',false),'mewtwo||normal'));
test('Mew remains distinct',()=>assert.equal(r.identify('0151 Mew render',true),'mew||shiny'));
test('two different species ambiguous',()=>assert.equal(r.identify('Mew and Mewtwo',false),null));
test('two alternate forms ambiguous',()=>assert.equal(r.identify('Charizard Mega X Mega Y',false),null));
test('unsupported region never becomes normal',()=>assert.equal(r.identify('Bulbasaur Alola',false),null));
test('shiny word does not override folder',()=>assert.equal(r.identify('001 Bulbasaur shiny',false),'bulbasaur||normal'));
test('duplicate free-form candidates remain ambiguous',()=>{const c=r.index([{stem:'0001 Bulbasaur',file:'a.png',shiny:false},{stem:'Bulbasaur final',file:'b.png',shiny:false}]);assert.equal(c.normal,0);assert.equal(c.issues.length,2);});
test('base and alternate indexed separately',()=>{const c=r.index([{stem:'Ponyta final',id:'base',shiny:false},{stem:'Galarian Ponyta final',id:'galar',shiny:false}]);assert.equal(r.lookup(c,'ponyta','normal',false).id,'base');assert.equal(r.lookup(c,'ponyta','galarian',false).id,'galar');});

test('numeric prefix and repeated separators',()=>assert.equal(r.identify('0001--Bulbasaur--render.png',false),'bulbasaur||normal'));
