const el = id => document.getElementById(id)
const list = el('proofs')
const shadeFaces = ['codex','jetbrains','plex','source']
const shadePatterns = [
  ['Reversed fades', [
    '░░░▒▒▓▓█▓▓▒▒░░░',
    '███▓▓▒▒░▒▒▓▓███',
    '░░░▒▒▓▓█▓▓▒▒░░░'
  ]],
  ['Diagonal bands', [
    '░▒▓██▓▒░░▒▓██▓▒',
    '▒▓██▓▒░░▒▓██▓▒░',
    '▓██▓▒░░▒▓██▓▒░░',
    '██▓▒░░▒▓██▓▒░░▒'
  ]],
  ['Checkerboards', [
    '░█░█░█░ ▒▓▒▓▒▓▒',
    '█░█░█░█ ▓▒▓▒▓▒▓',
    '░█░█░█░ ▒▓▒▓▒▓▒'
  ]],
  ['Waveform', [
    '░░░░▒░░░░░▓░░░░',
    '░▒░░▓▒░▒░▓█▓░░▒',
    '▒█▓▒██▓█▒███▒▓█',
    '░▒░░▓▒░▒░▓█▓░░▒',
    '░░░░▒░░░░░▓░░░░'
  ]],
  ['System monitor', [
    '┌────┬────────┐',
    '│CPU │██▓▒░░░░│',
    '│MEM │█████▓▒░│',
    '│NET │▓▒░░░░░░│',
    '└────┴────────┘'
  ]],
  ['3 × 2 tiles', [
    '░░░ ▒▒▒ ▓▓▓ ███',
    '░░░ ▒▒▒ ▓▓▓ ███'
  ]]
]
const slots = ['codex','','']
const strips = []
const loaded = new Map()
const initialSize = innerWidth<=380 ? 15 : innerWidth<=730 ? 17 : 22
let samples, fonts, sample, logs, coverage = false
const logLabels = {
  logs:['ASCII','Rocket','Coder'],
  owner:['ASCII','Flag','Thumb'],
  check:['ASCII','Keycap','Alert']
}
const isLog = () => Object.hasOwn(logLabels,sample)

function loadFont(file) {
  const name = 'Specimen-'+file.file.replace('.woff2','')
  if (!loaded.has(name)) {
    const axis = file.weights
    const weight = axis.length===1 ? String(axis[0]) : axis[0]+' '+axis.at(-1)
    const face = new FontFace(name,'url(/specimens/'+file.file+'?proof=4)',{weight})
    loaded.set(name,face.load().then(font=>{
      document.fonts.add(font)
      return name
    }).catch(error=>{
      loaded.delete(name)
      throw error
    }))
  }
  return loaded.get(name)
}

function supports(key) {
  return fonts[key].files.some(file=>file.samples.includes(sample))
}

function setting(key) {
  const face = fonts[key]
  const target = +el('weight').value
  const options = face.files.filter(f=>f.samples.includes(sample)).flatMap(f=>f.weights)
  const weight = options.sort((a,b)=>Math.abs(a-target)-Math.abs(b-target)||a-b)[0]
  const file = face.files.find(f=>f.weights.includes(weight))
  const metrics = face.metrics[weight]
  const factor = el('match').checked && metrics.x ? fonts.codex.metrics[target].x/metrics.x : 1
  const size = +el('size').value * factor
  return {face,file,weight,metrics,size,target}
}

