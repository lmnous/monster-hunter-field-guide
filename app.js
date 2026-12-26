const GAME_NAMES={MH2:'Monster Hunter 2 (Dos)',MH3:'Monster Hunter 3 (Tri)',MHWorld:'Monster Hunter: World',MHRise:'Monster Hunter Rise',MHRS:'Monster Hunter Rise: Sunbreak',MHST3:'Monster Hunter Stories 3: Twisted Reflection',MHWA:'Monster Hunter Wilds: Ascendance',MHFU:'Monster Hunter Freedom Unite',MH3U:'Monster Hunter 3 Ultimate',MH4U:'Monster Hunter 4 Ultimate',MHGU:'Monster Hunter Generations Ultimate',MHW:'Monster Hunter: World',MHWI:'Monster Hunter World: Iceborne',MHR:'Monster Hunter Rise',MHSB:'Monster Hunter Rise: Sunbreak',MHWilds:'Monster Hunter Wilds',MHOnline:'Monster Hunter Online',MHOutlanders:'Monster Hunter Outlanders',MHST:'Monster Hunter Stories',MHST2:'Monster Hunter Stories 2'};
const GAME_LOGOS={
  MH2:'assets/mh2-dos-logo.webp?v=2',
  MH3:'https://assets.stickpng.com/images/61054cfddc0b38000460084b.png',
  MHFU:'https://static.wikia.nocookie.net/monsterhunter/images/9/92/Logo-MHFU.png/revision/latest?cb=20100101125755',
  MH3U:'https://static.wikia.nocookie.net/monsterhunter/images/8/8b/Logo-MH3U.png/revision/latest/scale-to-width-down/500?cb=20120914171355',
  MH4U:'https://static.wikia.nocookie.net/monsterhunter/images/1/1f/Logo-MH4U.png/revision/latest/scale-to-width-down/500?cb=20260220174612',
  MHGU:'https://static.wikia.nocookie.net/monsterhunter/images/4/40/Logo-MHGU.png/revision/latest/scale-to-width-down/500?cb=20180613145108',
  MHW:'https://static.wikia.nocookie.net/monsterhunter/images/4/42/Logo-MHW.png/revision/latest/scale-to-width-down/500?cb=20170613042934',
  MHR:'https://static.wikia.nocookie.net/monsterhunter/images/b/b6/Logo-MHRise.png/revision/latest/scale-to-width-down/500?cb=20210110205840',
  MHWilds:'https://static.wikia.nocookie.net/monsterhunter/images/5/50/Logo-MHWilds.png/revision/latest/scale-to-width-down/500?cb=20250404185004',
  MHWA:'assets/ui/mhwa.png',
  MHOnline:'assets/ui/Logo-MHO.webp',
  MHOutlanders:'monster-hunter-outlanders-logo.png',
  MHWI:'assets/iceborne-title.png',MHSB:'assets/sunbreak-title.png',
  MHST: 'assets/mhst-title.webp',
MHST2: 'assets/mhst2-title.png',
  MHST3: 'assets/mhst3-logo.webp?v=1'
};
const ELEMENT_ICON={Fire:'fire',Water:'water',Thunder:'thunder',Ice:'ice',Dragon:'dragon'};
const CLASS_NAMES={};const GAME_ORDER=['MH2','MH3','MHFU','MH3U','MH4U','MHGU','MHW','MHWI','MHR','MHSB','MHWilds','MHWA','MHOnline','MHOutlanders','MHST','MHST2','MHST3'];const SORT_MODES=['debut','name','class'];let sortMode='debut',activeKind='large',all=[],filtered=[],largeArtworkPanEnabled=true;
const $=s=>document.querySelector(s),grid=$('#grid'),gameSelect=$('#game'),classSelect=$('#class'),gameButtons=$('#gameButtons'),kindButtons=document.querySelectorAll('.monster-kind-button');

/* Advanced filters. Habitat is deliberately conservative: only explicit
   location mentions in World/Iceborne lore are accepted as confirmed data. */
