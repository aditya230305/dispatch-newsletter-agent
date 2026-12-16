const $ = selector => document.querySelector(selector)
const goal = $('#goal'), paper = $('#paper'), download = $('#download')
const reduced = matchMedia('(prefers-reduced-motion: reduce)')
let current, busy = false

function motion(paused) {
  document.body.classList.toggle('paused', paused)
  $('#motion').textContent = paused ? 'Enable motion' : 'Pause motion'
  $('#motion').setAttribute('aria-pressed', String(!paused))
  $('.tilt').removeAttribute('style')
}
motion(reduced.matches)
reduced.onchange = () => motion(reduced.matches)
$('#motion').onclick = () => motion(!document.body.classList.contains('paused'))
$('#empty').onpointermove = event => {
  if (document.body.classList.contains('paused')) return
  const box = $('#empty').getBoundingClientRect()
  $('.tilt').style.setProperty('--x', (0.5-(event.clientY-box.top)/box.height)*38+'deg')
  $('.tilt').style.setProperty('--y', ((event.clientX-box.left)/box.width-0.5)*48+'deg')
}
$('#empty').onpointerleave = () => $('.tilt').removeAttribute('style')

function element(tag, text) {
  const node = document.createElement(tag)
  node.textContent = text
  return node
}
function update() {
  $('#count').textContent = goal.value.length+' / 400'
  $('#note').textContent = $('#human').checked
    ? 'Approve the draft before simulated delivery.'
    : 'Saves the issue automatically. No real emails are sent.'
  if (busy) return
  const changed = current && (goal.value !== current.goal || $('#human').checked !== current.human)
  $('#status').textContent = !current ? 'Waiting' : changed ? 'Previous issue' :
    current.status + (current.log.some(line => line.includes('. Used ')) ? ' · Fallback' : '')
  $('#approve').disabled = !!changed
}
$('#editor').oninput = () => { $('#alert').hidden = true; update() }
for (const button of document.querySelectorAll('.ideas button')) {
  button.onclick = () => {
    goal.value = 'Create a weekly newsletter on the latest news about '+button.textContent+'.'
    goal.dispatchEvent(new Event('input',{bubbles:true}))
    goal.focus()
  }
}
function show(data) {
  const nodes = [element('h3',data.subject)]
  for (const story of data.stories) {
    const url = new URL(story.url)
    if (url.protocol !== 'https:') continue
    const article = element('article','')
    const title = element('a', story.title+' ↗')
    title.href = url.href
    title.target = '_blank'
    title.rel = 'noopener noreferrer'
    const source = (story.publisher || url.hostname).replace(/^https?:\/\//,'').replace(/\/$/,'')
    article.append(element('small',source+' · '+story.date+(story.headline_only?' · Headline brief':'')),title)
    if (story.summary !== story.title) article.append(element('p',story.summary))
    nodes.push(article)
  }
  if (nodes.length < 2) throw Error('The response had no readable stories. Please retry.')
  current = data
  paper.replaceChildren(...nodes)
  $('#empty').hidden = true
  $('#issue').hidden = $('details').hidden = false
  $('#log').replaceChildren(...data.log.map(line=>element('li',line)))
  $('#approve').hidden = $('#discard').hidden = !data.ticket
  download.hidden = !!data.ticket
  if (download.href) URL.revokeObjectURL(download.href)
  if (!data.ticket) download.href = URL.createObjectURL(new Blob([data.html],{type:'text/html;charset=utf-8'}))
  paper.scrollTop = 0
  try { sessionStorage.setItem('dispatch.issue',JSON.stringify(data)) } catch {}
}
$('#expand').onclick = () => {
  const expanded = paper.classList.toggle('expanded')
  $('#expand').setAttribute('aria-expanded',String(expanded))
  $('#expand').textContent = expanded ? 'Collapse' : 'Expand'
}
$('#discard').onclick = () => {
  current = null
  $('#issue').hidden = $('details').hidden = $('#alert').hidden = true
  $('#empty').hidden = false
  paper.replaceChildren()
  try { sessionStorage.removeItem('dispatch.issue') } catch {}
  update()
}
async function run(approve) {
  if (busy) return
  busy = true
  const controls = document.querySelectorAll('#editor button,input,textarea,#approve,#discard')
  controls.forEach(c => c.disabled = true)
  $('#alert').hidden = true
  $('#progress').hidden = false
  document.body.classList.add('busy')
  const start = Date.now()
  const tick = () => {
    const elapsed = Math.floor((Date.now()-start)/1000)
    $('#status').textContent = (approve?'Saving':'Generating')+' · '+elapsed+'s'
    $('#generate').textContent = approve?'Saving issue…':'Creating newsletter… '+elapsed+'s'
  }
  tick()
  const timer = setInterval(tick,1000)
  try {
    const human = $('#human').checked
    const response = await fetch(approve?'/approve':'/run',{
      method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(approve?{ticket:current.ticket}:{goal:goal.value,human}),
      signal:AbortSignal.timeout(115000)
    })
    if (!response.headers.get('content-type')?.includes('application/json')) throw Error('Server unavailable. Please retry.')
    const data = await response.json()
    if (!response.ok) throw Error(data.error || 'Unable to create this issue. Please retry.')
    show({...data,goal:goal.value,human})
    if (matchMedia('(max-width:850px)').matches) $('#preview').scrollIntoView({block:'start'})
  } catch(error) {
    $('#alert').hidden = false
    $('#alert').textContent = (error.name==='TimeoutError'?'The server timed out. Please retry.':error.message)
      + (current?' Your last preview is still available.':'')
  } finally {
    clearInterval(timer)
    busy = false
    document.body.classList.remove('busy')
    $('#progress').hidden = true
    controls.forEach(c => c.disabled = false)
    $('#generate').textContent = 'Generate newsletter'
    update()
    if (!$('#alert').hidden) $('#status').textContent = current?'Previous issue':'Try again'
  }
}
$('#editor').onsubmit = e => { e.preventDefault(); run(false) }
$('#approve').onclick = () => run(true)
try {
  const saved = JSON.parse(sessionStorage.getItem('dispatch.issue'))
  if (saved) {
    show(saved)
    goal.value = saved.goal
    $('input[name=mode]').checked = !saved.human
    $('#human').checked = saved.human
  }
} catch {}
update()

$('#date').textContent = new Date().toLocaleDateString('en-GB',{weekday:'short',day:'numeric',month:'short',year:'numeric'})