const px = n=>n ? n.toFixed(2)+' px' : '—'
const format = n=>n.toLocaleString('en-US')
const pct = n=>n.toFixed(1)+'%'
const difference = values=>Math.max(...values)-Math.min(...values)
const column = n=>'Col '+Number((n+1).toFixed(2))
function numbers({face,metrics,size}) {
  if (isLog()) return Object.fromEntries(logLabels[sample].map((key,i)=>{
    const value=metrics[sample][i]
    return [key,value===null ? 'Fallback' : column(value)]
  }))
  if (sample==='columns') {
    const [plain,arrows,circled]=metrics.columns
    return {'After --':column(plain),'After →→':column(arrows),'After ①②':column(circled)}
  }
  if (sample==='frames') {
    const [top,middle,bottom]=metrics.frames
    return {Top:column(top),Middle:column(middle),Bottom:column(bottom)}
  }
  if (sample==='shapes') {
    const {Il,I1,O0,B8,S5}=metrics.overlap
    return {'I / l':pct(Il),'I / 1':pct(I1),'O / 0':pct(O0),'B / 8':pct(B8),'S / 5':pct(S5)}
  }
  if (sample==='capitals') return {'Cap H':px(metrics.cap*size),Hangul:px(metrics.cap*size*metrics.hangulRatio/100),'Hangul / H':pct(metrics.hangulRatio)}
  const values = {'Cell':px(metrics.cell*size),'x-height':px(metrics.x*size)}
  if (sample==='uppercase') values['Cap H']=px(metrics.cap*size)
  if (sample==='joined') values.Joined=face.joined+' / 9'
  else if (sample in metrics.ink) values.Ink=metrics.ink[sample].toFixed(2)+'%'
  else values.Mapped=format(face.coverage[0])
  return values
}

function specimenLine(text,row,positions) {
  const line=document.createElement('span')
  if (positions) {
    const index=sample==='frames' ? text.length-1 : text.indexOf('|')
    const mark=document.createElement('mark')
    mark.textContent=text[index]
    mark.classList.toggle('moved',!isLog() && positions[row]!==positions[0])
    line.append(text.slice(0,index),mark,text.slice(index+1))
  } else line.textContent=text
  return line
}

function finding() {
  const selected=slots.map(setting)
  const names=selected.map(row=>row.face.name)
  if (isLog()) {
    return {
      logs:'Replace OK with a rocket or a joined emoji. The status still has two cells. Does the bar before PASS stay in column 12?',
      owner:'A flag combines two regional indicators. A thumbs-up can include a skin tone. Both should fit in the space occupied by US.',
      check:'The keycap and the emoji version of a warning sign should each occupy the same two cells as #1. Follow the bar before DONE.'
    }[sample]
  }
  if (sample==='columns' || sample==='frames') {
    const moved=selected.filter(row=>difference(row.metrics[sample])>0)
    const labels=moved.map(row=>row.face.name).join(' and ')
    const destination=sample==='columns' ? 'separator' : 'right border'
    if (!moved.length) return 'The '+destination+' stays in the same column for all three faces. Choose another face to check its spacing.'
    const shifts=moved.map(r=>Number(difference(r.metrics[sample]).toFixed(2)))
    const range=Math.min(...shifts)===Math.max(...shifts) ? shifts[0] : Math.min(...shifts)+'–'+Math.max(...shifts)
    const anchor=selected[0].metrics[sample][0]+1
    return labels+' '+(moved.length===1?'moves':'move')+' the '+destination+' by '+range+' '+(range===1?'cell':'cells')+' between lines. CodexMono keeps it in column '+anchor+' on all three lines.'
  }
  if (sample==='capitals') return 'Compared with capital H, Hangul averages '+selected.map(({metrics},i)=>pct(metrics.hangulRatio)+' in '+names[i]).join(', ')+'.'
  if (sample==='shapes') return 'At 13 px, capital I and lowercase l overlap by '+pct(selected[1].metrics.overlap.Il)+' in '+names[1]+' and '+pct(selected[2].metrics.overlap.Il)+' in '+names[2]+'. CodexMono measures '+pct(selected[0].metrics.overlap.Il)+'.'
  if (sample==='uppercase') return 'All 26 capitals, from A to Z. Check the crossbar of I, the tail of Q and the diagonals of M and W at your reading size.'
  if (sample==='joined') return 'The same nine emoji sequences can become nine pictures or split into pairs. Count the visible parts beside each other.'
  if (sample==='shades') return 'The second line reverses the first. The third mixes all four shades in a wave. Look for gaps or dark seams where the lines meet.'
  return 'Compare the same three lines in 28 builds across 20 samples. Switch faces using the two names below. English log samples also show browser fallback.'
}