const HABITAT_NAMES=["Ancient Forest","Wildspire Waste","Coral Highlands","Rotten Vale","Elder's Recess","Hoarfrost Reach","Guiding Lands","Origin Isle","Caverns of El Dorado","Great Ravine","Everstream","Secluded Valley"];
const MONSTER_DERIVED_CACHE=new WeakMap();
const FAMILY_RECORD_CACHE=new WeakMap();
const HABITAT_CACHE=new WeakMap();
const MONSTER_BACKGROUND_BY_NAME=new Map();
for(const [imagePath,names] of Object.entries(window.MONSTER_PAGE_BACKGROUNDS||{})){
  for(const name of Array.isArray(names)?names:[]){
    const key=String(name).trim().toLocaleLowerCase();
    if(key&&!MONSTER_BACKGROUND_BY_NAME.has(key))MONSTER_BACKGROUND_BY_NAME.set(key,imagePath);
  }
}
const MONSTER_BY_NAME=new Map((window.MONSTER_DATA||[]).map(monster=>[monster.name,monster]));
function confirmedHabitats(m){
  const cached=HABITAT_CACHE.get(m);
  if(cached)return cached;
  if(!(m.title||[]).some(g=>g==="MHW"||g==="MHWI")){HABITAT_CACHE.set(m,[]);return [];}
  const text=String(m.lore||"").toLowerCase();
  const habitats=HABITAT_NAMES.filter(name=>text.includes(name.toLowerCase()));
  HABITAT_CACHE.set(m,habitats);
  return habitats;
}
function familyRecord(m){
  let record=FAMILY_RECORD_CACHE.get(m);
  if(!record){
    record=(window.MONSTER_FAMILY_DATA||{})[m.name]||{type:"base",parent:m.name,familyId:String(m.name||"").toLowerCase().replace(/[^a-z0-9]+/g,"-")};
    FAMILY_RECORD_CACHE.set(m,record);
  }
  return record;
}
function derivedMonsterData(m){
  let data=MONSTER_DERIVED_CACHE.get(m);
  if(data)return data;
  const searchFields=[pretty(m),m.name,...(m.aliases||[]),m.category||""].map(value=>String(value||"").toLocaleLowerCase());
  const firstGameOrder=Math.min(...(m.title||[]).map(g=>{const index=GAME_ORDER.indexOf(g);return index<0?GAME_ORDER.length:index}));
  data={searchFields,firstGameOrder};
  MONSTER_DERIVED_CACHE.set(m,data);
  return data;
}
function familyType(m){return familyRecord(m).type}
function selectedValues(id){const el=document.getElementById(id);return el?[...el.selectedOptions].map(o=>o.value):[]}
function setupAdvancedFilters(){
  const origin=document.getElementById("originFilter"),habitat=document.getElementById("habitatFilter");
  if(!origin||!habitat)return;
  const origins=[...new Set(all.map(m=>(m.title||[])[0]).filter(Boolean))].sort((x,y)=>GAME_ORDER.indexOf(x)-GAME_ORDER.indexOf(y));
  for(const code of origins){const opt=document.createElement("option");opt.value=code;opt.textContent=GAME_NAMES[code]||code;origin.append(opt)}
  const familySelect=document.getElementById("relatedFilter");
  const familyCounts=new Map();
  all.forEach(m=>{const f=familyRecord(m);familyCounts.set(f.familyId,(familyCounts.get(f.familyId)||0)+1)});
  [...new Set(all.map(m=>familyRecord(m)).filter(f=>familyCounts.get(f.familyId)>1).map(f=>JSON.stringify({id:f.familyId,name:f.parent})))].map(JSON.parse).sort((x,y)=>x.name.localeCompare(y.name)).forEach(f=>{const opt=document.createElement("option");opt.value=f.id;opt.textContent=f.name;familySelect.append(opt)});
  const habitats=[...new Set(all.flatMap(confirmedHabitats))].sort();
  for(const name of habitats){const opt=document.createElement("option");opt.value=name;opt.textContent=name;habitat.append(opt)}
  document.querySelectorAll(".advanced-multi").forEach(widget=>{
    const source=document.getElementById(widget.dataset.source),trigger=widget.querySelector(".advanced-multi-trigger"),menu=widget.querySelector(".advanced-multi-menu");
    const refresh=()=>{
      menu.innerHTML="";
      [...source.options].forEach(option=>{
        const row=document.createElement("label");row.className="advanced-multi-option";
        const check=document.createElement("input");check.type="checkbox";check.checked=option.selected;
        check.addEventListener("change",()=>{option.selected=check.checked;trigger.querySelector("span:first-child").textContent=[...source.selectedOptions].map(o=>o.textContent).join(", ")|| (source.id==="elementFilter"?"All elements":"All confirmed habitats");render()});
        const label=document.createElement("span");label.textContent=option.textContent;row.append(check,label);menu.append(row);
      });
      const selected=[...source.selectedOptions].map(o=>o.textContent);
      trigger.querySelector("span:first-child").textContent=selected.join(", ")||(source.id==="elementFilter"?"All elements":"All confirmed habitats");
    };
    refresh();
    trigger.addEventListener("click",()=>{const open=widget.classList.toggle("is-open");document.querySelectorAll(".advanced-multi").forEach(other=>{if(other!==widget)other.classList.remove("is-open")});trigger.setAttribute("aria-expanded",String(open))});
    widget.refresh=refresh;
  });
  ["originFilter","variantFilter","relatedFilter"].forEach(id=>document.getElementById(id).addEventListener("change",render));
  document.addEventListener("click",event=>{if(!event.target.closest(".advanced-multi"))document.querySelectorAll(".advanced-multi").forEach(w=>w.classList.remove("is-open"))});
  const toggle=document.getElementById("advancedToggle"),panel=document.getElementById("advancedPanel");
  toggle.addEventListener("click",()=>{const open=panel.hidden;panel.hidden=!open;toggle.setAttribute("aria-expanded",String(open));toggle.querySelector(".advanced-chevron").textContent=open?"−":"＋"});
  document.getElementById("clearAdvanced").addEventListener("click",()=>{
    ["originFilter","elementFilter","habitatFilter","variantFilter","relatedFilter"].forEach(id=>{const el=document.getElementById(id);if(el.multiple)[...el.options].forEach(o=>o.selected=false);else el.value=""});
    document.querySelectorAll(".advanced-multi").forEach(w=>w.refresh&&w.refresh());render();
  });
}
function applyAdvancedFilters(list){
  const origin=document.getElementById("originFilter")?.value||"";
  const elements=selectedValues("elementFilter"),habitats=selectedValues("habitatFilter");
  const family=document.getElementById("variantFilter")?.value||"";
  const related=document.getElementById("relatedFilter")?.value||"";
  return list.filter(m=>
    (!origin||(m.title||[])[0]===origin)&&
    (!elements.length||elements.some(e=>(m.weakness_elements||[]).includes(e)))&&
    (!habitats.length||habitats.some(h=>confirmedHabitats(m).includes(h)))&&
    (!family||familyType(m)===family)&&
    (!related||familyRecord(m).familyId===related)
  );
}
function updateAdvancedFilterSummary(){
  const ids=["originFilter","elementFilter","habitatFilter","variantFilter","relatedFilter"];
  const chips=document.getElementById("activeFilterChips");
  if(!chips)return;
  const entries=[];
  const origin=document.getElementById("originFilter")?.value;
  if(origin)entries.push(GAME_NAMES[origin]||origin);
  selectedValues("elementFilter").forEach(x=>entries.push(x+" weakness"));
  selectedValues("habitatFilter").forEach(x=>entries.push(x));
  const family=document.getElementById("variantFilter")?.value;
  if(family)entries.push(({base:"Base species",subspecies:"Subspecies",rare:"Rare species",variant:"Variants",deviant:"Deviants",apex:"Apex",special:"Special species",origin:"Origin species",risen:"Risen",guardian:"Guardians",radiant:"Radiant species",crossover:"Crossover"})[family]);
  const related=document.getElementById("relatedFilter")?.selectedOptions[0];if(related&&related.value)entries.push("Family: "+related.textContent);
  document.getElementById("advancedCount").textContent=entries.length+" ACTIVE";
  chips.innerHTML="";
  entries.forEach(label=>{const chip=document.createElement("span");chip.className="active-filter-chip";chip.textContent=label;chips.append(chip)});
}

