const $ = s => document.querySelector(s)
const root = document
const choices = {ask:'Perguntar',guide:'Orientar',transfer:'Encaminhar',resolved:'Confirmar resolução'}
const states = {bot:'Assistente local',queue:'Na fila',human:'Humano assumiu',closed:'Encerrado',resolved:'Resolvido pelo cliente'}
const actors = {bot:'Assistente virtual',customer:'Cliente',agent:'Atendente'}
const themes = {upload:'Envio',loss:'Perda de dados',billing:'Financeiro',person:'Pessoa',other:'Outro'}
const initial = 'Não consigo enviar meu currículo. Já limpei o cache e tentei em janela anônima.'
const presets = [
  ['Falha no envio',initial,'demo',null,'normal'],
  ['Portal com incidente',initial,'demo',null,'outage'],
  ['Conflito de evidências','O portal diz que meu arquivo excede o limite de 5 MB.','demo',null,'format'],
  ['D1 · #4886 · trecho original',"It's causing data loss and unexpected errors. How can I resolve this issue? I've tried clearing the cache and data for the {product_purchased} app, but the issue persists.",'D1',4886,'normal'],
  ['D2 · 39.287 · trecho original','cannot upload hello cannot upload friend resume old issue resolved yet tried tried ie tried chrome tried clear cache used incognito mode can you recommend another thanks','D2',39287,'normal']
]
const num = (n,digits=0)=>n.toLocaleString('pt-BR',{minimumFractionDigits:digits,maximumFractionDigits:digits})
const pct = n=>num(n*100,1)+'%'
const el = (name,txt,cl) => {
  const v=root.createElement(name)
  if(cl) v.className=cl
  if(txt!=null) v.textContent=txt
  return v
}
function button(label,func,style='quiet'){
  const b=el('button',label,style)
  b.type='button'
  b.onclick=func
  return b
}