function logPositions(strip,run) {
  const bars=Array.from(run.querySelectorAll('mark'))
  const starts=bars.map(bar=>bar.getBoundingClientRect().left)
  const deltas=starts.map(x=>Number((x-starts[0]).toFixed(2)))
  run.style.setProperty('--reference',starts[0]-run.getBoundingClientRect().left+'px')
  const labels=strip.querySelectorAll('dd')
  deltas.forEach((shift,i)=>{
    bars[i].classList.toggle('moved',shift!==0)
    labels[i].textContent=i===0 ? 'Reference' : (shift>0?'+':'')+shift.toFixed(2)+' px'
  })
  const verdict=strip.querySelector('.verdict')
  const largest=Math.max(...deltas.map(Math.abs))
  verdict.classList.toggle('drift',largest>0)
  verdict.textContent=largest ? 'Up to '+largest.toFixed(2)+' px off' : 'Aligned'
}

function logResults() {
  const index=Object.keys(logs.samples).indexOf(sample)
  const headings=logLabels[sample]
  for(const [id,label] of [['mac-labels','Typeface'],['terminal-labels','Width mode']]) {
    el(id).replaceChildren(...[label,...headings].map(name=>{
      const th=document.createElement('th')
      th.scope='col'
      th.textContent=name
      return th
    }))
  }
  function row(table,name,values,unit) {
    const r=table.insertRow()
    const th=document.createElement('th')
    th.scope='row'
    th.textContent=name
    r.append(th)
    for (const n of values) {
      const cell=r.insertCell()
      cell.textContent=unit==='pt' ? n.toFixed(1) : n
      if (n!==values[0]) cell.className='changed'
    }
  }
  const mac=el('mac-values'),terminal=el('terminal-values')
  mac.replaceChildren()
  terminal.replaceChildren()
  for(const [key,measures] of Object.entries(logs.coreText.offsetsPt)) {
    row(mac,fonts[key].name,measures[index],'pt')
  }
  row(terminal,'Unicode (default)',logs.ghostty.unicode[index])
  row(terminal,'Legacy',logs.ghostty.legacy[index])
  el('terminal-observation').textContent={
    logs:'The joined technologist occupied four cells in legacy mode. The separator moved two cells to the right.',
    owner:'Legacy mode put both emoji rows two columns to the right of the US row.',
    check:'Legacy mode counted both the keycap and the alert as one cell. The separator moved one column to the left.'
  }[sample]
}

function selectFaces() {
  for (const [index,strip] of strips.entries()) {
    if (!index) continue
    const select=strip.querySelector('select')
    const other=slots[index===1 ? 2 : 1]
    const available=[],unavailable=[]
    for (const [key,face] of Object.entries(fonts)) {
      if (key==='codex') continue
      const ok=supports(key)
      const option=new Option(face.name,key)
      option.disabled=!ok || key===other
      if (ok) available.push(option)
      else unavailable.push(option)
    }
    select.replaceChildren(...available)
    if (unavailable.length) {
      const group=document.createElement('optgroup')
      group.label='Missing characters in this sample'
      group.append(...unavailable)
      select.append(group)
    }
    select.value=slots[index]
  }
}

