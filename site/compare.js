const el = id => document.getElementById(id)
const list = el('proofs')
const slots = ['codex','','']
const strips = []
const loaded = new Map()
const initialSize = innerWidth<=380 ? 15 : innerWidth<=730 ? 17 : 22
let samples, fonts, sample, coverage = false

function loadFont(file) {
  const name = 'Specimen-'+file.file.replace('.woff2','')
  if (!loaded.has(name)) {
    const axis = file.weights
    const weight = axis.length===1 ? String(axis[0]) : axis[0]+' '+axis.at(-1)
    const face = new FontFace(name,'url(/specimens/'+file.file+')',{weight})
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
function numbers({face,metrics,size}) {
  const values = {'Cell':px(metrics.cell*size),'x-height':px(metrics.x*size)}
  if (sample==='joined') values.Joined=face.joined+' / 9'
  else if (sample in metrics.ink) values.Ink=metrics.ink[sample].toFixed(2)+'%'
  else values.Mapped=format(face.coverage[0])
  return values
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
    dd.textContent=value
    pair.append(dt,dd)
    dl.append(pair)
  }
  strip.dataset.file=file.file
  strip.setAttribute('aria-label',face.name)
  if (run.dataset.file!==file.file) run.style.visibility='hidden'
  run.style.fontSize=size+'px'
  run.style.fontWeight=weight
  run.style.setProperty('--cell',metrics.cell*size+'px')
  if (run.dataset.sample!==sample) {
    run.replaceChildren(...lineNames.map(text=>{
      const line=document.createElement('span')
      line.textContent=text
      return line
    }))
    run.dataset.sample=sample
  }
  try {
    const name=await loadFont(file)
    if (strip.dataset.file!==file.file) return
    run.style.fontFamily=name
    run.dataset.file=file.file
    run.style.visibility='visible'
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
    code:'Compare the zeros, braces and the width of the first line.',
    mixed:'Watch the boundaries between Latin and East Asian characters. The grid follows each face’s native cell width.',
    korean:'Compare the size of Hangul next to digits and lowercase letters. The cell width determines where the times start.',
    chinese:'These characters use Simplified Chinese forms. Other regional builds can draw the same code point differently.',
    traditional:'EA Hermes uses Simplified Chinese outlines where forms differ. The TC faces use Traditional Chinese designs.',
    japanese:'Compare the open space in kana with the denser kanji. Pay attention to the small marks on the third line.',
    shapes:'Look for a clear difference between O and zero, I and lowercase l, and adjacent r and n.',
    symbols:'Look at the height of the mathematical operators and the arrows relative to the digits.',
    frames:'Follow the corners and the vertical joins. The browser draws these glyphs from the fonts.',
    shades:'Toggle Clip rows to reveal any overlap where two lines meet. Terminals may supply their own block graphics.',
    braille:'Follow the four dot positions from top to bottom across three rows.',
    icons:'These are private-use characters. A shared number does not guarantee the same icon in every font.',
    emoji:'Noto Emoji is shown at its native size. Its symbols have a different advance from a terminal cell.',
    joined:'The nine inputs are identical. A font can render the components separately instead of forming one picture.'
  }
  el('explain').textContent=Object.keys(fonts).filter(supports).length+' of '+Object.keys(fonts).length+' builds available. '+text[sample]+(missing.length ? ' Nearest available weights are shown for '+missing.join(' and ')+'.':'')
}

function table() {
  const keys=Object.keys(fonts)
  const matching=keys.filter(supports)
  const others=keys.filter(key=>!supports(key))
  const label=samples[sample][0]
  el('totals').textContent=coverage ? 'Each row counts the characters mapped in a complete font. Regional builds are listed separately. Highlighted rows match the specimens above.' :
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
      absent.textContent='Missing characters'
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
    'An asterisk marks the closest available weight. A dash means the measurement does not apply. Missing characters are never supplied by another font.'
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
  sample=Object.hasOwn(samples,id) ? id : 'code'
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
  for(const link of document.querySelectorAll('.shortcuts a')) {
    if (link.hash==='#'+sample) link.setAttribute('aria-current','true')
    else link.removeAttribute('aria-current')
  }
  for(const strip of strips) strip.querySelector('.paper').scrollLeft=0
  selectFaces()
  update()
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
  const data=await fetch('/specimens/catalog.json').then(r=>r.json())
  samples=data.samples
  fonts=data.fonts
  for (const [key,[label]] of Object.entries(samples)) el('passage').add(new Option(label,key))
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
    choose('code')
    if (location.hash==='#sources') el('sources').open=true
    document.getElementById(location.hash.slice(1))?.scrollIntoView()
  } else route()
}
start().catch(()=>{el('explain').textContent='The comparison could not load. Reload this page to try again.'})