function pretty(raw){return raw.name}
function matchesLarge(m){return m.kind!=='small'&&(!m.secret||classSelect.value==='Kaiju')}
const SMALL_ART_FILES=Object.fromEntries(`Altaroth|MHRS-Altaroth Render.png
Anteka|https://monsterhunterwiki.org/images/6/63/MHRS-Anteka_Render.png
Apceros|MHWorld-Apceros Render.png
Aptonoth|MHWI-Aptonoth Render.png
Baggi|MHRS-Baggi Render.png
Barnos|MHWI-Barnos Render.png
Baunos|MHWilds-Baunos Render 001.webp
Blango|MHWilds-Blango Render 001.webp
Bnahabra|MHRS-Bnahabra Render.png
Boaboa|MHWI-Boaboa Render.png
Boggi|MHRS-Boggi Render 001.webp
Bombadgy|MHRS-Bombadgy Render.png
Bulaqchi|MHWilds-Bulaqchi Render 001.webp
Bullfango|MHRS-Bullfango Render.png
Ceanataur|MHRS-Ceanataur Render 001.webp
Cephalos|2ndGen-Cephalos Render.png
Ceratonoth|MHWilds-Ceratonoth Render 001.webp
Comaqchi|MHWilds-Comaqchi Render 001.webp
Conga|MHWilds-Conga Render 001.webp
Cortos|MHWI-Cortos Render.png
Dalthydon|MHWilds-Dalthydon Render 001.webp
Delex|MHRS-Delex Render.png
Epioth|MH3U-Epioth Render 001.webpAnteka
Felyne|MHRS-Felyne Render.png
Gajalaka|MHWI-Gajalaka Render.png
Gajau|MHRS-Gajau Render.png
Gargwa|MHRS-Gargwa Render.png
Gajios|MHWilds-Gajios Render 001.webp
Gastodon|MHWI-Gastodon Render.png
Gelidron|MHWilds-Gelidron Render 001.webp
Genprey|MH4U-Genprey Render.png
Giaprey|2ndGen-Giaprey Render.png
Giggi|MH3U-Giggi Render.png
Girros|MHWI-Girros Render.png
Gowngoat|MHRS-Gowngoat Render 001.webp
Great Dracophage Bug|MHST2-Great Dracophage Bug Render.png
Great Thunderbug|MHST2-Great Thunderbug Render.png
Grimalkyne|MHWI-Grimalkyne Render.png
Guardian Seikret|MHWilds-Guardian Seikret Render 001.webp
Harpios|MHWilds-Harpios Render 001.webp
Hermitaur|MHRS-Hermitaur Render 001.webp
Hornetaur|MHWI-Hornetaur Render 001.png
Ioprey|MH4U-Ioprey Render.png
Izuchi|MHRS-Izuchi Render.png
Jaggi|MHRS-Jaggi Render.png
Jaggia|MHRS-Jaggia Render.png
Jagras|MHRS-Jagras Render.png
Kelbi|MHRS-Kelbi Render.png
Kestodon|MHRS-Kestodon Render.png
Konchu|MH4U-Konchu Render.png
Kranodath|MHWilds-Kranodath Render 001.webp
Larinoth|MHGU-Larinoth Render.png
Ludroth|MHRS-Ludroth Render.png
Maccao|MHGU-Maccao Render.png
Melynx|MHRS-Melynx Render.png
Mernos|MHWI-Mernos Render.png
Moofah|MHGU-Moofah Render.png
Mosswine|MHWI-Mosswine Render.webp
Nerscylla Hatchling|MHWilds-Nerscylla Hatchling Render 001.webp
Noios|MHWI-Noios Render.png
Piragill|MHWilds-Piragill Render 001.webp
Popo|MHRS-Popo Render.png
Porkeplume|MHWilds-Porkeplume Render 001.webp
Pyrantula|MHRS-Pyrantula Render 001.png
Rachnoid|MHRS-Rachnoid Render.png
Rafma|MHWilds-Rafma Render 001.webp
Raphinos|MHWI-Raphinos Render.png
Remobra|MHRS-Remobra Render.png
Rhenoplos|MHRS-Rhenoplos Render.png
Shakalaka|MH2-Shakalaka Render 001.png
Shamos|MHWI-Shamos Render.png
Slagtoth|MHRS-Slagtoth Render.png
Talioth|MHWilds-Talioth Render 001.webp
Uroktor|MHRS-Uroktor Render 001.webp
Velociprey|Exoprimal Velociprey Render 001.png
Vespoid|MHWilds-Vespoid Render 001.webp
Wroggi|MHRS-Wroggi Render.png
Wulg|MHWI-Wulg Render.png
Zamite|MHRS-Zamite Render.png`.split('\n').map(line=>line.trim().split('|')));
for(const [variant,base] of [['Radiant Gajau','Gajau'],['Radiant Girros','Girros'],['Radiant Hornetaur','Hornetaur'],['Radiant Jagras','Jagras'],['Radiant Kestodon','Kestodon'],['Radiant Mernos','Mernos'],['Radiant Raphinos','Raphinos'],['Radiant Shamos','Shamos'],['Radiant Vespoid','Vespoid']])SMALL_ART_FILES[variant]=SMALL_ART_FILES[base];

