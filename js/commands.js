(function (root) {
  'use strict';
  const stats = [['hp','HP'],['attack','Ataque'],['defence','Defesa'],['special_attack','Ataque especial'],['special_defence','Defesa especial'],['speed','Velocidade']];
  const natures = 'hardy lonely brave adamant naughty bold docile relaxed impish lax timid hasty serious jolly naive modest mild quiet bashful rash calm gentle sassy careful quirky'.split(' ');
  const balls = 'poke great ultra master safari fast level lure heavy love friend moon sport net dive nest repeat timer luxury premier dusk heal quick cherish park dream beast'.split(' ').map(x => x + '_ball');
  const fields = ['species','level','shiny','nature','ability','gender','friendship','nickname','pokeball'];
  const present = x => x !== undefined && x !== null && String(x).trim() !== '';
  function generate(input) {
    const errors = [], tokens = [], values = {};
    const fail = (field,message) => errors.push({field,message});
    function integer(field,min,max,required=false) {
      const raw = input[field];
      if (!present(raw)) { if(required) fail(field,'Selecione o slot da equipe.'); return; }
      const str = String(raw).trim(), n = Number(str);
      if (!/^\d+$/.test(str) || !Number.isSafeInteger(n) || n < min || n > max) { fail(field,`${field}: use um inteiro entre ${min} e ${max}.`); return; }
      values[field] = n; return n;
    }
    const slot = integer('slot',1,6,true);
    integer('level',1,100); integer('friendship',0,255);
    for (const field of ['species','ability']) {
      if (!present(input[field])) continue;
      const v = String(input[field]).trim().toLowerCase();
      const pattern = field === 'species' ? /^(?:[a-z0-9_]+:)?[a-z0-9_]+$/ : /^[a-z0-9]+$/;
      if (!pattern.test(v) || v.length > 100 || v === 'random') fail(field,`${field}: informe um identificador do jogo, sem espaços.`);
      else values[field] = v;
    }
    for (const [field,allowed] of [['shiny',['true','false']],['nature',natures],['gender',['male','female','genderless']],['pokeball',balls]]) {
      if (!present(input[field])) continue;
      const v = String(input[field]);
      if (!allowed.includes(v)) fail(field,`${field}: opção inválida.`); else values[field] = v;
    }
    if (present(input.nickname)) {
      const v = String(input.nickname).trim();
      if (!/^[\p{L}\p{N}_-]{1,24}$/u.test(v)) fail('nickname','Apelido: use até 24 letras, números, hífen ou sublinhado, sem espaços.');
      else values.nickname = v;
    }
    let evTotal = 0, ivTotal = 0, ivCount = 0, evCount = 0;
    for (const [stat] of stats) {
      const iv = integer(stat+'_iv',0,31), ev = integer(stat+'_ev',0,252);
      if(iv !== undefined) { ivTotal += iv; ivCount++; }
      if(ev !== undefined) { evTotal += ev; evCount++; }
    }
    if(evTotal > 510) fail('evs','A soma dos EVs informados não pode ultrapassar 510.');
    for (const key of fields.concat(stats.flatMap(([s]) => [s+'_iv',s+'_ev']))) {
      if (values[key] !== undefined) tokens.push(`${key}=${values[key]}`);
    }
    if (!tokens.length) fail('attributes','Escolha pelo menos um atributo para editar.');
    return {command:errors.length ? '' : `/pokeedit ${slot} ${tokens.join(' ')}`,errors,evTotal,evCount,ivCount,ivPercent:ivCount ? ivTotal/(31*ivCount)*100 : null};
  }
  const api = {stats,natures,balls,fields,generate};
  root.CobbleCommands = api;
  if(typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