async function draw(index) {
  const strip=strips[index]
  const key=slots[index]
  const config=setting(key)
  const {face,file,weight,metrics,target,size}=config
  const run=strip.querySelector('.run')
  const lineNames=samples[sample][1]
  strip.querySelector('.face-name span').textContent=face.name
  strip.querySelector('.version').textContent='Version '+face.version
  const used=strip.querySelector('.used')
  used.replaceChildren()
  const weightName=document.createElement(weight===target ? 'span':'b')
  weightName.textContent=weight===target ? 'Weight '+weight : 'Nearest '+weight
  used.append(weightName,' · '+Number(size.toFixed(2))+' px')
  const dl=strip.querySelector('dl')
  dl.replaceChildren()
  for(const [term,value] of Object.entries(numbers(config))) {
    const pair=document.createElement('div')
    const dt=document.createElement('dt'),dd=document.createElement('dd')
    dt.textContent=term
    dd.textContent=isLog() ? '…' : value
    pair.append(dt,dd)
    dl.append(pair)
  }
  strip.dataset.file=file.file
  strip.setAttribute('aria-label',face.name)
  if (run.dataset.file!==file.file) run.style.visibility='hidden'
  run.style.fontSize=size+'px'
  run.style.fontWeight=weight
  run.style.setProperty('--cell',metrics.cell*size+'px')
  const positions=metrics[sample]
  if (positions) run.style.setProperty('--reference',positions[0]*metrics.cell*size+'px')
  run.classList.toggle('aligned',Boolean(positions))
  if (run.dataset.sample!==sample || positions) {
    run.replaceChildren(...lineNames.map((text,row)=>specimenLine(text,row,positions)))
    run.dataset.sample=sample
  }
  const reading=strip.querySelector('.verdict')
  reading.textContent=''
  if (positions && !isLog()) {
    const gaps=difference(positions)
    reading.classList.toggle('drift',gaps>0)
    reading.textContent=gaps ? Number(gaps.toFixed(2))+'-cell shift' : 'Aligned'
  }
  try {
    const name=await loadFont(file)
    if (strip.dataset.file!==file.file) return
    run.style.fontFamily=isLog() ? name+', monospace' : name
    run.dataset.file=file.file
    run.style.visibility='visible'
    if (isLog()) logPositions(strip,run)
    strip.querySelector('.retry')?.remove()
  } catch {
    if (strip.dataset.file!==file.file || strip.querySelector('.retry')) return
    const retry=document.createElement('button')
    retry.className='retry'
    retry.textContent='Reload '+face.name
    retry.onclick=()=>{ retry.remove(); draw(index) }
    strip.querySelector('.paper').prepend(retry)
  }
}

function note() {
  const missing=slots.filter(key=>setting(key).weight!==+el('weight').value).map(key=>fonts[key].name)
  const text={
    columns:'The blue line marks the first separator. Orange marks a shift. Compare a single-cell policy for → and ① with regional two-cell conventions.',
    uppercase:'Cap H measures the height of the capital H. The final ampersand completes the 17-cell line.',
    capitals:'The ratio compares the mean height of 한글서울코드 to H at the same weight. The size of the gap affects the rhythm of a mixed line.',
    code:'Compare the zeros, braces and the width of the first line.',
    mixed:'Watch the boundaries between Latin and East Asian characters. The grid follows each face’s native cell width.',
    korean:'Compare the size of Hangul next to digits and lowercase letters. The cell width determines where the times start.',
    chinese:'These characters use Simplified Chinese forms. Other regional builds can draw the same code point differently.',
    traditional:'EA Hermes uses Simplified Chinese outlines where forms differ. The TC faces use Traditional Chinese designs.',
    japanese:'Compare the open space in kana with the denser kanji. Pay attention to the small marks on the third line.',
    shapes:'Higher overlap leaves less distinct ink. The percentages use 13 px at the selected weight. This measures geometry, not how often a reader makes a mistake.',
    symbols:'Look at the height of the mathematical operators and the arrows relative to the digits.',
    frames:'Follow the right edge. The positions are the starting columns of the last glyph in each row. Some terminals redraw box characters.',
    shades:'Toggle Clip rows to reveal any overlap where two lines meet. Terminals may supply their own block graphics.',
    braille:'Follow the four dot positions from top to bottom across three rows.',
    icons:'These are private-use characters. A shared number does not guarantee the same icon in every font.',
    emoji:'Noto Emoji is shown at its native size. Its symbols have a different advance from a terminal cell.',
    joined:'The nine inputs are identical. A font can render the components separately instead of forming one picture.'
  }
  el('finding').textContent=finding()
  const available=Object.keys(fonts).filter(supports)
  let summary=available.length+' of '+Object.keys(fonts).length+' builds available. '
  if (sample==='columns'||sample==='frames') {
    const count=available.filter(key=>difference(setting(key).metrics[sample])>0).length
    summary=count+' of the '+available.length+' builds with all the required characters shift the '+(sample==='columns'?'separator':'right edge')+'. '
  }
  const explanation=isLog() ? 'The blue guide starts at the ASCII bar. Orange marks a shift on this device. Values are CSS pixels relative to the first line in each font. Different systems can choose different emoji.' : summary+text[sample]
  el('explain').textContent=explanation+(missing.length ? ' Nearest available weights are shown for '+missing.join(' and ')+'.':'')
}

