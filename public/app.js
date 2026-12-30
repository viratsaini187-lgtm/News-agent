'use strict';
(function(){
const CATEGORY_STYLES={Finance:'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/70 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800/70',Education:'bg-sky-100 text-sky-800 dark:bg-sky-950/70 dark:text-sky-300 border-sky-200 dark:border-sky-800/70','Crime & Legal':'bg-rose-100 text-rose-800 dark:bg-rose-950/70 dark:text-rose-300 border-rose-200 dark:border-rose-800/70','Court Case':'bg-amber-100 text-amber-800 dark:bg-amber-950/70 dark:text-amber-300 border-amber-200 dark:border-amber-800/70',Politics:'bg-purple-100 text-purple-800 dark:bg-purple-950/70 dark:text-purple-300 border-purple-200 dark:border-purple-800/70','Tech & Science':'bg-cyan-100 text-cyan-800 dark:bg-cyan-950/70 dark:text-cyan-300 border-cyan-200 dark:border-cyan-800/70',Health:'bg-teal-100 text-teal-800 dark:bg-teal-950/70 dark:text-teal-300 border-teal-200 dark:border-teal-800/70',Sports:'bg-orange-100 text-orange-800 dark:bg-orange-950/70 dark:text-orange-300 border-orange-200 dark:border-orange-800/70',International:'bg-indigo-100 text-indigo-800 dark:bg-indigo-950/70 dark:text-indigo-300 border-indigo-200 dark:border-indigo-800/70',General:'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300 border-slate-200 dark:border-slate-700'};
const BOOKMARK_KEY='news-agent-bookmarks';
let currentDigest=null, selectedCategory='All', searchQuery='', savedOnly=false;
const $=id=>document.getElementById(id);
const columnsGrid=$('columnsGrid'), pills=$('categoryPills'), highlightsSection=$('highlightsSection'), highlightsGrid=$('highlightsGrid');
function esc(t){const d=document.createElement('div');d.textContent=t==null?'':String(t);return d.innerHTML;}
function storyId(s){return s.link||s.headline;}
function loadBookmarks(){try{return new Set(JSON.parse(localStorage.getItem(BOOKMARK_KEY)||'[]'));}catch(e){return new Set();}}
function saveBookmarks(set){localStorage.setItem(BOOKMARK_KEY,JSON.stringify([...set]));}
let bookmarks=loadBookmarks();
function updateBookmarkCount(){$('bookmarkCount').textContent='🔖 '+bookmarks.size+' saved';}
function updateThemeUI(){const d=document.documentElement.classList.contains('dark');document.querySelectorAll('.theme-icon').forEach(el=>el.textContent=d?'☀️':'🌙');const l=$('themeLabel');if(l)l.textContent=d?'Light':'Dark';}
function toggleTheme(){const d=document.documentElement.classList.toggle('dark');localStorage.setItem('news-agent-theme',d?'dark':'light');updateThemeUI();}
function matches(story){
  if(selectedCategory!=='All'&&story.category!==selectedCategory)return false;
  if(savedOnly&&!bookmarks.has(storyId(story)))return false;
  if(searchQuery){const q=searchQuery.toLowerCase();const hay=(story.headline+' '+(story.summary||'')+' '+(story.whyItMatters||'')+' '+story.source+' '+story.category).toLowerCase();if(!hay.includes(q))return false;}
  return true;
}
function categoryCounts(){const counts={All:0};const cats=(currentDigest&&currentDigest.categories)||Object.keys(CATEGORY_STYLES);cats.forEach(c=>counts[c]=0);((currentDigest&&currentDigest.columns)||[]).forEach(col=>(col.stories||[]).forEach(s=>{counts.All++;counts[s.category]=(counts[s.category]||0)+1;}));return counts;}
function renderPills(){const counts=categoryCounts();const cats=['All',...((currentDigest&&currentDigest.categories)||Object.keys(CATEGORY_STYLES))];pills.innerHTML=cats.map(cat=>{const a=selectedCategory===cat;return '<button type="button" data-category="'+esc(cat)+'" class="shrink-0 inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium border transition cursor-pointer '+(a?'bg-indigo-600 text-white border-indigo-600 shadow-sm':'bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-700')+'"><span>'+esc(cat)+'</span><span class="text-[10px] px-1.5 py-0.2 rounded-full '+(a?'bg-white/20 text-white':'bg-slate-100 dark:bg-slate-700 text-slate-500 dark:text-slate-300')+'">'+(counts[cat]||0)+'</span></button>';}).join('');pills.querySelectorAll('button[data-category]').forEach(b=>b.addEventListener('click',()=>{selectedCategory=b.getAttribute('data-category');renderPills();renderColumns();}));}
function renderHighlights(){
  const hs=(currentDigest&&currentDigest.highlights)||[];
  if(!hs.length){highlightsSection.classList.add('hidden');return;}
  highlightsSection.classList.remove('hidden');
  highlightsGrid.innerHTML=hs.map((h,i)=>{const st=CATEGORY_STYLES[h.category]||CATEGORY_STYLES.General;return '<article class="rounded-xl bg-white/10 hover:bg-white/20 border border-white/20 p-3.5 backdrop-blur transition cursor-pointer" data-highlight-headline="'+esc(h.headline)+'"><div class="flex items-center justify-between gap-2 mb-1.5"><span class="text-sm font-bold text-amber-200">#'+(i+1)+'</span><span class="inline-flex rounded-md border px-2 py-0.5 text-[11px] font-semibold '+st+'">'+esc(h.category)+'</span></div><h3 class="text-sm font-semibold leading-snug mb-1">'+esc(h.headline)+'</h3><p class="text-xs text-indigo-50/90 leading-relaxed">'+esc(h.brief||'')+'</p></article>';}).join('');
  highlightsGrid.querySelectorAll('[data-highlight-headline]').forEach(card=>card.addEventListener('click',()=>{const head=card.getAttribute('data-highlight-headline');const el=document.querySelector('[data-story-headline="'+CSS.escape(head)+'"]');if(el){el.scrollIntoView({behavior:'smooth',block:'center'});el.classList.add('ring-2','ring-amber-300');setTimeout(()=>el.classList.remove('ring-2','ring-amber-300'),1800);}else{$('searchInput').value=head.split(' ').slice(0,4).join(' ');searchQuery=$('searchInput').value;renderColumns();}}));
}
function storyCard(story){
  const st=CATEGORY_STYLES[story.category]||CATEGORY_STYLES.General;const id=storyId(story);const saved=bookmarks.has(id);
  const mins=story.readMinutes?story.readMinutes+' min read':'';
  return '<article data-story-headline="'+esc(story.headline)+'" class="rounded-xl border border-slate-200/90 dark:border-slate-800 bg-white dark:bg-slate-900 p-3.5 shadow-sm hover:shadow-md transition-shadow">'
  +'<div class="flex items-center justify-between gap-2 mb-2"><span class="inline-flex items-center rounded-md border px-2 py-0.5 text-[11px] font-semibold '+st+'">'+esc(story.category)+'</span><span class="text-[11px] text-slate-400 dark:text-slate-500">'+esc(story.publishedTimeIST||'')+'</span></div>'
  +'<h3 class="text-sm font-semibold leading-snug mb-1.5"><a class="hover:text-indigo-600 dark:hover:text-indigo-400 hover:underline" target="_blank" rel="noopener noreferrer" href="'+esc(story.link||'#')+'">'+esc(story.headline)+'</a></h3>'
  +(story.summary?'<p class="text-xs text-slate-600 dark:text-slate-300 leading-relaxed mb-2"><span class="font-semibold text-slate-800 dark:text-slate-100">What happened:</span> '+esc(story.summary)+'</p>':'')
  +(story.whyItMatters?'<p class="text-xs leading-relaxed mb-2 rounded-lg bg-amber-50 dark:bg-amber-950/30 border border-amber-100 dark:border-amber-900/50 px-2.5 py-1.5 text-amber-900 dark:text-amber-200"><span class="font-semibold">Why it matters:</span> '+esc(story.whyItMatters)+'</p>':'')
  +'<div class="flex items-center justify-between gap-2 mt-2"><div class="text-[11px] text-slate-400 dark:text-slate-500 truncate"><span>'+esc(story.source||'')+'</span>'+(mins?' · '+esc(mins):'')+'</div>'
  +'<div class="flex items-center gap-2 shrink-0"><button type="button" data-bookmark="'+esc(id)+'" class="text-[11px] font-medium px-2 py-1 rounded-md border '+(saved?'bg-amber-500 text-white border-amber-500':'border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800')+'">'+(saved?'🔖 Saved':'☆ Save')+'</button>'
  +'<a target="_blank" rel="noopener noreferrer" href="'+esc(story.link||'#')+'" class="text-[11px] font-medium text-indigo-600 dark:text-indigo-400 hover:underline">Read →</a></div></div></article>';
}
function renderColumns(){
  if(!currentDigest||!Array.isArray(currentDigest.columns)){columnsGrid.innerHTML='';return;}
  const filtering=selectedCategory!=='All'||searchQuery||savedOnly;
  columnsGrid.innerHTML=currentDigest.columns.map(col=>{
    const all=col.stories||[];const filtered=all.filter(matches);
    const body=filtered.length?filtered.map(storyCard).join(''):'<p class="text-xs text-slate-400 dark:text-slate-500 px-1 py-3">'+(filtering?'No stories match this filter here.':'No stories fetched yet — try Refresh.choices')+'</p>';
    return '<section class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-100/60 dark:bg-slate-900/50 p-3"><header class="flex items-center justify-between mb-2 px-0.5"><div><h2 class="text-sm font-bold">'+esc(col.title)+'</h2><p class="text-[11px] text-slate-500 dark:text-slate-400">'+esc(col.subtitle||'')+'</p></div><span class="text-[11px] px-2 py-0.5 rounded-full bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-500 dark:text-slate-300">'+filtered.length+' / '+all.length+(col.aiUsed?' · AI':'')+'</span></header><div class="space-y-3">'+body+'</div></section>';
  }).join('');
  columnsGrid.querySelectorAll('button[data-bookmark]').forEach(btn=>btn.addEventListener('click',()=>{
    const id=btn.getAttribute('data-bookmark');
    if(bookmarks.has(id))bookmarks.delete(id);else bookmarks.add(id);
    saveBookmarks(bookmarks);updateBookmarkCount();renderColumns();
  }));
}
function renderAll(){renderPills();renderHighlights();renderColumns();}
async function loadDigest(){
  try{const res=await fetch('/api/digest',{cache:'no-store'});currentDigest=await res.json();}catch(e){currentDigest=null;}
  const ls=$('loadingState');if(ls)ls.classList.add('hidden');
  const eb=$('emptyBanner');
  if(!currentDigest||currentDigest.empty){eb.classList.remove('hidden');eb.classList.add('flex');$('lastUpdatedText').textContent='—';$('statusBadge').textContent=currentDigest?'No briefing yet':'Offline / error';}
  else{eb.classList.add('hidden');eb.classList.remove('flex');$('lastUpdatedText').textContent=currentDigest.lastUpdatedIST||'—';const ai=currentDigest.aiConfigured;const db=currentDigest.storageBackend;$('statusBadge').textContent=(ai?'✨ AI on':'AI off')+' · '+(db==='memory'?'memory storage':'DB storage');}
  updateBookmarkCount();renderAll();
}
function openModal(){$('refreshModal').classList.remove('hidden');const saved=sessionStorage.getItem('news-cron-secret');if(saved)$('cronSecretInput').value=saved;$('cronSecretInput').focus();}
function closeModal(){$('refreshModal').classList.add('hidden');$('refreshError').classList.add('hidden');}
async function submitRefresh(e){e.preventDefault();const secret=$('cronSecretInput').value.trim();const err=$('refreshError');err.classList.add('hidden');$('submitRefreshBtn').disabled=true;$('submitRefreshBtn').textContent='Fetching news… (30–60s)';try{const res=await fetch('/api/trigger-daily-digest',{method:'POST',headers:{'Content-Type':'application/json','X-Cron-Secret':secret}});const data=await res.json();if(!res.ok)throw new Error(data.error||'Refresh failed ('+res.status+')');if($('rememberSecretCheckbox').checked)sessionStorage.setItem('news-cron-secret',secret);else sessionStorage.removeItem('news-cron-secret');closeModal();await loadDigest();}catch(ex){err.textContent=ex.message;err.classList.remove('hidden');}finally{$('submitRefreshBtn').disabled=false;$('submitRefreshBtn').textContent='Run Refresh';}}
document.addEventListener('DOMContentLoaded',()=>{
  updateThemeUI();updateBookmarkCount();
  ['themeToggle','themeToggleMobile'].forEach(id=>{const b=$(id);if(b)b.addEventListener('click',toggleTheme);});
  ['refreshBtn','refreshBtnMobile','emptyRefreshBtn'].forEach(id=>{const b=$(id);if(b)b.addEventListener('click',openModal);});
  $('closeModalBtn').addEventListener('click',closeModal);$('cancelModalBtn').addEventListener('click',closeModal);
  $('refreshModal').addEventListener('click',e=>{if(e.target===$('refreshModal'))closeModal();});
  $('refreshForm').addEventListener('submit',submitRefresh);
  const si=$('searchInput');si.addEventListener('input',()=>{searchQuery=si.value.trim();$('clearSearchBtn').classList.toggle('hidden',!si.value);renderColumns();});
  $('clearSearchBtn').addEventListener('click',()=>{si.value='';searchQuery='';$('clearSearchBtn').classList.add('hidden');renderColumns();si.focus();});
  $('savedOnlyToggle').addEventListener('change',e=>{savedOnly=e.target.checked;renderColumns();});
  loadDigest();
});
})();