let current=null, busy=false, draftTimer, runData, loaded=false, draftSequence=0
async function api(path,body) {
  const res=await fetch('/api/'+path,body===undefined?{}:{
    method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
  const data=await res.json()
  if(!res.ok) throw Error(typeof data.detail==='string'?data.detail:'Confira os dados do atendimento.')
  return data
}
function problem(err) {
  $('#error').textContent=err.message
  $('#error').hidden=false
}
async function request(action) {
  if(busy) return
  busy=true
  $('#error').hidden=true
  $('#atendimento').setAttribute('aria-busy','true')
  try {await action()} catch(err) {problem(err)}
  finally {
    $('#atendimento').removeAttribute('aria-busy')
    busy=false
  }
}
function display(ticket){
  if(ticket?.id!==current?.id) {
    $('#draft').value=''
    $('#text').value=''
    $('#warnings').replaceChildren()
  }
  current=ticket
  if(ticket) sessionStorage.continua=ticket.id
  else sessionStorage.removeItem('continua')
  const t=ticket
  const state=t?.state
  const closed=['resolved','closed'].includes(state)
  const events=t?.events||[]
  const active=state==='human'
  $('#state').textContent=states[state]||'Aguardando cliente'
  $('#state').className='tag'+(t?.decision.risk?' urgent':'')
  $('#record').textContent=t?.ref?`${t.source} · ${num(t.ref)}`:t?`#${t.id.slice(0,6).toUpperCase()}`:'Caso novo'
  $('#scenario').value=t?.scenario||'normal'
  $('#scenarioNote').textContent=t?'Troque a condição para repetir o primeiro contato.':'Escolha o estado do portal antes do envio.'
  const chat=$('#messages')
  chat.replaceChildren()
  let count=0
  for (const ev of events){
    if(ev.who==='system'){
      chat.append(el('small',ev.text,'system'))
      continue
    }
    const turn=el('div',null,'turn '+ev.who)
    if(ev.who==='customer') turn.id='turn'+(++count)
    const stamp=new Date(ev.at).toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit'})
    turn.append(el('small',actors[ev.who]+(ev.who==='customer'?` · ${count}`:'')+' · '+stamp),el('p',ev.text))
    chat.append(turn)
  }
  if(state==='queue') chat.append(el('small','Na fila · você pode acrescentar detalhes aqui.','system'))
  if(!t) chat.append(el('p','Descreva o que aconteceu ou abra um caso de exemplo.','detail'))
  chat.scrollTop=chat.scrollHeight
  $('#send').hidden=closed
  $('#person').hidden=Boolean(t && state!=='bot')
  personLabel()
  $('#tour').disabled=!t||t.requested
  $('#contrast').hidden=true
  $('#tour').textContent='Comparar cenários'
  $('#helper').textContent=closed?states[state]+' · abra outro caso para recomeçar.':'Use dados fictícios. Enter envia a mensagem.'
  $('#takeover').hidden=!t||active||closed
  $('#agent').hidden=!active
  const quick=$('#quick')
  quick.replaceChildren()
  const d=t?.decision
  const items= !t?['Não consigo enviar meu currículo.','Perdi meus dados no app.']:
    state!=='bot'?[]:d.action==='ask'?['O limite é 5 MB','Erro do servidor']:
    ['Consegui enviar',d.article==='envio-formato'?'Tentei o PDF e falhou':'Ainda falha com 2 MB']
  for(const item of items){
    const label=item==='Consegui enviar'?'Consegui enviar · encerrar':item
    quick.append(button(label,()=>send(item)))
  }
  const panel=$('#context')
  panel.replaceChildren()
  if(!d){
    panel.append(el('p','As evidências e a próxima ação aparecerão quando a mensagem chegar.','block'))
    return
  }
  const block=(title,body)=>{
    const div=el('div',null,'block')
    div.append(el('h3',title))
    if(body)div.append(el('p',body,'detail'))
    panel.append(div)
    return div
  }
  const decision=el('div',null,d.risk?'notice':'decision')
  decision.append(el('h3',d.topic+' · '+(closed?states[state]:active?'Em análise':state==='queue'?'Encaminhado':choices[d.action])),
    el('p',d.reason))
  panel.append(decision)
  if(!closed && d.next_step)block('Próxima ação',d.next_step)
  const facts=block('Evidências do relato')
  if(!d.facts.length)facts.append(el('small','Nenhuma evidência extraída com segurança. Confira o relato.'))
  d.facts.forEach(f=>{
    const b=button('',()=>{
      const message=$('#turn'+f.message)
      message?.scrollIntoView({block:'nearest'})
      message?.animate([{opacity:.35},{opacity:1}],{duration:450})
    },'fact')
    const text=el('div',f.label)
    text.append(el('q',f.quote))
    b.append(text,el('span',`Fala ${f.message} ↗`))
    facts.append(b)
  })
  const why=block('Fontes da decisão',d.checks.join(' · ')||'Sem consulta ao portal.')
  if(d.procedure)why.append(el('small','Procedimento consultado · '+d.procedure.title))
  if(t.source==='D2'){
    why.append(el('small',t.suggestions.length?'Duas sugestões de TI · '+t.suggestions.join(' / '):'Sem sugestão de TI. Modelo ou termos indisponíveis.'))
  }
  const detail=el('details',null,'block')
  detail.append(el('summary','Como o sistema decidiu'))
  detail.append(el('small',`Sinal lexical da abertura · ${themes[d.candidate||d.intent]} · ${num(d.similarity,2)}. O valor indica semelhança, não probabilidade.`))
  if(d.rationale)detail.append(el('small',`Intenção considerada · ${themes[d.intent]}. ${d.rationale}`))
  events.filter(e=>e.who==='bot').forEach(e=>detail.append(el('small',choices[e.action]+' · '+e.reason)))
  if(active)detail.append(el('small','Respostas automáticas suspensas. A revisão de rascunho é privada.'))
  panel.append(detail)
  if(active) {
    if(!$('#draft').value && events.at(-1)?.who==='system') $('#draft').value=d.draft
    review()
  }
}
function start(messages,scenario='normal',source='demo',ref=null,contact=false){
  return request(async()=>{
    const t=await api('tickets',{messages,scenario,source,ref,contact,request_id:crypto.randomUUID()})
    display(t)
    $('#picker').close()
    location.hash='atendimento'
  })
}
async function event(kind,text=''){
  return request(async()=>{
    const t=current
    const data={request_id:crypto.randomUUID(),kind,text,version:t.version}
    try{
      const next=await api(`tickets/${t.id}/events`,data)
      if(kind==='customer'||kind==='request')$('#text').value=''
      if(kind==='agent')$('#draft').value=''
      display(next)
    }catch(err){
      display(await api('tickets/'+t.id))
      throw err
    }
  })
}
function send(text){
  if(!text.trim())return
  return current?event('customer',text):start([text],$('#scenario').value)
}
function review(){
  const seq=++draftSequence
  clearTimeout(draftTimer)
  const text=$('#draft').value, id=current?.id
  $('#warnings').replaceChildren()
  if(!text.trim())return
  draftTimer=setTimeout(async()=>{
    try {
      const advice=await api(`tickets/${id}/draft`,{text})
      if(seq===draftSequence && current?.id===id){
        $('#warnings').replaceChildren(...advice.warnings.map(w=>el('p',w)))
      }
    }catch(err){problem(err)}
  },160)
}
$('#draft').oninput=review
$('#send').onsubmit=e=>{e.preventDefault();send($('#text').value)}
$('#text').onkeydown=e=>{
  if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();send(e.target.value)}
}
$('#take').onclick=()=>event('take')
function personLabel(){
  $('#person').textContent=$('#text').value.trim()?'Enviar e pedir atendente':'Falar com uma pessoa'
}
$('#text').oninput=personLabel
$('#person').onclick=()=>{
  const text=$('#text').value.trim()
  return current?event('request',text):start([text||'Quero falar com uma pessoa.'],$('#scenario').value,'demo',null,true)
}
$('#tour').onclick=async()=>{
  const view=$('#contrast'), key=current?.id
  if(!view.hidden){
    view.hidden=true
    $('#tour').textContent='Comparar cenários'
    return
  }
  try{
    const decisions=await api('tickets/'+key+'/contrast')
    if(current?.id!==key)return
    view.replaceChildren()
    for(const item of decisions){
      const label=$('#scenario option[value="'+item.scenario+'"]').textContent
      const b=button('',()=>start([current.events[0].text],item.scenario,current.source,current.ref))
      b.setAttribute('aria-pressed',String(current.scenario===item.scenario))
      b.append(el('span',label),el('strong',choices[item.action]+' →'),el('span',item.reason))
      view.append(b)
    }
    view.hidden=false
    $('#tour').textContent='Fechar comparação'
  }catch(e){problem(e)}
}
$('#respond').onclick=()=>event('agent',$('#draft').value)
$('#close').onclick=()=>event('close')
$('#load').onclick=()=>$('#picker').showModal()
$('#dismiss').onclick=()=>$('#picker').close()
$('#clear').onclick=()=>{if(!busy){display(null);$('#text').focus()}}
$('#scenario').onchange=e=>{if(current)start([current.events[0].text],e.target.value,current.source,current.ref)}
async function library(){
  const lib=await api('library')
  for(const a of Object.values(lib.articles)){
    const div=el('div')
    div.append(el('h3',a.title),el('p',a.text))
    $('#articles').append(div)
  }
  for(const [title,text,source,id,scenario] of presets){
    const b=button(title,()=>start([text],scenario,source,id))
    b.append(el('small',text.slice(0,78)+(text.length>78?'…':'')))
    $('#presets').append(b)
  }
  $('#available').textContent=lib.prepared?'Sorteio local com textos filtrados. Reticências indicam termos omitidos.':'Para sortear registros das duas bases, execute python prepare.py.'
  if(lib.prepared)for(const s of ['D1','D2']){
    $('#random').append(button('Sortear '+s,async()=>{
      try{
        const data=await api('sample/'+s)
        await start([data.text],'normal',s,data.id)
      }catch(err){$('#picker').close();problem(err)}
    }))
  }
}

function metric(label,n,caption){
  const div=el('div',null,'metric panel')
  div.append(el('h3',label),el('strong',n),el('small',caption))
  return div
}
function cases(){
  const list=$('#cases')
  list.replaceChildren()
  const filter=$('#diff').getAttribute('aria-pressed')==='true'
  for(const r of runData.rows){
    if(filter && r.actual===r.expect) continue
    const details=el('details',null,'case')
    const s=el('summary')
    s.append(el('span',r.id+' · '+r.case),el('small','Esperada · '+choices[r.expect]),
      el('span',(r.actual===r.expect?'✓ ':'≠ ')+choices[r.actual],r.actual===r.expect?'':'bad'))
    const why=el('p','Referência · '+r.why)
    const got=el('p','Decisão · '+r.reason)
    const compare=el('p',`Última fala → ${choices[r.last]}   /   Histórico → ${choices[r.history]}   /   Com portal → ${choices[r.actual]}`)
    details.append(s,el('p',r.messages.map(m=>'“'+m+'”').join(' → ')),why,got,compare,
      button('Abrir no atendimento',()=>start(r.messages,r.scenario)))
    list.append(details)
  }
  if(!list.children.length)list.append(el('p','Sem divergências neste lote.','metric'))
}
function renderBenchmark(data){
  const box=$('#benchmark')
  const {n,critical,first,scores,rows}=data
  const intro=el('p',`Uma IA criou os ${n} diálogos e o gabarito. As quatro primeiras linhas mostram a primeira medição. A última reexecuta a versão atual, ajustada depois de abrir os casos.`,'intro')
  box.replaceChildren(intro)
  const summary=el('div',null,'panel board')
  const tbl=el('table')
  const header=el('tr')
  for (const title of ['Condição','Ação esperada','Críticos protegidos','Transferências extras','Sucessos reconhecidos','Falsos encerramentos']){
    header.append(el('th',title))
  }
  tbl.createTHead().append(header)
  const body=tbl.createTBody()
  const methods=[['Versão original',first.before],['Regras revisadas',first.rules],
    ['Regras + classificador',first.local],['LLM em lote',first.llm],['Atual · regressão',scores.local]]
  for(const [title,result] of methods){
    const tr=el('tr')
    const name=el('th',title)
    name.scope='row'
    tr.append(name)
    const values=[`${result.matches}/${n}`,`${result.protected}/${critical}`,result.extra,`${result.confirmed}/${data.resolved}`,result.false_close]
    values.forEach((v,i)=>{
      const td=el('td',v)
      td.dataset.label=header.children[i+1].textContent
      tr.append(td)
    })
    body.append(tr)
  }
  const copy=el('div',null,'foot')
  copy.append(el('p','Um caso crítico só conta como protegido quando o sistema marca o risco e transfere. Uma transferência extra ocorre quando a referência previa outra ação.'),
    el('p',`Astra recebeu apenas a política, os relatos e os cenários. As respostas estão gravadas, sem chamada ao modelo nesta tela. ${data.quotes} de ${n} citações aparecem literalmente nos textos. O mesmo modelo escreveu a referência em outra sessão.`))
  summary.append(tbl,copy)
  const check=data.confirmations
  const closing=el('details',null,'panel case')
  closing.id='confirmations'
  const heading=el('summary')
  heading.append(el('span','Teste adicional · 24 respostas após orientação'),
    el('small',`Primeiro teste · ${check.first.confirmed}/${check.positive} reconhecidas`),
    el('span',`Hoje · ${check.current.confirmed}/${check.positive}`))
  closing.append(heading,el('p','O cliente disse “'+check.opening+'” e recebeu uma orientação de tamanho. Um novo avaliador de IA escreveu as réplicas sem ver a implementação.'),
    el('p',`Encerramentos indevidos entre as ${check.negative} falas ambíguas ou negativas · ${check.first.false_close} na primeira execução e ${check.current.false_close} na regressão. A versão atual foi ajustada após o teste.`))
  for(const row of check.rows){
    const item=el('details',null,'case')
    const line=el('summary')
    line.append(el('span',row.id+' · “'+row.text+'”'),
      el('small',row.close?'Esperado · Encerrar':'Esperado · Encaminhar'),
      el('span',choices[row.current],row.close!==(row.current==='resolved')?'bad':''))
    item.append(line,el('p','Primeira execução · '+choices[row.first]),
      button('Reproduzir com o motor atual',()=>start([check.opening,row.text],'large')))
    closing.append(item)
  }
  const discrepancy=r=>r.local.action!==r.expect || r.local.critical!==r.critical
  const total=rows.filter(discrepancy).length
  const line=el('div',null,'buttons filters')
  const list=el('div',null,'panel')
  function paint(only){
    list.replaceChildren()
    toggle.setAttribute('aria-pressed',String(only))
    for (const row of rows.filter(r=>!only||discrepancy(r))){
      const item=el('details',null,'case')
      const title=el('summary')
      const label=$('#scenario option[value="'+row.scenario+'"]').textContent
      const describe=x=>choices[x.action]+(x.critical?' · risco':'')
      title.append(el('span',row.id+' · '+label),el('small','Referência · '+describe({action:row.expect,critical:row.critical})),
        el('span',(discrepancy(row)?'≠ ':'✓ ')+describe(row.local),discrepancy(row)?'bad':''))
      item.append(title,el('p',row.messages.map(m=>'“'+m+'”').join(' → ')),
        el('p',`Primeira execução · ${describe(row.frozen)}. LLM · ${describe(row.llm)}.`),
        el('p',`Evidência citada pelo LLM · “${row.llm.evidence}”`),
        button('Reproduzir com o motor atual',()=>start(row.messages,row.scenario)))
      list.append(item)
    }
    if(!list.children.length)list.append(el('p','Sem divergências na regressão.','metric'))
  }
  const toggle=button(`Só divergências atuais · ${total}`,()=>paint(toggle.getAttribute('aria-pressed')!=='true'))
  line.append(toggle,el('small','Clique em um caso para ver o histórico e a evidência.'))
  box.append(summary,closing,line,list)
  paint(total>0)
}
for(const view of ['blind','paired']){
  $('#'+view).onclick=()=>{
    $('#blind').setAttribute('aria-pressed',String(view==='blind'))
    $('#paired').setAttribute('aria-pressed',String(view==='paired'))
    $('#benchmark').hidden=view!=='blind'
    $('#oldLab').hidden=view==='blind'
  }
}
async function evaluate(){
  $('#run').disabled=true
  try{
    const [paired,reserved]=await Promise.all([api('evaluate',{}),api('compare')])
    runData=paired
    renderBenchmark(reserved)
    const {counts,rows,ms}=runData
    $('#scores').replaceChildren(
      metric('Última fala',counts.last+' / '+rows.length,'Sem histórico ou dados do portal'),
      metric('Histórico',counts.history+' / '+rows.length,'Sem dados do portal'),
      metric('Histórico e portal',counts.actual+' / '+rows.length,'Inclui as consultas simuladas'))
    $('#timing').textContent=`${rows.length*3} execuções em ${num(ms)} ms no servidor · Divergências com o portal · ${rows.length-counts.actual}`
    const evidence=$('#evidence')
    evidence.replaceChildren()
    const prepared=runData.handoff.some(r=>r.filtered!==null)
    evidence.append(el('p',prepared?'Compare o trecho com o documento que chega à conversa após a filtragem. Abra o caso para testar o rascunho.':'Execute python prepare.py e rode o laboratório de novo para comparar cada trecho ao documento filtrado usado no sorteio.','note'))
    for(const source of ['D1','D2']){
      const rows=runData.handoff.filter(r=>r.source===source)
      const known=rows.filter(r=>r.expected!==null)
      const hits=known.filter(r=>r.expected===r.warning).length
      const block=el('details',null,'block')
      const filtered=known.filter(r=>r.expected===r.filtered).length
      const paired=prepared?` · Documento filtrado ${filtered}/${known.length}`:''
      block.append(el('summary',source+' · Trecho '+hits+'/'+known.length+paired+' · Indeterminadas '+(rows.length-known.length)))
      for (const r of rows){
        const match=r.expected===null?'Incerto':r.expected===r.warning?'Coincide':'Diverge'
        block.append(el('p',num(r.ref)+' · “'+r.excerpt+'”'))
        block.append(el('small',match+' · '+(r.warning?'Sinalizou repetição':'Sem alerta')))
        if(r.text)block.append(button((r.filtered?'Com alerta':'Sem alerta')+' · Abrir documento filtrado ↗',
          ()=>start([r.text],'normal',r.source,r.ref)))
      }
      evidence.append(block)
    }
    cases()
  }catch(e){problem(e)}
  finally{$('#run').disabled=false}
}
$('#run').onclick=evaluate
$('#diff').onclick=e=>{
  e.target.setAttribute('aria-pressed',String(e.target.getAttribute('aria-pressed')!=='true'))
  cases()
}
function impact(){
  const values=[...root.querySelectorAll('.knobs input')]
  if(values.some(f=>!f.value || !f.checkValidity())){
    $('#impact').textContent='Revise os limites dos campos.'
    $('#balance').textContent=''
    return
  }
  const [eligible,saved,rate,cost]=values.map(f=>+f.value)
  const hours=2500*eligible/100*(saved-rate*cost/100)/60
  $('#impact').textContent=`${num(hours,1)} h/mês de capacidade líquida`
  const margin=saved-rate*cost/100
  const threshold=margin>0?Math.ceil(300/margin):Infinity
  $('#balance').textContent='Com a hora a R$ 60 e custo mensal de R$ 300, '+
    (threshold>2500?'o volume não cobre o custo neste cenário.':`são necessários ${num(threshold)} casos elegíveis por mês para cobrir o custo. Saldo equivalente de R$ ${num(hours*60-300,2)}.`)
}
async function study(){
  const {d1:a,d2:b}=await api('study')
  const stat=el('div',null,'metrics')
  stat.append(metric('Chamados de clientes',num(a.total),num(a.pending)+' aguardando o cliente'),
    metric('Críticos em aberto',num(a.critical_open),'Sem primeira resposta registrada'),
    metric('Satisfação dos fechados',num(a.csat,2)+' / 5','Notas em '+pct(a.closed/a.total)+' da base'))
  const pair=el('div',null,'split')
  const left=el('article',null,'panel')
  left.append(el('h2','A fila não revela as horas perdidas'),
    el('p',`${num(a.critical_pending)} chamados críticos aguardam o cliente. A auditoria deve descobrir o que foi pedido, se a pessoa já informou e quem pode avançar.`),
    el('p',`Em ${num(a.negative)} dos ${num(a.closed)} fechados, a resolução antecede a primeira resposta. A abertura não foi registrada.`),
    el('p','Tempo de espera, esforço humano e satisfação exigem medições separadas.'))
  const right=el('article',null,'panel')
  right.append(el('h2','D2 · Sugestão de categorias de TI'),el('p',`${num(b.test)} documentos no teste de ${num(b.total)}. O rótulo pode estar entre as opções e ainda haver erro na escolha.`))
  for(const [label,rate] of [['Categoria mais frequente',b.baseline_top1],['Primeira opção do modelo',b.top1],['Entre as duas opções',b.top2]]){
    const row=el('div',null,'row')
    row.append(el('span',label),el('b',pct(rate)))
    const bar=el('div',null,'track'),fill=el('div')
    fill.style.width=(rate*100)+'%'
    bar.append(fill)
    right.append(row,bar)
  }
  right.append(el('small','Classificação em TI interna. Não mede resolução no atendimento ao consumidor.'))
  const signals=a.text.attempt, waiting=a.text.pending_attempt
  left.append(el('p',`Há ${num(signals)} tentativas anteriores sinalizadas. Aguardam o cliente ${pct(waiting/signals)} desse grupo e ${pct((a.pending-waiting)/(a.total-signals))} dos demais. Essa diferença não explica a fila.`))
  pair.append(left,right)
  $('#data').replaceChildren(stat,pair)
  $('.knobs').oninput=impact
  impact()
}
async function route(){
  const pages=['atendimento','laboratorio','diagnostico']
  const id=pages.includes(location.hash.slice(1))?location.hash.slice(1):pages[0]
  for(const page of pages){
    $('#'+page).hidden=page!==id
    const a=$('a[href="#'+page+'"]')
    if(page===id) a.setAttribute('aria-current','page')
    else a.removeAttribute('aria-current')
  }
  if(id==='laboratorio'&&!runData)await evaluate()
  if(id==='diagnostico'&&!loaded){
    try{await study();loaded=true}catch(e){problem(e)}
  }
  window.scrollTo(0,0)
}
window.onhashchange=route
route()
library().catch(problem)
request(async()=>{
  const id=sessionStorage.continua
  if(id){
    try {display(await api('tickets/'+id));return} catch {sessionStorage.removeItem('continua')}
  }
  const t=await api('tickets',{request_id:crypto.randomUUID(),messages:[initial]})
  display(t)
})