function table() {
  const keys=Object.keys(fonts)
  const matching=keys.filter(supports)
  const others=keys.filter(key=>!supports(key))
  const label=samples[sample][0]
  el('totals').textContent=coverage ? 'Each row counts the characters mapped in a complete font. Regional builds are listed separately. Highlighted rows match the specimens above.' : isLog() ?
    'The table reports native separator columns. Fallback means the source file lacks the requested emoji or its presentation. The live rows above also measure what your browser supplies.' :
    matching.length+' of '+keys.length+' builds contain every character in “'+label+'”. The current rows are highlighted.'+(matching.length>3?' Choose Compare to replace the third specimen.':'')
  el('caption').textContent=coverage ? 'Mapped code points in the complete regular files' : label+' at '+el('size').value+' px and weight '+el('weight').value+(el('match').checked?' with matched x-height':'')
  const headings=coverage ? ['Font','Mapped','Hangul','Han','Kana','Boxes','Icon slots'] : ['Font','Weight','Size',...Object.keys(numbers(setting('codex'))),'Specimen']
  const head=document.createElement('tr')
  for(const name of headings) {
    const th=document.createElement('th')
    th.scope='col'
    th.textContent=name
    head.append(th)
  }
  el('columns').replaceChildren(head)
  const rows=(coverage ? keys : [...matching,...others]).map(key=>{
    const row=document.createElement('tr')
    row.classList.toggle('visible',slots.includes(key))
    const th=document.createElement('th')
    th.scope='row'
    th.textContent=fonts[key].name
    row.append(th)
    if (coverage) {
      for(const n of fonts[key].coverage) row.insertCell().textContent=format(n)
    } else if (!supports(key)) {
      const absent=row.insertCell()
      absent.colSpan=headings.length-1
      absent.className='missing'
      const absentChars=Array.from(fonts[key].missing[sample])
      absent.textContent='Unmapped in this sample · '+absentChars.length
      absent.title=absentChars.map(char=>'U+'+char.codePointAt(0).toString(16).toUpperCase().padStart(4,'0')).join(' ')
    } else {
      const opts=setting(key)
      row.insertCell().textContent=opts.weight+(opts.weight===opts.target?'':' *')
      row.insertCell().textContent=px(opts.size)
      for (const val of Object.values(numbers(opts))) row.insertCell().textContent=val
      const action=row.insertCell()
      if (slots.includes(key)) action.textContent='Shown'
      else {
        const use=document.createElement('button')
        use.textContent='Compare'
        use.setAttribute('aria-label','Compare '+fonts[key].name)
        use.onclick=()=>{slots[2]=key;refresh();el('main').scrollIntoView()}
        action.append(use)
      }
    }
    return row
  })
  el('values').replaceChildren(...rows)
  el('table-note').textContent=coverage ?
    'Hangul counts U+AC00–D7A3, Han U+4E00–9FFF, kana U+3040–30FF, and boxes U+2500–259F. Icon slots count overlaps with 10,610 Nerd Fonts private-use positions. A match is not proof of matching artwork.' :
    'An asterisk marks the closest available weight. A dash means the measurement does not apply. Only the three live log samples allow system emoji fallback.'
}