function artCandidates(m) {
  const file = m.kind === 'small' && SMALL_ART_FILES[m.name];

  // Preferred artwork from the existing override map
  const preferred = file
    ? [
        file.startsWith('https://')
          ? file
          : 'https://monsterhunterwiki.org/wiki/Special:FilePath/' +
            encodeURIComponent(file)
      ]
    : [];

  
// Prioritize local artwork before external URLs
const local = [
    m.art_url,
    ...(m.art_urls || [])
].filter(url =>
    typeof url === 'string' &&
    !/^https?:\/\//i.test(url)
);

const candidates = [
    ...local,
    ...preferred,
    ...(m.art_urls || []),
    m.art_url
].filter(Boolean);


  const expanded = [];

  for (const url of candidates) {
    expanded.push(url);

    // Try alternative image formats
    if (/\.webp(?:\?|#|$)/i.test(url)) {
      expanded.push(
        url.replace(/\.webp(?=\?|#|$)/i, '.png')
      );
    } else if (/\.png(?:\?|#|$)/i.test(url)) {
      expanded.push(
        url.replace(/\.png(?=\?|#|$)/i, '.webp')
      );
    }
  }

  return [...new Set(expanded)].map(imageUrl);
}

function loadArtwork(img,m,hideOnFailure=false){const urls=artCandidates(m);img.referrerPolicy='no-referrer';let i=0;img.onerror=()=>{i++;if(i<urls.length){img.src=urls[i];return}if(hideOnFailure)img.style.display='none';else img.classList.add('fallback')};if(urls.length)img.src=urls[0];else if(hideOnFailure)img.style.display='none'}
function canonicalGameCode(code){return ({MHWorld:'MHW',MHRise:'MHR',MHRS:'MHSB'}[code]||code)}
function iconUrl(m){return m.icon_url||''}
function imageUrl(url){if(!url||!/^https?:\/\//i.test(url))return url||'';if(/^https?:\/\/monsterhunterwiki\.org\/wiki\/Special:FilePath\//i.test(url))return url;return 'https://images.weserv.nl/?url='+encodeURIComponent(url.replace(/^https?:\/\//i,''))}
function setupCardParallax(){
 if(!grid||window.matchMedia('(prefers-reduced-motion: reduce)').matches)return;
 let latestPointer=null,framePending=false;
 const reset=card=>{
  const artwork=card&&card.querySelector('.monster-portrait, .endemic-artwork');
  if(!artwork)return;
  artwork.style.setProperty('--parallax-x','0px');
  artwork.style.setProperty('--parallax-y','0px');
  card.classList.remove('is-parallax-active');
 };
 grid.addEventListener('pointermove',event=>{
  if(event.pointerType!=='mouse')return;
  latestPointer={target:event.target,clientX:event.clientX,clientY:event.clientY};
  if(framePending)return;
  framePending=true;
  requestAnimationFrame(()=>{
   framePending=false;
   const current=latestPointer;
   if(!current)return;
   const target=current.target instanceof Element?current.target:null;
   const card=target&&target.closest('.card');
   if(!card||!grid.contains(card))return;
   const artwork=card.querySelector('.monster-portrait, .endemic-artwork');
   if(!artwork)return;
   const rect=card.getBoundingClientRect();
   const x=(current.clientX-(rect.left+rect.width/2))/(rect.width/2);
   const y=(current.clientY-(rect.top+rect.height/2))/(rect.height/2);
   artwork.style.setProperty('--parallax-x',`${Math.max(-1,Math.min(1,x))*10}px`);
   artwork.style.setProperty('--parallax-y',`${Math.max(-1,Math.min(1,y))*7}px`);
   card.classList.add('is-parallax-active');
  });
 });
 grid.addEventListener('pointerout',event=>{
  const target=event.target instanceof Element?event.target:null;
  const card=target&&target.closest('.card');
  if(!card||card.contains(event.relatedTarget))return;
  latestPointer=null;
  reset(card);
 });
 grid.addEventListener('pointerleave',()=>{latestPointer=null;grid.querySelectorAll('.card.is-parallax-active').forEach(reset)});
}
const ELEMENT_AURA_STYLES={Fire:'fire',Water:'water',Thunder:'thunder',Ice:'ice',Dragon:'dragon'};
function applyMonsterElementAura(card,monster){
 const elements=(monster.elements||[]).filter(element=>ELEMENT_AURA_STYLES[element]);
 if(!elements.length)return;
 card.classList.add('has-element-aura');
 card.style.setProperty('--monster-element-aura',elements.map(element=>`var(--aura-${ELEMENT_AURA_STYLES[element]})`).join(','));
 card.dataset.elements=elements.join(',');
}
function hydrate(){const rosterForFilters=all;const endemicGames=(window.ENDEMIC_LIFE_DATA||[]).flatMap(m=>[m.introduced,m.latest].filter(Boolean).map(canonicalGameCode));const games=[...new Set([...rosterForFilters.flatMap(m=>(m.title||[]).map(canonicalGameCode)),...endemicGames])];for(const g of games){const o=document.createElement('option');o.value=g;o.textContent=(GAME_NAMES[g]||g).toUpperCase();gameSelect.append(o)}for(const g of GAME_ORDER.filter(g=>games.includes(g))){const b=document.createElement('button');b.type='button';b.className='game-button';b.dataset.game=g;b.setAttribute('aria-label','Show monsters from '+(GAME_NAMES[g]||g));b.title=GAME_NAMES[g]||g;if(GAME_LOGOS[g]){const logo=document.createElement('img');logo.src=imageUrl(GAME_LOGOS[g]);logo.alt='';logo.loading='lazy';logo.onerror=()=>{b.textContent='';const t=document.createElement('span');t.className='game-button-fallback';t.textContent=GAME_NAMES[g]||g;b.append(t)};b.append(logo)}else{const t=document.createElement('span');t.className='game-button-fallback';t.textContent=GAME_NAMES[g]||g;b.append(t)}b.addEventListener('click',()=>{gameSelect.value=gameSelect.value===g?'':g;render()});gameButtons.append(b)}const cats=[...new Set(rosterForFilters.map(m=>m.category))].sort((a,b)=>(CLASS_NAMES[a]||a).localeCompare(CLASS_NAMES[b]||b));for(const c of cats){const o=document.createElement('option');o.value=c;o.textContent=(CLASS_NAMES[c]||c).toUpperCase();classSelect.append(o)}}
function render(){
 const panToggle=$('#largeArtPanToggle');if(panToggle)panToggle.hidden=activeKind!=='large';grid.classList.toggle('art-pan-enabled',largeArtworkPanEnabled);
 const q=$('#search').value.toLocaleLowerCase();
 if(activeKind==='outlanders'){
  const characters=[...(window.OUTLANDERS_CHARACTER_DATA||[])].filter(c=>!q||c.name.toLocaleLowerCase().includes(q));
  characters.sort((a,b)=>sortMode==='name'?a.name.localeCompare(b.name):0);
  grid.dataset.kind='outlanders';gameButtons.hidden=true;
  $('#count').textContent=`${characters.length} OUTLANDERS ADVENTURERS · 16 IN THE FIELD GUIDE`;
  kindButtons.forEach(b=>{const on=b.dataset.kind==='outlanders';b.classList.toggle('active',on);b.setAttribute('aria-pressed',String(on))});
  $('#empty').hidden=characters.length>0;grid.innerHTML='';const frag=document.createDocumentFragment();
  for(const character of characters){
   const card=document.createElement('article');card.className='card outlanders-card';card.setAttribute('aria-label',character.name);
   const elementIcon=character.element==='All'?'':`<span class="outlanders-element-corner"><img class="outlanders-element-icon" src="assets/element-${ELEMENT_ICON[character.element]}.svg" alt="${character.element} element" title="${character.element}"></span>`;
   const weaponIconFile={"Great Sword":"MHWI-Great_Sword_Icon_Rare_2.png","Long Sword":"MHWI-Long_Sword_Icon_Rare_2.png","Longsword":"MHWI-Long_Sword_Icon_Rare_2.png","Dual Blades":"MHWI-Dual_Blades_Icon_Rare_2.png","Hammer":"MHWI-Hammer_Icon_Rare_2.png","Lance":"MHWI-Lance_Icon_Rare_2.png","Bow":"MHWI-Bow_Icon_Rare_2.png","Heavy Bowgun":"MHWI-Heavy_Bowgun_Icon_Rare_2.png","Charge Blade":"MHWI-Charge_Blade_Icon_Rare_2.png"}[character.weapon];
   const weaponIcon=weaponIconFile?`<span class="outlanders-weapon-corner" title="${character.weapon}"><img class="outlanders-weapon-icon" src="assets/weapons/${weaponIconFile}" alt="${character.weapon}" loading="lazy" decoding="async"></span>`:'';
   const monsterRecord=character.monster?MONSTER_BY_NAME.get(character.monster):null;
   const monsterIcon=monsterRecord?.icon_url?`<span class="outlanders-monster-corner" title="Inspired by ${character.monster}"><img class="outlanders-monster-icon" src="${imageUrl(iconUrl(monsterRecord))}" alt="${character.monster} icon" loading="lazy" decoding="async"></span>`:'';
   const artSlug=character.name.toLocaleLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
   card.innerHTML=`<div class="card-img outlanders-card-art">${character.name==="Fated Adventurer"?`<img class="outlanders-character-art fated-male-card-art" src="assets/outlanders/fated-adventurer-male.webp" alt="Male Fated Adventurer artwork" loading="lazy" decoding="async" onerror="this.hidden=true">`:``}<img class="outlanders-character-art ${character.name==="Fated Adventurer"?"fated-female-card-art":""}" src="assets/outlanders/${artSlug}.webp" alt="${character.name} artwork" loading="lazy" decoding="async" onerror="this.hidden=true"><span class="outlanders-rarity">${character.rarity}</span>${monsterIcon}${weaponIcon}${elementIcon}</div><div class="card-body outlanders-card-body"><div><h3>${character.name}</h3><div class="card-sub">${character.weapon}</div></div><span class="arrow" aria-hidden="true"><svg viewBox="0 0 24 24" focusable="false"><path d="M7 17 17 7M8 7h9v9"/></svg></span></div>`;
   const artPanel=card.querySelector('.outlanders-card-art'),habitatBackground=character.monster?getMonsterPageBackground(character.monster):'assets/locations/ancient-forest.jpg';
   if(habitatBackground){artPanel.classList.add('has-habitat-background');artPanel.style.setProperty('--card-habitat-background',`url("${habitatBackground}")`)}
   card.tabIndex=0;card.setAttribute('role','button');card.setAttribute('aria-label',`Open adventurer profile for ${character.name}`);card.addEventListener('click',()=>openDetail({...character,kind:'adventurer'}));card.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();openDetail({...character,kind:'adventurer'})}});
   frag.append(card);
  }
  grid.append(frag);return;
 }

 const g=gameSelect.value,c=classSelect.value;
 if(activeKind==='endemic'){
  const entries=[...(window.ENDEMIC_LIFE_DATA||[])].filter(x=>{const games=[x.introduced,x.latest].filter(Boolean).map(canonicalGameCode);return (!g||games.includes(g))&&(!q||x.name.toLowerCase().includes(q)||x.description.toLowerCase().includes(q));});
  entries.sort((a,b)=>sortMode==='name'?a.name.localeCompare(b.name):a.name.localeCompare(b.name));
  grid.dataset.kind='endemic';
  $('#count').textContent=`${entries.length} ENDEMIC LIFE · ${g?(GAME_NAMES[g]||g).toUpperCase():'ALL GAMES'}`;
  kindButtons.forEach(b=>{const on=b.dataset.kind==='endemic';b.classList.toggle('active',on);b.setAttribute('aria-pressed',String(on))});
  $('#empty').hidden=entries.length>0;gameButtons.hidden=false;gameButtons.querySelectorAll('.game-button').forEach(b=>{const on=b.dataset.game===g;b.classList.toggle('active',on);b.setAttribute('aria-pressed',String(on))});
  grid.innerHTML='';
  const frag=document.createDocumentFragment();
  for(const item of entries){
   const card=document.createElement('article');card.className='card endemic-card';card.tabIndex=0;card.setAttribute('role','button');card.setAttribute('aria-label',`Open field note for ${item.name}`);
   const gameName=GAME_NAMES[item.introduced]||item.introduced;
   card.innerHTML=`<div class="card-img endemic-card-art">${item.artwork_url?`<img class="endemic-artwork" src="${imageUrl(item.artwork_url)}" alt="${item.name} artwork" loading="lazy">`:'<span class="endemic-placeholder">ENDEMIC LIFE</span>'}${item.icon_url?`<img class="endemic-icon-badge" src="${imageUrl(item.icon_url)}" alt="${item.name} in-game icon" loading="lazy" decoding="async">`:''}<span class="class-chip">Introduced · ${gameName}</span></div><div class="card-body"><div><h3>${item.name}</h3></div><span class="arrow" aria-hidden="true"><svg viewBox="0 0 24 24" focusable="false"><path d="M7 17 17 7M8 7h9v9"/></svg></span></div>`;
   const cardImage=card.querySelector('.card-img'),habitatBackground=getMonsterPageBackground(item.name);if(habitatBackground){cardImage.classList.add('has-habitat-background');cardImage.style.setProperty('--card-habitat-background',`url("${habitatBackground}")`)}

   const open=()=>openDetail({...item,kind:'endemic',title:[item.introduced,item.latest],lore:item.description,lore_url:'https://monsterhunterwiki.org/wiki/'+encodeURIComponent(item.name.replaceAll(' ','_'))});
   card.addEventListener('click',open);card.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();open()}});
   frag.append(card);
  }
  grid.append(frag);return;
 }
 gameButtons.hidden=false;
 const roster=all.filter(m=>activeKind==='small'?m.kind==='small':matchesLarge(m));
 filtered=applyAdvancedFilters(roster.filter(m=>(!q||derivedMonsterData(m).searchFields.some(field=>field.includes(q)))&&(!g||(m.title||[]).some(code=>canonicalGameCode(code)===g))&&(!c||m.category===c)));
 updateAdvancedFilterSummary();
 const firstGame=m=>derivedMonsterData(m).firstGameOrder;
 filtered.sort((a,b)=>sortMode==='class'?(a.category||'').localeCompare(b.category||'')||pretty(a).localeCompare(pretty(b)):sortMode==='name'?pretty(a).localeCompare(pretty(b)):firstGame(a)-firstGame(b)||pretty(a).localeCompare(pretty(b)));
 grid.dataset.kind=activeKind;
 $('#count').textContent=`${filtered.length} ${activeKind.toUpperCase()} MONSTERS · ${roster.length} IN THE FIELD GUIDE`;
 kindButtons.forEach(b=>{const on=b.dataset.kind===activeKind;b.classList.toggle('active',on);b.setAttribute('aria-pressed',String(on))});
 $('#empty').hidden=filtered.length>0;gameButtons.querySelectorAll('.game-button').forEach(b=>{const on=b.dataset.game===gameSelect.value;b.classList.toggle('active',on);b.setAttribute('aria-pressed',String(on))});
 grid.innerHTML='';const frag=document.createDocumentFragment();
 for(const m of filtered){
  const name=pretty(m),card=document.createElement('article');card.className=m.secret?'card secret-monster-card':'card';card.tabIndex=0;applyMonsterElementAura(card,m);card.setAttribute('role','button');card.setAttribute('aria-label',`Open field note for ${name}`);
  const weaknesses=(m.weakness_elements||[]).map(e=>`<img class="element-weakness-icon" src="assets/element-${ELEMENT_ICON[e]}.svg" alt="${e} weakness" title="${e} weakness">`).join('');
  card.innerHTML=`<div class="card-img"><img class="monster-portrait" loading="lazy" decoding="async" alt="${name} artwork"><span class="index">${String(m.monster_id).slice(-3).toUpperCase()}</span><span class="class-chip">${m.category||'Monster'}</span><img class="monster-icon-badge" loading="lazy" decoding="async" src="${imageUrl(iconUrl(m))}" alt="${name} in-game icon"><div class="element-weaknesses" aria-label="${name} elemental weaknesses">${weaknesses||'<span class="element-weakness-unknown" title="Elemental weakness data unavailable">?</span>'}</div></div><div class="card-body"><div><h3>${name}</h3><div class="card-sub">${m.secret?'CLASSIFIED COLLABORATION FILE':(m.title||[]).length+' GAME APPEARANCES'}</div></div><span class="arrow" aria-hidden="true"><svg viewBox="0 0 24 24" focusable="false"><path d="M7 17 17 7M8 7h9v9"/></svg></span></div>`;
  const cardImage=card.querySelector('.card-img'),habitatBackground=getMonsterPageBackground(name);if(habitatBackground){cardImage.classList.add('has-habitat-background');cardImage.style.setProperty('--card-habitat-background',`url("${habitatBackground}")`)}
  const portrait=card.querySelector('.monster-portrait'),badge=card.querySelector('.monster-icon-badge');portrait.referrerPolicy='no-referrer';let portraitIndex=0;const portraitUrls=artCandidates(m);portrait.onerror=()=>{portraitIndex++;if(portraitIndex<portraitUrls.length)portrait.src=portraitUrls[portraitIndex];else portrait.style.display='none'};if(portraitUrls.length)portrait.src=portraitUrls[0];else portrait.style.display='none';badge.onerror=()=>{badge.onerror=null;badge.style.display='none'};
  card.addEventListener('click',()=>openDetail(m));card.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();openDetail(m)}});frag.append(card);
 }
 grid.append(frag);
}

