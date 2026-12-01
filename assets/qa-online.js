/* 온라인 질문 (QR 접수) — control.html 질문 패널
   참석자가 seminar.irkudos.co.kr/ask 로 보낸 질문을 Supabase에서 받아,
   운영자(노트북 여러 대)가 같은 목록을 보며 선택 · 순서 · 송출합니다.
   송출한 질문은 메인 스크린 M10-2가 qa_current()로 받아 표시합니다. */
(function(){
const URL_='https://zrhtqpzgubaqzsdaxhvt.supabase.co',KEY='sb_publishable_JwET6KLGmdYBkOIIttgOOQ_HEpCKLar',DOMAIN='@ops.irkudos.co.kr';
const SL={all:'전체',s1:'Session 1',s2:'Session 2',s3:'Session 3',s4:'Session 4 · 시연',demo:'Session 4 · 시연'};
const $=id=>document.getElementById(id);
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const tm=d=>{if(!d)return'';const x=new Date(d);return String(x.getHours()).padStart(2,'0')+':'+String(x.getMinutes()).padStart(2,'0');};
const lab=q=>(q.kind==='pre'?'사전':'현장')+' Q'+String(q.n).padStart(2,'0');
if(!/^(live|pick)$/.test(localStorage.getItem('qa-tab')||''))localStorage.setItem('qa-tab','live');   // 11/26 사전 질의는 메인 M10-2~12 고정 화면 — 운영 입력은 현장 질의만   // 예전 탭(접수·숨김) 값 정리
let sb=null,me=null,L=[],cur=null,tab=localStorage.getItem('qa-tab')||'live',stf=localStorage.getItem('qa-st')||'',ses='',sig='',timer=null,busy=false;
const station=()=>localStorage.getItem('qa-station')||'';
const by=()=>station()||(me||'').replace(DOMAIN,'');

function msg(t,bad){const e=$('oqmsg');e.textContent=t;e.style.color=bad?'#FF8A7A':'#7FD6A0';clearTimeout(e._t);e._t=setTimeout(()=>e.textContent='',bad?6000:2500);}
function libOk(){return typeof supabase!=='undefined'&&supabase.createClient;}

async function init(){
  if(!libOk()){$('oqlogin').hidden=true;$('oqmain').hidden=true;$('oqoff').hidden=false;return;}
  sb=sb||supabase.createClient(URL_,KEY,{auth:{persistSession:true,autoRefreshToken:true,storageKey:'qa-online-auth'}});
  const {data:{session}}=await sb.auth.getSession();
  if(!session){showLogin();return;}
  const {data:ok}=await sb.rpc('is_admin');
  if(!ok){await sb.auth.signOut();showLogin('운영자 권한이 없는 계정입니다.');return;}
  me=session.user.email;$('oqme').textContent=me.replace(DOMAIN,'');$('oqst').value=station();
  $('oqlogin').hidden=true;$('oqmain').hidden=false;$('oqoff').hidden=true;
  poll();clearInterval(timer);timer=setInterval(poll,2000);
  window.dispatchEvent(new CustomEvent('qa-auth',{detail:{me}}));
}
function showLogin(m){clearInterval(timer);$('oqlogin').hidden=false;$('oqmain').hidden=true;$('oqoff').hidden=true;$('oqlerr').textContent=m||'';}
$('oqlogin').addEventListener('submit',async e=>{e.preventDefault();if(!libOk())return;
  sb=sb||supabase.createClient(URL_,KEY,{auth:{persistSession:true,autoRefreshToken:true,storageKey:'qa-online-auth'}});
  const id=$('oqid').value.trim();$('oqlerr').textContent='로그인 중…';
  const {error}=await sb.auth.signInWithPassword({email:id.includes('@')?id:id+DOMAIN,password:$('oqpw').value});
  if(error){$('oqlerr').textContent='아이디 또는 비밀번호를 확인해 주세요.';return;}
  $('oqpw').value='';init();});
$('oqout').onclick=async()=>{clearInterval(timer);await sb.auth.signOut();me=null;showLogin();window.dispatchEvent(new CustomEvent('qa-auth',{detail:{me:null}}));};
$('oqst').onchange=e=>{localStorage.setItem('qa-station',e.target.value.trim());};

async function poll(){
  if(busy)return;busy=true;
  try{
    const [q,s]=await Promise.all([
      sb.from('live_questions').select('id,kind,n,company,name,email,session,body,who,status,ord,picked_by,shown_at,created_at,device,source_reg').order('created_at'),
      sb.from('qa_state').select('cur,updated_by,updated_at').eq('id',1).single()]);
    if(q.error)throw q.error;
    L=(q.data||[]).filter(x=>x.kind!=='pre');cur=s.data?s.data.cur:null;
    const g=JSON.stringify([L,s.data,tab,ses,stf]);
    $('oqnet').textContent='● 연결됨 '+tm(new Date());$('oqnet').style.color='#7FD6A0';
    if(g!==sig){sig=g;draw(s.data);}
  }catch(e){
    $('oqnet').textContent='● 연결 끊김 — 재시도 중';$('oqnet').style.color='#FF8A7A';
    if(e&&/JWT|401|auth/i.test(e.message||''))init();
  }
  busy=false;
}
/* 12/01 KP: 현장 질의 다운로드 — 숨김 포함 전체, 엑셀에서 바로 열리는 CSV(UTF-8 BOM) */
$('oqdl').onclick=async()=>{if(!me)return msg('로그인 후 받을 수 있습니다',true);sig='';await poll();
  const rows=L.filter(x=>x.kind!=='pre').slice().sort((a,b)=>String(a.created_at).localeCompare(String(b.created_at)));if(!rows.length)return msg('현장 질의가 없습니다',true);
  const ST={new:'접수',picked:'선택',hidden:'숨김'},dt=v=>{if(!v)return '';const d=new Date(v),p=n=>String(n).padStart(2,'0');return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes())+':'+p(d.getSeconds());};
  const H=['번호','접수 시각','세션','질문','회사','이름','이메일','답변 연사','상태','송출 순서','송출 시각','구분'];
  const esc=v=>{v=v==null?'':String(v);return /[",\n\r]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v;};
  const out=[H].concat(rows.map((q,i)=>[i+1,dt(q.created_at),SL[q.session]||q.session||'',q.body,q.company,q.name,q.email,q.who,ST[q.status]||q.status||'',q.status==='picked'?(q.ord||''):'',dt(q.shown_at),isMan(q)?'직접 추가':'QR 접수']));
  const csv='\ufeff'+out.map(r=>r.map(esc).join(',')).join('\r\n');
  const a=document.createElement('a'),d=new Date(),p=n=>String(n).padStart(2,'0');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
  a.download='현장질의_'+d.getFullYear()+p(d.getMonth()+1)+p(d.getDate())+'_'+p(d.getHours())+p(d.getMinutes())+'.csv';document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove();},1000);
  msg('현장 질의 '+rows.length+'건을 받았습니다');};
/* 운영자가 「+ 직접 추가」로 넣은 질문: device='manual' (예전 추가분은 기기값 · 사전 원본 없음) */
const isMan=q=>q.device==='manual'||(q.kind==='live'&&!q.device&&!q.source_reg);
const picked=()=>L.filter(x=>x.status==='picked').sort((a,b)=>(a.ord||0)-(b.ord||0));

function draw(st){
  /* 왼쪽 탭: 전체 · 사전 · 현장 · 선택 목록. 앞의 세 탭은 상태(접수·선택·숨김)를 오른쪽 선택 상자로 좁혀 봅니다. */
  const kind=tab==='pre'||tab==='live'?tab:'',K=kind?L.filter(x=>x.kind===kind):L,P=picked(),cnt=k=>(kind?K:L).filter(x=>x.status===k).length;
  $('oqc-all').textContent=L.length;$('oqc-pre').textContent=L.filter(x=>x.kind==='pre').length;$('oqc-live').textContent=L.filter(x=>x.kind==='live').length;$('oqc-pick').textContent=P.length;
  const so=$('oqstf').options;so[0].text='모든 상태 ('+K.length+')';so[1].text='접수 ('+cnt('new')+')';so[2].text='선택 ('+cnt('picked')+')';so[3].text='숨김 ('+cnt('hidden')+')';$('oqstf').value=stf;$('oqstf').disabled=tab==='pick';
  const mn=document.getElementById('mtabn');if(mn)mn.textContent=L.filter(x=>x.status==='new').length||'';
  document.querySelectorAll('#oqtabs [data-tab]').forEach(b=>b.classList.toggle('sel',b.dataset.tab===tab));
  // 현재 송출
  const c=L.find(x=>x.id===cur);
  $('oqair').classList.toggle('empty',!c);
  $('oqcur').innerHTML=c?lab(c)+' · '+esc(c.body)+'<div class="w">'+esc(c.company)+' '+esc(c.name)+' · '+SL[c.session]+(c.who?' · 답변 '+esc(c.who):'')+(st&&st.updated_by?' · 송출 '+esc(String(st.updated_by).replace(DOMAIN,''))+' '+tm(st.updated_at):'')+'</div>':'화면에 표시 중인 질문이 없습니다. 선택 목록에서 송출하거나 다음 ▶을 누르세요.';
  const allm=tab!=='pick';let list=allm?(stf?K.filter(x=>x.status===stf):K):P;
  if(ses)list=list.filter(x=>x.session===ses||(ses==='s4'&&x.session==='demo'));
  /* 12/01 KP: 검색 — 질문 · 회사 · 이름 · 이메일 · 답변 연사 · 번호(Q03), 띄어쓰기로 여러 단어(모두 포함) */
  const qw=(($('oqq')||{}).value||'').trim().toLowerCase().split(/\s+/).filter(Boolean);
  if(qw.length)list=list.filter(x=>{const h=[x.body,x.company,x.name,x.email,x.who,lab(x),SL[x.session]].join(' ').toLowerCase();return qw.every(w=>h.includes(w));});
  const hl=t=>{let h=esc(t);if(!qw.length)return h;qw.forEach(w=>{const r=new RegExp('('+esc(w).replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+')','gi');h=h.replace(/(<[^>]*>)|([^<]+)/g,(m,tag,tx)=>tag?tag:tx.replace(r,'<mark>$1</mark>'));});return h;};
  /* 11/29 송출 순서가 눈에 보이게: 전체 · 사전 · 현장 탭에서도 선택한 질문을 송출 순서대로 위에, 나머지는 접수 순 */
  if(allm){const po=new Map(P.map((x,k)=>[x.id,k]));list=list.slice().sort((a,b)=>{const pa=po.has(a.id),pb=po.has(b.id);if(pa&&pb)return po.get(a.id)-po.get(b.id);if(pa!==pb)return pa?-1:1;return 0;});}
  const VP=list.filter(x=>x.status==='picked').map(x=>x.id);window.__oqVP=VP;
  const act=q=>(allm?q.status==='picked':true)
    ?'<button data-a="show" class="'+(q.id===cur?'pri':'')+'">송출</button><button data-a="top" title="맨 위로">⤒</button><button data-a="up" title="위로">↑</button><button data-a="down" title="아래로">↓</button><button data-a="who">연사</button><button data-a="edit">수정</button><button data-a="unpick">빼기</button>'+(isMan(q)?'<button data-a="del" class="warn">삭제</button>':'')
    :q.status==='new'?'<button data-a="pick" class="pri">선택</button><button data-a="edit">수정</button><button data-a="hide">숨김</button>'+(isMan(q)?'<button data-a="del" class="warn">삭제</button>':'')
    :'<button data-a="unhide">되돌리기</button><button data-a="del" class="warn">삭제</button>';
  $('oql').innerHTML=list.length?list.map(q=>'<div class="q'+(q.id===cur?' cur':'')+(q.status==='picked'?' pk':'')+'" data-id="'+q.id+'"><div class="tag '+q.kind+'">'+(q.status==='picked'?'<b class="ordn">'+(P.findIndex(x=>x.id===q.id)+1)+'</b>':'')+lab(q)+'<div class="w">'+SL[q.session]+'</div></div>'+
    '<div><div class="t">'+(isMan(q)?'<span class="st man">직접 추가</span>':'')+(allm?'<span class="st '+q.status+'">'+({new:'접수',picked:'선택',hidden:'숨김'})[q.status]+'</span>':'')+hl(q.body)+'</div><div class="w">'+hl(q.company)+' '+hl(q.name)+(q.email?' · <a href="mailto:'+esc(q.email)+'" style="color:#8FB8FF">'+esc(q.email)+'</a>':'')+' · '+tm(q.created_at)+(q.who?' · 답변 '+esc(q.who):'')+(q.picked_by&&q.status==='picked'?' · 선택 '+esc(q.picked_by):'')+(q.shown_at?' · <span style="color:#FFB84D">송출됨 '+tm(q.shown_at)+'</span>':'')+'</div></div>'+
    '<div class="act">'+act(q)+'</div></div>').join(''):'<p class="mut empty">'+(qw.length?'「'+esc(qw.join(' '))+'」 검색 결과가 없습니다. Esc로 검색을 지웁니다.':kind==='pre'&&!K.length?'사전 질의가 없습니다. 사전 신청 때 받은 질문이 있으면 "사전 질문 가져오기"로 불러옵니다.':tab==='pick'?'선택한 질문이 없습니다. 전체 · 사전 · 현장 탭에서 "선택"을 누르세요.':stf?'해당 상태의 질문이 없습니다.':tab==='live'?'현장 질의가 없습니다.':'질문이 없습니다.')+'</p>';
}
async function upd(id,patch){const {error}=await sb.from('live_questions').update(patch).eq('id',id);if(error)msg(error.message,true);sig='';poll();}
async function show(id){const {error}=await sb.rpc('admin_qa_show',{p_id:id,p_by:by()});if(error)msg(error.message,true);sig='';poll();}
$('oql').addEventListener('click',async e=>{const b=e.target.closest('button[data-a]');if(!b)return;const id=+b.closest('.q').dataset.id,q=L.find(x=>x.id===id);if(!q)return;const a=b.dataset.a;
  if(a==='show')return show(id);
  if(a==='pick'){const P=picked();return upd(id,{status:'picked',ord:(P.length?(P[P.length-1].ord||0):0)+1,picked_by:by()});}
  if(a==='unpick'){if(cur===id)await show(null);return upd(id,{status:'new',ord:null,picked_by:null});}
  if(a==='hide')return upd(id,{status:'hidden'});
  if(a==='unhide')return upd(id,{status:'new'});
  if(a==='del'){if(!confirm((isMan(q)?'직접 추가한 질문을':'이 질문을')+' 완전히 삭제할까요?\n\n'+q.body.slice(0,60)))return;if(cur===id)await show(null);const {error}=await sb.from('live_questions').delete().eq('id',id);if(error)msg(error.message,true);sig='';return poll();}
  if(a==='edit'||a==='who')return dlgOpen(q,a==='who'?'oqfwho':'oqfbody');
  if(a==='up'||a==='down'||a==='top'){
    /* 11/29 지금 보이는 목록(현장 탭 등) 기준으로 옮기고, 선택 목록 전체를 1 · 2 · 3 …으로 다시 번호 매김(같은 번호 · 빈 번호 때문에 안 움직이던 문제) */
    const P=picked().map(x=>x.id),VP=(window.__oqVP||P).filter(v=>P.includes(v)),vi=VP.indexOf(id);if(vi<0)return;
    let tgt=a==='top'?VP[0]:a==='up'?VP[vi-1]:VP[vi+1];if(tgt==null||tgt===id)return;
    const from=P.indexOf(id);P.splice(from,1);let to=P.indexOf(tgt);if(a==='down')to++;P.splice(to,0,id);
    const ch=P.map((v,k)=>[v,k+1]).filter(([v,o])=>{const q=L.find(x=>x.id===v);return q&&q.ord!==o;});
    ch.forEach(([v,o])=>{const q=L.find(x=>x.id===v);if(q)q.ord=o;});draw(null);
    await Promise.all(ch.map(([v,o])=>sb.from('live_questions').update({ord:o}).eq('id',v)));sig='';return poll();}
});
function step(d){const P=picked();if(!P.length)return msg('선택한 질문이 없습니다',true);let i=P.findIndex(x=>x.id===cur);
  if(i<0){const k=P.findIndex(x=>!x.shown_at);i=d>0?(k<0?0:k):P.length-1;}else i=Math.max(0,Math.min(P.length-1,i+d));
  show(P[i].id);}
$('oqprev').onclick=()=>step(-1);$('oqnext').onclick=()=>step(1);
$('oqclear').onclick=()=>show(null);
document.querySelectorAll('#oqtabs [data-tab]').forEach(b=>b.onclick=()=>{tab=b.dataset.tab;localStorage.setItem('qa-tab',tab);sig='';draw();poll();});
$('oqstf').onchange=e=>{stf=e.target.value;localStorage.setItem('qa-st',stf);sig='';draw();poll();};
$('oqses').onchange=e=>{ses=e.target.value;sig='';draw();};
{const qi=$('oqq');if(qi){let t;qi.oninput=()=>{clearTimeout(t);t=setTimeout(()=>draw(),120);};qi.onkeydown=e=>{e.stopPropagation();if(e.key==='Escape'){qi.value='';draw();}};}}
if($('oqimport'))$('oqimport').onclick=async()=>{const {data,error}=await sb.rpc('admin_import_pre_questions');if(error)return msg(error.message,true);msg('사전 질문 '+data+'건을 접수 목록에 추가했습니다');sig='';poll();};
/* 11/26 직접 추가 · 수정: 시스템 팝업(prompt) 대신 모달 — 질문 · 회사 · 이름 · 세션 · 답변 연사 · 이메일 한 번에 */
let dq=null;
function dlgOpen(q,focus){dq=q||null;const d=$('oqdlg');
  $('oqdt').textContent=q?'질문 수정':'질문 직접 추가';
  $('oqdp').textContent=q?(q.kind==='pre'?'사전':'현장')+' 질문 · 접수 '+tm(q.created_at)+(isMan(q)?' · 직접 추가':'')+' — 화면에 송출 중이면 바로 바뀝니다.':'종이 질문지 등 현장에서 받은 질문을 넣습니다. 추가하면 선택 목록 맨 뒤에 붙습니다.';
  $('oqfbody').value=q?q.body||'':'';$('oqfco').value=q&&q.company!=='-'?q.company||'':'';$('oqfname').value=q&&q.name!=='-'?q.name||'':'';
  $('oqfses').value=q?(q.session==='demo'?'s4':q.session||'all'):(ses==='demo'?'s4':ses||'all');$('oqfwho').value=q?q.who||'':'';$('oqfemail').value=q?q.email||'':'';
  $('oqfeml').hidden=!q;$('oqfsave').textContent=q?'저장':'추가하기';$('oqferr').textContent='';
  d.showModal();setTimeout(()=>{const f=$(focus||'oqfbody');f.focus();if(f.select&&focus==='oqfwho')f.select();},30);}
$('oqfclose').onclick=()=>$('oqdlg').close();
$('oqdlg').addEventListener('click',e=>{if(e.target===$('oqdlg'))$('oqdlg').close();});
$('oqform').addEventListener('submit',async e=>{e.preventDefault();const body=$('oqfbody').value.trim();if(!body){$('oqferr').textContent='질문 내용을 입력하세요';return $('oqfbody').focus();}
  const f={body,company:$('oqfco').value.trim()||'-',name:$('oqfname').value.trim()||'-',session:$('oqfses').value||'all',who:$('oqfwho').value.trim()||null};
  const b=$('oqfsave');b.disabled=true;let error;
  if(dq){f.email=$('oqfemail').value.trim()||null;if(dq.session==='demo'&&f.session==='s4')f.session='demo';({error}=await sb.from('live_questions').update(f).eq('id',dq.id));}
  else{const P=picked();({error}=await sb.from('live_questions').insert(Object.assign(f,{kind:'live',device:'manual',status:'picked',ord:(P.length?(P[P.length-1].ord||0):0)+1,picked_by:by()})));}
  b.disabled=false;if(error){$('oqferr').textContent=error.message;return;}
  $('oqdlg').close();msg(dq?'질문을 수정했습니다':'선택 목록에 추가했습니다');sig='';poll();});
$('oqfbody').addEventListener('keydown',e=>{if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();$('oqform').requestSubmit();}});
$('oqadd').onclick=()=>dlgOpen(null);
$('oqreset').onclick=async()=>{const k=prompt('테스트 질문 초기화 — 현장 질문만 지우려면 live, 사전 질문까지 모두 지우려면 all 을 입력하세요','live');if(k!=='live'&&k!=='all')return;
  if(!confirm((k==='all'?'모든':'현장')+' 질문을 삭제합니다. 되돌릴 수 없습니다. 계속할까요?'))return;
  const {data,error}=await sb.rpc('admin_qa_reset',{p_kind:k});if(error)return msg(error.message,true);msg(data+'건 삭제');sig='';poll();};

window.QAOnline={client:()=>me?sb:null,who:by,
  login:async(id,pw)=>{if(!libOk())return '인터넷 연결을 확인해 주세요.';sb=sb||supabase.createClient(URL_,KEY,{auth:{persistSession:true,autoRefreshToken:true,storageKey:'qa-online-auth'}});
    const {error}=await sb.auth.signInWithPassword({email:id.includes('@')?id:id+DOMAIN,password:pw});if(error)return '아이디 또는 비밀번호를 확인해 주세요.';await init();return me?'':'운영자 권한이 없는 계정입니다.';},
  start:init,stop:()=>clearInterval(timer),step:d=>{if(me)step(d);}};
})();