function update() {
  for(const id of ['size','weight']){
    const slider=el(id)
    slider.style.setProperty('--fill',(slider.value-slider.min)/(slider.max-slider.min)*100+'%')
    slider.nextElementSibling.value=slider.value+(id==='size'?'px':'')
  }
  list.classList.toggle('dark',el('dark').getAttribute('aria-pressed')==='true')
  list.classList.toggle('ruled',el('lines').checked && !el('grid-option').hidden)
  list.classList.toggle('clipped',el('clip').checked && !el('clip-option').hidden)
  slots.forEach((_,i)=>draw(i))
  note()
  table()
  const link='#'+[sample,slots[1],slots[2],el('size').value,el('weight').value,el('match').checked?'x':'em'].join('/')
  el('back').href=link
  return link
}
function refresh() {
  selectFaces()
  const link=update()
  history.replaceState(null,'',link)
}
function choose(id,first,second) {
  sample=Object.hasOwn(samples,id) ? id : 'columns'
  el('passage').value=sample
  const options=Object.keys(fonts).filter(k=>k!=='codex'&&supports(k))
  slots[1]=options.includes(first) ? first:samples[sample][2]
  slots[2]=[second,samples[sample][3],...options].find(key=>options.includes(key)&&key!==slots[1])
  const pictures=['emoji','joined'].includes(sample)
  const blocks=['frames','shades'].includes(sample)
  el('match-option').hidden=pictures || blocks
  el('grid-option').hidden=pictures
  el('clip-option').hidden=!blocks
  if (el('match-option').hidden) el('match').checked=false
  el('log-options').hidden=el('log-readings').hidden=!isLog()
  if (isLog()) logResults()
  for(const link of document.querySelectorAll('.shortcuts a')) {
    if (link.hash==='#'+sample || (isLog() && link.id==='logs-link')) link.setAttribute('aria-current','true')
    else link.removeAttribute('aria-current')
  }
  for (const link of el('log-options').querySelectorAll('a')) {
    if (link.hash==='#'+sample) link.setAttribute('aria-current','true')
    else link.removeAttribute('aria-current')
  }
  for(const strip of strips) strip.querySelector('.paper').scrollLeft=0
  selectFaces()
  update()
}

function evidence(data) {
  const letters=Array.from(data.probes)
  const row=el('probe-head').insertRow()
  for (const text of ['Font',...letters,'Mapped']) {
    const th=document.createElement('th')
    th.textContent=text
    th.scope='col'
    if (text.length<=2) {
      th.className='probe'
      th.title='U+'+text.codePointAt(0).toString(16).toUpperCase().padStart(4,'0')
    }
    row.append(th)
  }
  const focus=['codex','jetbrains','fira','cascadia','d2','nanum','sarasa-k','noto-sc','plex','nf']
  const extra=Object.keys(fonts).filter(key=>!focus.includes(key))
  for(const key of [...focus,...extra]) {
    const face=fonts[key]
    const line=el('probe-rows').insertRow()
    line.hidden=extra.includes(key)
    line.classList.toggle('visible',key==='codex')
    const th=document.createElement('th')
    th.scope='row'
    th.textContent=face.name
    line.append(th)
    let count=0
    for(const ch of letters) {
      const cell=line.insertCell()
      const yes=face.probes.includes(ch)
      count+=Number(yes)
      cell.textContent=yes?'✓':'—'
      cell.className=yes?'present':'absent'
      cell.title=face.name+' · '+ch+' · '+(yes?'Mapped':'Missing')
      cell.setAttribute('aria-label',cell.title)
    }
    line.insertCell().textContent=count+' / '+letters.length
  }
  el('more-probes').onclick=()=>{
    const expand=el('more-probes').getAttribute('aria-expanded')==='false'
    for(const row of Array.from(el('probe-rows').rows).slice(focus.length)) row.hidden=!expand
    el('more-probes').setAttribute('aria-expanded',expand)
    el('more-probes').textContent=expand?'Show fewer builds':'Show all '+Object.keys(fonts).length+' builds'
    if (!expand) el('gaps').scrollIntoView()
  }
  liveShades()
  el('clip-shades').onchange=()=>{
    el('live-shades').classList.toggle('clipped',el('clip-shades').checked)
    drawShades(data.lightShade)
  }
  drawShades(data.lightShade)
}

