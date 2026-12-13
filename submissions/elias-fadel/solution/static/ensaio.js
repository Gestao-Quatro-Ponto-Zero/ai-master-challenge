const $=s=>document.querySelector(s)
const fmt=ms=>(ms/1000).toLocaleString('pt-BR',{minimumFractionDigits:1,maximumFractionDigits:1})+' s'
let current,began,interrupted=false,busy=false
document.addEventListener('visibilitychange',()=>{if(document.hidden)interrupted=true})
async function post(repeat){
  if(busy)return
  busy=true
  const params= current ? {index:current.index,repeat,ms:Math.round(performance.now()-began),interrupted} : {}
  try{
    const url='/api/trial'+(current?'/'+current.id:'')
    const response=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(params)})
    if(!response.ok)throw Error('Não foi possível salvar. Recarregue para iniciar uma nova rodada.')
    current=await response.json()
    $('#info').hidden=true
    $('#task').hidden=Boolean(current.summary)
    if(current.summary){finish();return}
    $('#mode').textContent=current.advice===null?'Só histórico':'Com assistência'
    $('#counter').textContent=`Caso ${current.index+1} de ${current.total}`
    $('#progress').value=current.index
    $('#history').replaceChildren(...current.messages.map(m=>{const li=document.createElement('li');li.textContent=m;return li}))
    $('#draft').textContent=current.draft
    $('#advice').hidden=current.advice===null
    $('#advice').textContent=current.advice?.join(' ')||'O assistente não sinalizou repetição.'
    window.scrollTo(0,0)
    interrupted=document.hidden
    began=performance.now()
  }catch(e){$('#error').hidden=false;$('#error').textContent=e.message}
  finally{busy=false}
}
function finish(){
  $('#result').hidden=false
  const {manual,assisted}=current.summary
  for (const [name,r] of [['Só histórico',manual],['Com assistência',assisted]]){
    const cell=document.createElement('div')
    cell.className='prompt'
    cell.innerHTML=`<h3>${name}</h3><strong>${fmt(r.ms)}</strong>${r.correct}/${r.n} acertos<br>Repetições não detectadas · ${r.missed}<br>Casos com troca de aba · ${r.interrupted}`
    $('#numbers').append(cell)
  }
  const dt=assisted.ms-manual.ms
  $('#diff').textContent=manual.interrupted+assisted.interrupted>0
    ? 'Houve troca de aba durante a rodada. Os totais incluem a interrupção, por isso a comparação foi omitida.'
    : dt===0?'Tempos iguais.':`Com assistência, o lote levou ${fmt(Math.abs(dt))} ${dt>0?'a mais':'a menos'}.`
  $('#order').textContent='Primeiro bloco · '+(current.summary.first==='assisted'?'Com assistência':'Só histórico')
  $('#export').onclick=()=>{
    const a=document.createElement('a')
    a.href=URL.createObjectURL(new Blob([JSON.stringify(current.summary,null,2)],{type:'application/json'}))
    a.download='continua-ensaio.json'
    a.click()
    setTimeout(()=>URL.revokeObjectURL(a.href),1000)
  }
}
$('#go').onclick=()=>post()
$('#yes').onclick=()=>post(true)
$('#no').onclick=()=>post(false)