// Location backgrounds for monster detail pages.
function getMonsterPageBackground(monsterName) {
  return MONSTER_BACKGROUND_BY_NAME.get(String(monsterName||"").trim().toLocaleLowerCase())||"";
}
function setMonsterPageBackground(monsterName) {
  const dialog = document.querySelector("#detail");
  if (!dialog) return;
  const imagePath = getMonsterPageBackground(monsterName);
  if (imagePath) {
    dialog.classList.add("has-monster-page-background");
    dialog.style.setProperty("--monster-page-background", `url("${imagePath}")`);
    dialog.style.backgroundImage = `linear-gradient(180deg,rgba(5,7,6,.22) 0%,rgba(5,7,6,.48) 48%,rgba(5,7,6,.78) 100%), url("${imagePath}")`;
    dialog.style.backgroundSize = "cover";
    dialog.style.backgroundPosition = "center";
    dialog.style.backgroundRepeat = "no-repeat";
  } else {
    dialog.classList.remove("has-monster-page-background");
    dialog.style.removeProperty("--monster-page-background");
    dialog.style.removeProperty("background-image");
    dialog.style.removeProperty("background-size");
    dialog.style.removeProperty("background-position");
    dialog.style.removeProperty("background-repeat");
  }
}
function renderRelatedMonsterArtwork(monster){
  renderRelatedFieldForms(monster,false);
}
function renderRelatedEndemicLife(item){
  renderRelatedFieldForms(item,true);
}
function renderRelatedFieldForms(current,isEndemic){
  const section=$('#relatedMonsterSection'),grid=$('#relatedMonsterGrid');
  if(!section||!grid)return;
  grid.innerHTML='';
  const source=isEndemic?(window.ENDEMIC_LIFE_DATA||[]):(window.MONSTER_DATA||[]);
  const familyData=isEndemic?(window.ENDEMIC_LIFE_FAMILY_DATA||{}):null;
  const currentFamily=isEndemic?familyData[current.name]?.[0]:familyRecord(current).familyId;
  const related=source.filter(candidate=>{
    if(!candidate||candidate.name===current.name)return false;
    if(isEndemic)return !!currentFamily&&familyData[candidate.name]?.[0]===currentFamily;
    if(candidate.kind==='small')return false;
    if(candidate.secret&&classSelect.value!=='Kaiju')return false;
    const family=familyRecord(candidate);
    return currentFamily&&family.familyId===currentFamily;
  }).sort((left,right)=>left.name.localeCompare(right.name));
  const heading=section.querySelector('.related-monster-heading .detail-caption');
  const title=section.querySelector('.related-monster-heading h3');
  const intro=section.querySelector('.related-monster-intro');
  const stamp=section.querySelector('.related-monster-stamp');
  if(heading)heading.textContent=isEndemic?'ENDEMIC LIFE FAMILIES':'MONSTER LINEAGE';
  if(title)title.textContent=isEndemic?'RELATED ENDEMIC LIFE':'RELATED MONSTER FORMS';
  if(intro)intro.textContent=isEndemic?'Explore related species, rare forms, and natural variations.':'Explore subspecies, variants, and alternate forms.';
  if(stamp)stamp.textContent=isEndemic?'FIELD ECOLOGY':'FIELD ARCHIVE';
  section.setAttribute('aria-label',isEndemic?'Related endemic life':'Related monster forms');
  if(!related.length){section.hidden=true;return}
  section.hidden=false;
  const relationLabels={base:'ORIGINAL FORM',subspecies:'SUBSPECIES',variant:'VARIANT',rare:'RARE FORM',deviant:'DEVIANT',apex:'APEX FORM',risen:'RISEN FORM',radiant:'RADIANT FORM',crossover:'CROSSOVER',related:'RELATED SPECIES'};
  related.forEach((candidate,index)=>{
    const record=isEndemic?{type:familyData[candidate.name]?.[1]}:familyRecord(candidate);
    const relation=relationLabels[record.type]||'RELATED FORM';
    const button=document.createElement('button');button.type='button';button.className='related-monster-card';
    button.setAttribute('aria-label',`View ${candidate.name} details · ${relation}`);
    const stage=document.createElement('span');stage.className='related-monster-art-stage';
    const artwork=document.createElement('img');artwork.className='related-monster-artwork';artwork.alt=`${candidate.name} artwork`;artwork.loading='lazy';artwork.decoding='async';
    if(isEndemic){if(candidate.artwork_url)artwork.src=imageUrl(candidate.artwork_url);else artwork.hidden=true}
    else loadArtwork(artwork,candidate,true);
    const number=document.createElement('span');number.className='related-monster-number';number.textContent=String(index+1).padStart(2,'0');stage.append(artwork,number);
    const meta=document.createElement('span');meta.className='related-monster-meta';meta.textContent=relation;
    const label=document.createElement('span');label.className='related-monster-name';label.textContent=candidate.name;
    const action=document.createElement('span');action.className='related-monster-action';action.textContent='VIEW FIELD NOTES ↗';
    button.append(stage,meta,label,action);
    button.addEventListener('click',()=>{
      const next=isEndemic?{...candidate,kind:'endemic',title:[candidate.introduced,candidate.latest],lore:candidate.description,lore_url:'https://monsterhunterwiki.org/wiki/'+encodeURIComponent(candidate.name.replaceAll(' ','_'))}:candidate;
      $('#detail').close();requestAnimationFrame(()=>openDetail(next));
    });
    grid.append(button);
  });
}
function openDetail(m){
  if(m.kind==='adventurer'){
    const character=m,slug=character.name.toLocaleLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
    const monsterRecord=character.monster?MONSTER_BY_NAME.get(character.monster):null;
    const dialog=$('#detail'),pic=$('#detailImage'),icon=$('#detailIcon'),weaponIcon=$('#detailWeaponIcon'),holder=$('#detailGames');
    if(character.monster)setMonsterPageBackground(character.monster);
    else{
      dialog.classList.add('has-monster-page-background');
      dialog.style.setProperty('--monster-page-background','url("assets/locations/ancient-forest.jpg")');
      dialog.style.backgroundImage='linear-gradient(180deg,rgba(5,7,6,.22) 0%,rgba(5,7,6,.48) 48%,rgba(5,7,6,.78) 100%),url("assets/locations/ancient-forest.jpg")';
      dialog.style.backgroundSize='cover';dialog.style.backgroundPosition='center';dialog.style.backgroundRepeat='no-repeat';
    }
    const detailArt=document.querySelector('#detail .detail-art'),fatedPair=$('#detailOutlanderPair');
    detailArt.hidden=false;
    if(character.name==="Fated Adventurer"){
      pic.hidden=true;fatedPair.hidden=false;
      const male=$('#detailFatedMale'),female=$('#detailFatedFemale'),storyImages=$('#detailFatedStoryImages'),femaleBond=$('#detailFatedFemaleBond'),maleBond=$('#detailFatedMaleBond');
      storyImages.hidden=false;
      male.src='assets/outlanders/fated-adventurer-male.webp';male.onerror=()=>{male.hidden=true};
      female.src='assets/outlanders/fated-adventurer.webp';female.onerror=()=>{female.hidden=true};
      femaleBond.src='assets/outlanders/fated-adventurer-bond-story.webp';femaleBond.onerror=()=>{femaleBond.hidden=true};
      maleBond.src='assets/outlanders/fated-adventurer-male-bond-story.webp';maleBond.onerror=()=>{maleBond.hidden=true};
    }else{
      fatedPair.hidden=true;pic.hidden=false;pic.classList.remove('fallback');pic.alt=`${character.name} full artwork`;pic.src=`assets/outlanders/${slug}.webp`;
      pic.onerror=()=>{pic.hidden=true};
    }
    icon.hidden=!monsterRecord?.icon_url;icon.style.display=monsterRecord?.icon_url?'':'none';icon.onerror=()=>{icon.hidden=true;icon.style.display='none'};if(monsterRecord?.icon_url){icon.alt=`${character.monster} icon`;icon.src=imageUrl(iconUrl(monsterRecord))}else{icon.removeAttribute('src');icon.removeAttribute('alt')}
    const weaponIconFile={"Great Sword":"MHWI-Great_Sword_Icon_Rare_2.png","Long Sword":"MHWI-Long_Sword_Icon_Rare_2.png","Longsword":"MHWI-Long_Sword_Icon_Rare_2.png","Dual Blades":"MHWI-Dual_Blades_Icon_Rare_2.png","Hammer":"MHWI-Hammer_Icon_Rare_2.png","Lance":"MHWI-Lance_Icon_Rare_2.png","Bow":"MHWI-Bow_Icon_Rare_2.png","Heavy Bowgun":"MHWI-Heavy_Bowgun_Icon_Rare_2.png","Charge Blade":"MHWI-Charge_Blade_Icon_Rare_2.png"}[character.weapon];
    weaponIcon.hidden=!weaponIconFile;weaponIcon.style.display=weaponIconFile?'':'none';weaponIcon.onerror=()=>{weaponIcon.hidden=true;weaponIcon.style.display='none'};if(weaponIconFile){weaponIcon.src=`assets/weapons/${weaponIconFile}`;weaponIcon.alt=`${character.weapon} icon`;weaponIcon.title=character.weapon}else{weaponIcon.removeAttribute('src');weaponIcon.removeAttribute('alt');weaponIcon.removeAttribute('title')}
    $('#detailName').textContent=character.name;$('#detailJp').textContent='';
    $('#detailClass').textContent=`OUTLANDERS · ${character.rarity}`;
    const captions=document.querySelectorAll('#detail .detail-caption');
    if(captions[0])captions[0].textContent='ADVENTURER PROFILE';
    if(captions[1])captions[1].textContent='FIELD NOTES · ADVENTURER LORE';
    holder.innerHTML='';
    holder.innerHTML='';
    const loreText=$('#detailLoreText');loreText.classList.add('adventurer-lore-text');loreText.textContent=character.lore||'Adventurer lore and field notes will be added here soon.';
    const bondImage=document.querySelector('#detail .adventurer-bond-image');if(bondImage)bondImage.remove();
    const fatedStoryImages=$('#detailFatedStoryImages');if(fatedStoryImages)fatedStoryImages.hidden=character.name!=='Fated Adventurer';
    const bondSlug=character.name.toLocaleLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
    if(character.name!=='Fated Adventurer'){const image=document.createElement('img');image.className='adventurer-bond-image';image.src=`assets/outlanders/${bondSlug}-bond-story.webp`;image.alt=`${character.name} bond story artwork`;image.loading='lazy';image.decoding='async';image.onerror=()=>image.remove();loreText.insertAdjacentElement('afterend',image)}
    const source=$('#detailLoreSource');source.hidden=true;
    document.querySelector('#detail .api-credit').textContent='Monster Hunter Outlanders · Adventurer profile.';
    dialog.showModal();return;
  }
  const detailOutlanderPair=$('#detailOutlanderPair');if(detailOutlanderPair)detailOutlanderPair.hidden=true;const detailFatedStoryImages=$('#detailFatedStoryImages');if(detailFatedStoryImages)detailFatedStoryImages.hidden=true;
  const detailWeaponIcon=$('#detailWeaponIcon');if(detailWeaponIcon)detailWeaponIcon.hidden=true;
  setMonsterPageBackground(m.name || m.display_name || m.monster_name);
  const endemic=m.kind==='endemic';
  document.querySelector('#detail .detail-art').hidden=false;
  document.querySelector('#detail .api-credit').innerHTML=endemic?'Endemic life descriptions and game records: <a href="https://monsterhunterwiki.org/wiki/Endemic_Life_List" target="_blank" rel="noreferrer">Monster Hunter Wiki</a>.':'Monster notes: <a href="https://github.com/CrimsonNynja/monster-hunter-DB" target="_blank" rel="noreferrer">monster-hunter-DB</a> (MIT) · artwork from Monster Hunter Wiki.';
const name=pretty(m),pic=$('#detailImage'),icon=$('#detailIcon');$('#detailName').textContent=name;icon.alt=`${name} icon`;icon.hidden=!m.icon_url;icon.onerror=()=>{icon.hidden=true};icon.src=imageUrl(iconUrl(m));$('#detailJp').textContent='';$('#detailClass').textContent=endemic?'Endemic Life':(m.category||'Monster');pic.alt=`Full artwork of ${name}`;pic.classList.remove('fallback');if(endemic){if(m.artwork_url){pic.hidden=false;pic.src=imageUrl(m.artwork_url)}else{pic.removeAttribute('src');pic.hidden=true}}else{pic.hidden=false;loadArtwork(pic,m,false)}const holder=$('#detailGames');holder.innerHTML='';const gameCodes=[...new Set((m.title||[]).map(canonicalGameCode))];for(const g of gameCodes){const label=GAME_NAMES[g]||g;if(!GAME_LOGOS[g]){if(endemic)continue;const fallback=document.createElement('span');fallback.className='game-logo-fallback';fallback.textContent=label;holder.append(fallback);continue}const logo=document.createElement('img');logo.className='game-logo';logo.src=imageUrl(GAME_LOGOS[g]);logo.alt=label;logo.title=label;logo.loading='lazy';logo.onerror=()=>{if(endemic){logo.remove();return}const fallback=document.createElement('span');fallback.className='game-logo-fallback';fallback.textContent=label;holder.replaceChild(fallback,logo)};holder.append(logo)}const lore=$('#detailLoreText'),source=$('#detailLoreSource');lore.classList.remove('adventurer-lore-text');document.querySelector('#detail .adventurer-bond-image')?.remove();source.hidden=false;lore.textContent=m.lore||'No field note has been recorded for this monster yet.';source.href=m.lore_url||`https://monsterhunterwiki.org/wiki/${name.replaceAll(' ','_')}`;source.setAttribute('aria-label',`Read the Monster Hunter Wiki profile for ${name}`);if(endemic)renderRelatedEndemicLife(m);else renderRelatedMonsterArtwork(m);$('#detail').showModal()}
$('#search').addEventListener('input',render);gameSelect.addEventListener('change',render);classSelect.addEventListener('change',render);$('#sort').addEventListener('click',()=>{sortMode=SORT_MODES[(SORT_MODES.indexOf(sortMode)+1)%SORT_MODES.length];$('#sort').innerHTML=`${sortMode==='debut'?'DEBUT':sortMode==='name'?'A—Z':'CLASS'} <span>↕</span>`;$('#sort').title=`Change order (current: ${sortMode})`;render()});$('#largeArtPanToggle').addEventListener('click',()=>{largeArtworkPanEnabled=!largeArtworkPanEnabled;const button=$('#largeArtPanToggle');button.textContent=largeArtworkPanEnabled?'ART PAN: ON':'ART PAN: OFF';button.setAttribute('aria-pressed',String(largeArtworkPanEnabled));button.title=largeArtworkPanEnabled?'Turn off large-monster artwork pan':'Turn on large-monster artwork pan';render()});$('#detail .close').addEventListener('click',()=>$('#detail').close());$('#detail').addEventListener('click',e=>{if(e.target===$('#detail'))$('#detail').close()});document.addEventListener('keydown',e=>{if(e.key==='/'&&!['INPUT','SELECT'].includes(document.activeElement.tagName)){e.preventDefault();$('#search').focus()}});
all=[...(window.MONSTER_DATA||[]),...(window.SMALL_MONSTER_DATA||[])];initIntroMonsterShowcase();kindButtons.forEach(b=>b.addEventListener('click',()=>{activeKind=b.dataset.kind||'large';render()}));hydrate();setupAdvancedFilters();setupCardParallax();render();