function liveShades() {
  const panel=el('live-shades')
  const size=el('shade-size')
  const weight=el('shade-weight')
  const mac=navigator.platform.startsWith('Mac')
  el('shade-aa').parentElement.hidden=el('shade-aa-note').hidden=!mac
  const board=document.createElement('div')
  board.className='shade-board'
  panel.append(board)
  const specimens=shadeFaces.map(key=>{
    const group=document.createElement('div')
    const title=document.createElement('strong')
    title.textContent=fonts[key].name
    const text=document.createElement('div')
    text.className='shade-text'
    text.style.visibility='hidden'
    for (const [label,rows] of shadePatterns) {
      const pattern=document.createElement('div')
      pattern.setAttribute('role','group')
      pattern.setAttribute('aria-label',label)
      for (const row of rows) {
        const line=document.createElement('span')
        line.textContent=row
        pattern.append(line)
      }
      text.append(pattern)
    }
    const progress=document.createElement('span')
    progress.textContent='LOAD [████░░░░]'
    text.append(progress)
    group.append(title,text)
    board.append(group)
    return {key,text}
  })
  function changeSize() {
    panel.style.setProperty('--shade-size',size.value+'px')
    size.nextElementSibling.value=size.value+'px'
    size.style.setProperty('--fill',100*(size.value-size.min)/(size.max-size.min)+'%')
  }
  async function setFace({key,text}) {
    const target=Number(weight.value)
    const file=fonts[key].files.find(item=>item.weights.includes(target))
    try {
      const family=await loadFont(file)
      if (target!==Number(weight.value)) return
      text.style.fontFamily=family
      text.style.fontWeight=target
      text.style.visibility='visible'
      text.parentElement.querySelector('button')?.remove()
    } catch {
      if (target!==Number(weight.value)) return
      text.style.visibility='hidden'
      const retry=document.createElement('button')
      retry.textContent='Reload '+fonts[key].name
      retry.onclick=()=>{retry.remove();setFace({key,text})}
      text.parentElement.querySelector('button')?.remove()
      text.before(retry)
    }
  }
  function changeWeight() {
    weight.nextElementSibling.value=weight.value
    weight.style.setProperty('--fill',100*(weight.value-weight.min)/(weight.max-weight.min)+'%')
    specimens.forEach(setFace)
  }
  size.oninput=changeSize
  weight.oninput=changeWeight
  el('shade-dark').onclick=()=>{
    el('shade-dark').setAttribute('aria-pressed',panel.classList.toggle('dark'))
  }
  changeSize()
  const observer=new IntersectionObserver(entries=>{
    if (entries.some(entry=>entry.isIntersecting)) {
      observer.disconnect()
      changeWeight()
    }
  },{rootMargin:'300px'})
  observer.observe(panel)
}

function drawShades({width,height,masks}) {
  const mode=el('clip-shades').checked ? 'clipped' : 'natural'
  const join=height/2
  const samples=el('edge-samples')
  samples.replaceChildren()
  for (const key of shadeFaces) {
    const group=document.createElement('div')
    const name=document.createElement('strong')
    name.textContent=fonts[key].name
    const canvas=document.createElement('canvas')
    canvas.width=width
    canvas.height=height
    canvas.setAttribute('aria-label',name.textContent+' light shade, three columns by two lines')
    const context=canvas.getContext('2d')
    const raw=atob(masks[key][mode])
    const mask=context.createImageData(width,height)
    const sums=new Float64Array(height)
    for(let i=0;i<raw.length;i++) {
      const v=raw.charCodeAt(i)
      mask.data.set([v,v,v,255],4*i)
      sums[Math.floor(i/width)]+=v
    }
    context.putImageData(mask,0,0)
    const frame=document.createElement('div')
    frame.className='mask'
    frame.append(canvas,document.createElement('i'))
    group.append(name,frame)
    const means=sums.map(sum=>100*sum/(255*width))
    const inside=means.filter((_,i)=>i%join>=5 && i%join<join-5)
    const body=inside.reduce((a,b)=>a+b,0)/inside.length
    const values=[['Top edge',means[0]],['Body',body],['Above join',means[join-1]],['Below join',means[join]],['Bottom edge',means[height-1]]]
    for (const [term,percent] of values) {
      const line=document.createElement('div')
      const value=document.createElement('b')
      value.textContent=percent.toFixed(2)+'%'
      value.classList.toggle('empty',percent===0)
      if (term.endsWith('join')) line.className='at-join'
      line.append(term,value)
      group.append(line)
    }
    samples.append(group)
  }
}
function route() {
  const [id,a,b,size,weight,mode]=location.hash.slice(1).split('/')
  if (id && !Object.hasOwn(samples,id)) return
  if (size) el('size').value=size
  if (weight) el('weight').value=weight
  if (mode) el('match').checked=mode==='x'
  choose(id,a,b)
  el('main').scrollIntoView()
}

