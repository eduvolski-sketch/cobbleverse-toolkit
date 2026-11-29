const assert = require('node:assert/strict');
const {test} = require('node:test');
const C = require('../js/commands.js');
const {createStore} = require('../js/storage.js');
const {copy} = require('../js/clipboard.js');
const gen = extra => C.generate({slot:'1',...extra});
test('um atributo e ausência de atributos não selecionados',()=>assert.equal(gen({level:'50'}).command,'/pokeedit 1 level=50'));
test('vários atributos, false e zero preservados',()=>assert.equal(gen({shiny:'false',friendship:'0',hp_iv:'0',speed_ev:'252'}).command,'/pokeedit 1 shiny=false friendship=0 hp_iv=0 speed_ev=252'));
test('nomes completos dos seis atributos',()=>{const input=Object.fromEntries(C.stats.flatMap(([s])=>[[s+'_iv','31'],[s+'_ev','0']]));const r=gen(input);assert.equal(r.errors.length,0);assert.match(r.command,/special_defence_iv=31/);assert.match(r.command,/defence_ev=0/);assert.equal(r.ivPercent,100);});
test('slot obrigatório e intervalo',()=>{for(const slot of ['',0,7,-1,1.5,'1e0'])assert.equal(gen({slot,level:1}).command,'');});
test('nível inteiro de 1 a 100',()=>{for(const level of [0,101,-1,2.2,'abc','1e2'])assert.equal(gen({level}).command,'');for(const level of [1,100])assert.ok(gen({level}).command);});
test('IVs individuais 0–31',()=>{for(const [s] of C.stats)for(const v of [-1,32,1.5])assert.equal(gen({[s+'_iv']:v}).command,'');});
test('EVs individuais e total 510',()=>{assert.ok(gen({hp_ev:252,attack_ev:252,speed_ev:6}).command);assert.equal(gen({hp_ev:252,attack_ev:252,speed_ev:7}).command,'');for(const [s] of C.stats)assert.equal(gen({[s+'_ev']:253}).command,'');});
test('nenhum atributo não gera comando incompleto',()=>assert.equal(gen({}).command,''));
test('25 naturezas e enums inválidos',()=>{assert.equal(new Set(C.natures).size,25);for(const n of C.natures)assert.ok(gen({nature:n}).command);for(const key of ['nature','pokeball','shiny','gender'])assert.equal(gen({[key]:'invalido'}).command,'');});
test('apelido seguro e bloqueio de injeção de atributos',()=>{assert.match(gen({nickname:'Faísca'}).command,/nickname=Faísca/);for(const nickname of ['a shiny=true','"foo bar"','a=b','a\nb','a'.repeat(25)])assert.equal(gen({nickname}).command,'');assert.equal(gen({species:'pikachu shiny=true'}).command,'');});
test('amizade 0–255 e identificadores',()=>{assert.ok(gen({friendship:255,species:'Pikachu',ability:'static',pokeball:'poke_ball'}).command);assert.equal(gen({friendship:256}).command,'');assert.equal(gen({ability:'bad ability'}).command,'');});
test('percentual parcial não presume IVs ausentes',()=>{assert.equal(gen({hp_iv:31}).ivPercent,100);assert.equal(gen({hp_iv:31}).ivCount,1);assert.equal(gen({level:1}).ivPercent,null);});
function memory(){const map=new Map();return {getItem:k=>map.get(k)||null,setItem:(k,v)=>map.set(k,v),removeItem:k=>map.delete(k)};}
test('histórico guarda exatamente os últimos 50 e persiste',()=>{const m=memory(),s=createStore(()=>m);for(let i=1;i<=55;i++)s.record('/pokeedit 1 level='+i,{slot:1,level:i});const h=createStore(()=>m).snapshot().history;assert.equal(h.length,50);assert.equal(h[0].input.level,55);assert.equal(h[49].input.level,6);});
test('favoritos nomeados, cópia independente, exclusão e recuperação',()=>{const m=memory(),s=createStore(()=>m),i={slot:1,level:5};s.favorite('  Time A  ','/pokeedit 1 level=5',i);i.level=99;assert.equal(s.snapshot().favorites[0].input.level,5);assert.equal(createStore(()=>m).snapshot().favorites[0].name,'Time A');s.removeFavorite(0);assert.equal(s.snapshot().favorites.length,0);assert.throws(()=>s.favorite('','x',{}));});
test('LocalStorage bloqueado, cota esgotada e JSON corrompido',()=>{const s=createStore(()=>{throw Error('blocked')});s.record('/pokeedit 1 level=5',{slot:1,level:5});assert.equal(s.persistent,false);assert.equal(s.snapshot().history.length,1);const m=memory();m.setItem('cobbleverse-toolkit:v1','{broken');assert.equal(createStore(()=>m).snapshot().history.length,0);const q=memory(),a=createStore(()=>q);q.setItem=()=>{throw Error('quota')};a.favorite('A','/pokeedit 1 level=5',{slot:1,level:5});assert.equal(a.persistent,false);});
function doc(result){let removed=false;return {body:{appendChild(){}},activeElement:{focus(){}},createElement:()=>({style:{},setAttribute(){},focus(){},select(){},remove(){removed=true}}),execCommand:()=>result,get removed(){return removed}};}
test('Clipboard API bem-sucedida',async()=>{let text;assert.equal(await copy('cmd',{clipboard:{writeText:async x=>text=x}},{}),'clipboard');assert.equal(text,'cmd');});
test('fallback após rejeição e limpeza do textarea',async()=>{const d=doc(true);assert.equal(await copy('cmd',{clipboard:{writeText:async()=>{throw Error()}}},d),'fallback');assert.ok(d.removed);});
test('cópia manual quando ambos os métodos falham',async()=>assert.equal(await copy('cmd',{},doc(false)),'manual'));