// Rotating monster artwork in the roster header.
function initIntroMonsterShowcase(){
  const img=document.querySelector("#introMonsterArt");
  const label=document.querySelector("#introMonsterName");
  if(!img||!label||!Array.isArray(all)||!all.length)return;
  const entries=all
    .filter(m=>m&&!m.secret&&m.name&&(m.art_url||Array.isArray(m.art_urls)&&m.art_urls.length))
    .map(m=>({name:m.name,url:(m.art_urls||[]).find(u=>typeof u==="string"&&u.startsWith("assets/"))||m.art_url||(m.art_urls||[])[0]}))
    .filter(x=>x.url);
  if(!entries.length)return;
  // Prefer monsters with local artwork to avoid remote-image failures.
  const local=entries.filter(x=>x.url.startsWith("assets/"));
  const pool=local.length>=8?local:entries;
  let current=-1;
  const showNext=()=>{
    let next=current;
    for(let tries=0;tries<pool.length&&next===current;tries++)next=Math.floor(Math.random()*pool.length);
    current=next;
    const item=pool[current];
    const probe=new Image();
    probe.onload=()=>{
      img.classList.remove("is-visible");
      window.setTimeout(()=>{
        img.src=item.url;
        img.alt=item.name+" monster artwork";
        label.textContent=item.name.toUpperCase();
        requestAnimationFrame(()=>img.classList.add("is-visible"));
      },250);
    };
    probe.onerror=()=>{if(pool.length>1)showNext()};
    probe.src=item.url;
  };
  showNext();
  window.setInterval(showNext,6500);
}