function sources() {
  for (const [key,face] of Object.entries(fonts)) {
    const line=document.createElement('p')
    const link=document.createElement('a')
    link.href=face.link
    link.textContent=face.name+' '+face.version
    const license=document.createElement('a')
    const name=key.startsWith('sarasa-')?'Sarasa-LICENSE':({ubuntu:'Ubuntu-LICENCE',jbmh:'JetBrainsMonoHangul-LICENSE',monoplex:'Monoplex-LICENSE'})[key] || 'OFL'
    license.href='/specimens/'+name+'.txt'
    license.textContent=key==='ubuntu'?'Ubuntu Font Licence':'SIL OFL 1.1'
    line.append(link,' · ',license,'\n'+face.copyright)
    el('source-list').append(line)
  }
}

async function start() {
  const data=await fetch('/specimens/catalog.json?proof=6').then(r=>r.json())
  logs=data.logs
  samples=data.samples
  fonts=data.fonts
  for (const [key,[label]] of Object.entries(samples)) el('passage').add(new Option(label,key))
  evidence(data)
  loadFont(fonts.codex.files[0]).then(name=>el('probe-head').style.setProperty('--probe-font',name))
  slots.forEach((_,i)=>{
    const strip=el('strip').content.firstElementChild.cloneNode(true)
    const name=strip.querySelector('.face-name')
    if (i>0) {
      const select=document.createElement('select')
      select.setAttribute('aria-label','Comparison font '+i)
      select.onchange=()=>{slots[i]=select.value;refresh()}
      name.append(select)
    }
    list.append(strip)
    strips.push(strip)
  })
  el('size').value=initialSize
  el('passage').onchange=()=>{
    choose(el('passage').value)
    history.pushState(null,'',el('back').hash)
  }
  for (const id of ['size','weight','match','lines','clip']) {
    el(id).oninput=()=>history.replaceState(null,'',update())
  }
  el('dark').onclick=()=>{
    const dark=el('dark').getAttribute('aria-pressed')==='true'
    el('dark').setAttribute('aria-pressed',!dark)
    list.classList.toggle('dark',!dark)
  }
  el('reset').onclick=()=>{
    el('size').value=initialSize
    el('weight').value=400
    el('match').checked=el('lines').checked=false
    el('clip').checked=true
    el('dark').setAttribute('aria-pressed','false')
    choose(sample)
    history.replaceState(null,'',el('back').hash)
  }
  el('back').onclick=()=>el('main').scrollIntoView()
  for (const link of document.querySelectorAll('.shortcuts a')) {
    link.onclick=()=>{ if (link.hash===location.hash) route() }
  }
  for (const id of ['sample-tab','coverage-tab']){
    el(id).onclick=()=>{
      coverage=id==='coverage-tab'
      el('sample-tab').setAttribute('aria-pressed',!coverage)
      el('coverage-tab').setAttribute('aria-pressed',coverage)
      table()
    }
  }
  sources()
  window.addEventListener('hashchange',route)
  if (location.hash && !Object.hasOwn(samples,location.hash.slice(1).split('/')[0])) {
    choose(location.hash==='#log-readings'?'logs':'columns')
    if (location.hash==='#sources') el('sources').open=true
    document.getElementById(location.hash.slice(1))?.scrollIntoView()
  } else route()
}
start().catch(()=>{el('explain').textContent='The comparison could not load. Reload this page to try again.'})
