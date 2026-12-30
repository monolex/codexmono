const byId = id => document.getElementById(id)
const pressed = el => el.getAttribute('aria-pressed') === 'true'
const toggle = (id, target, cls, flip=false) => {
  const button = byId(id)
  button.onclick = () => {
    const on = !pressed(button)
    button.setAttribute('aria-pressed',on)
    byId(target).classList.toggle(cls,flip ? !on : on)
  }
}

function range(id, update, format=String) {
  const input = byId(id)
  function render() {
    const value = Number(input.value)
    input.style.setProperty('--fill',100*(value-input.min)/(input.max-input.min)+'%')
    input.nextElementSibling.value = format(value)
    update(value)
  }
  input.oninput = render
  render()
}

const menu = document.querySelector('.menu-toggle')
function showMenu(open) {
  menu.setAttribute('aria-expanded',open)
  byId('menu').classList.toggle('open',open)
}
menu.onclick = () => showMenu(menu.getAttribute('aria-expanded')!=='true')
document.addEventListener('click',e => { if (!menu.contains(e.target)) showMenu(false) })
document.addEventListener('keydown',e => {
  if (e.key==='Escape' && menu.getAttribute('aria-expanded')==='true') {
    showMenu(false)
    menu.focus()
  }
})

const examples = [
  ['Mixed scripts','Aa한字あ'], ['Code','{0x2A};_'], ['Hangul','한글코드'],
  ['Han','中文漢字'], ['Kana','カタカナ'], ['Digits','01IlO0o8'], ['Shades','░▒▓█░▒▓█']
]
let specimen = 0
function cycle(delta) {
  specimen = (specimen + delta + examples.length) % examples.length
  const [label, text] = examples[specimen]
  byId('example').textContent = label
  byId('typegrid').replaceChildren(...Array.from(text, ch => {
    const item = document.createElement('span')
    const wide = ch.codePointAt(0)>=0x3000
    item.textContent = ch
    item.className = wide ? 'wide' : ''
    item.dataset.unit = wide ? '1200' : '600'
    item.dataset.code = 'U+'+ch.codePointAt(0).toString(16).toUpperCase().padStart(4,'0')
    return item
  }))
}
byId('previous').onclick = () => cycle(-1)
byId('following').onclick = () => cycle(1)
range('proof-weight', v => byId('typegrid').style.fontWeight = v)
toggle('guides','specimen','clean',true)
toggle('invert','specimen','inverse')

const editor = byId('text')
const sample = byId('sample')
if (window.matchMedia('(max-width: 600px)').matches) {
  byId('size').defaultValue = 16
  editor.defaultValue = '$ build --target all\n01 src/main.ts 128ms OK\n02 src/한글.ts 102ms 완료\n03 src/中文.ts  94ms 完成\n04 src/かな.ts 114ms 完了\n✓ 4 files'
}
const examplesText = {
  terminal: editor.defaultValue,
  code: 'function greet(name) {\n  const hello = ["Hello", "안녕하세요", "こんにちは"];\n  return hello.map(word => word + " " + name);\n}\n\ngreet("世界");',
  prose: 'One grid for many scripts.\n한글과 영문이 한 줄에.\n文字とコード。\n中文代码  0123456789\n\nAa 한글  日本語  中文  128 ms',
  confusable: 'I l 1 | i !   O 0 o   B 8   S 5   Z 2\n() [] {} <>   / \\ _   ; :   , .   \' "\n0123456789    +-*/=    -> => != ===\n\nconst width = 0x1F + 0b1010;',
  icons: ' main      src     ✓ OK\n\n📁  🚀  🌍  💻\n\n░░░░▒▒▒▒▓▓▓▓████\n└── src/main.ts'
}
function chooseSample() {
  editor.value = examplesText[sample.value]
  editor.scrollTop = editor.scrollLeft = 0
}
sample.onchange = chooseSample
byId('icons-link').onclick = () => { sample.value='icons'; chooseSample() }
range('size',v => editor.style.fontSize=v+'px',v => v+'px')
range('type-weight',v => editor.style.fontWeight=v)
range('leading',v => editor.style.lineHeight=v,v => v.toFixed(2))
toggle('night','text','dark')
byId('restart').onclick = () => {
  for (const input of byId('tester').querySelectorAll('input')) {
    input.value = input.defaultValue
    input.oninput()
  }
  if (pressed(byId('night'))) byId('night').click()
  sample.selectedIndex=0
  chooseSample()
}
async function useFullFont() {
  const info = byId('file-info')
  info.textContent = 'Loading the complete EA Hermes font…'
  try {
    await document.fonts.load('400 20px Hermes')
    editor.classList.add('full')
    info.textContent = 'EA Hermes loaded. Unsupported characters may use your system font.'
  } catch {
    info.textContent = 'Using the sample font. Focus here again to retry the full download.'
    editor.addEventListener('focus',useFullFont,{once:true})
  }
}
editor.addEventListener('focus',useFullFont,{once:true})

const sources = [
  {id:'Latin', name:'Latin', family:'JetBrains Mono', size:100, low:100, high:800, shift:0, weights:[100,150,230,350,500,630,720,800]},
  {id:'Text', name:'Hangul', family:'Pretendard', size:94, low:45, high:930, shift:34.12, weights:[220,285,380,460,545,625,705,810]},
  {id:'Han', name:'Han', family:'Noto Sans SC', size:90, low:100, high:900, shift:23, weights:[245,290,335,400,450,510,590,680]},
  {id:'Kana', name:'Kana', family:'Noto Sans JP', size:94, low:100, high:900, shift:7.8, weights:[300,320,365,420,485,555,640,735]},
  {id:'Emoji', name:'Emoji', family:'Noto Emoji', size:100, low:300, high:700, shift:0, weights:[300,315,335,370,420,550,640,700]}
]
const file = byId('dials')
function dial(label,id,min,max,step) {
  return '<label class="slider">'+label+'<input type="range" id="'+id+'" min="'+min+'" max="'+max+'" step="'+step+'"><output for="'+id+'"></output></label>'
}
for (const s of sources) {
  const group = document.createElement('div')
  group.className = 'dial'
  group.setAttribute('role','group')
  group.setAttribute('aria-label',s.name)
  group.innerHTML = '<h3>'+s.name+'</h3><small>'+s.family+'</small>'+
    dial('Size',s.id+'Size',80,105,0.1)+dial('Weight',s.id+'Weight',s.low,s.high,1)
  file.append(group)
}
for (let j=0;j<8;j++) {
  const row = byId('scale-table').insertRow()
  row.innerHTML = '<th scope="row">'+(j+1)*100+'</th>'+sources.map(s=>'<td>'+s.weights[j]+'</td>').join('')
}

function proof(id, lines, withGrid) {
  const width = Math.max(...lines.map(row => row.reduce((n,[source,text]) => n + Array.from(text).length*(source ? 1200 : 600),0)))
  const height = lines.length*1500
  let guides = '', letters = ''
  if (withGrid) {
    for (let x=0;x<=width;x+=600) {
      guides += '<path d="M'+x+' 0v1500" '+(x%1200?'stroke-dasharray="22 22"':'')+'/>'
    }
    guides += '<path d="M0 90h6000 M0 1410h6000 M0 750h6000" stroke-dasharray="30 15"/>'
  }
  lines.forEach((line,i) => {
    let x=0
    for (const [source,text] of line) {
      const step = source ? 1200 : 600
      for (const char of text) {
        letters += '<text data-source="'+source+'" x="'+(x+step/2)+'" data-baseline="'+(i*1500+1110)+'" text-anchor="middle" font-family="'+sources[source].id+'">'+char+'</text>'
        x+=step
      }
    }
  })
  byId(id).innerHTML = '<svg viewBox="0 0 '+width+' '+height+'" aria-hidden="true"><g class="lines" fill="none" stroke="#a4b6fa" stroke-width="5">'+guides+'</g><g class="chars" fill="currentColor">'+letters+'</g></svg>'
}
proof('glyphs',[[[0,'Aa'],[1,'한'],[2,'字'],[3,'あ'],[4,'📁']]],true)
const fullLines = [
  [[4,'📁'],[0,' src/'],[1,'한글'],[0,'  128 ms   '],[2,'文件'],[0,'  '],[3,'コード'],[0,'  04  '],[1,'완료'],[0,'   OK']],
  [[4,'🌍'],[0,' dev/'],[2,'中文'],[0,'   94 ms   '],[1,'파일'],[0,'  '],[3,'かな'],[0,'    12  '],[2,'完成'],[0,'   OK']]
]
const shortLines = [
  [[4,'📁'],[0,' A0 '],[1,'한글'],[0,' '],[2,'文件']],
  [[4,'🌍'],[0,' 03 '],[3,'かな'],[0,' '],[1,'완료']]
]

const readingSize = byId('body-size')
readingSize.onchange = () => {
  const size = Number(readingSize.value)
  proof('line',byId('line').clientWidth >= 29.4*size ? fullLines : shortLines,false)
  const svg = byId('line').querySelector('svg')
  svg.style.width = svg.viewBox.baseVal.width*size/1000+'px'
  sources.forEach(paintSource)
}
new ResizeObserver(readingSize.onchange).observe(byId('line'))

let choice = 'optical'
const axis = byId('axis')
function paintSource(s,i) {
  const scale = Number(byId(s.id+'Size').value)/100
  const weight = byId(s.id+'Weight').value
  const emoji = s.id==='Emoji'
  const units = emoji ? 2048*1200/2600 : 1000
  const move = emoji ? 365-700*1200/2600*scale : 365-(365-s.shift)*scale/(s.size/100)
  for (const glyph of byId('optics').querySelectorAll('[data-source="'+i+'"]')) {
    glyph.setAttribute('y',Number(glyph.dataset.baseline)-move)
    glyph.setAttribute('font-size',units*scale)
    glyph.setAttribute('font-weight',weight)
  }
}
function nameMix(active) {
  byId('optical').setAttribute('aria-pressed',active==='optical')
  byId('plain').setAttribute('aria-pressed',active==='plain')
  byId('mode').textContent = active==='manual' ? 'Custom mix' : (active==='plain'?'Equal settings':'Optical fit')+' at '+axis.value
  Array.from(byId('scale-table').rows).forEach((row,i) => row.classList.toggle('active',active==='optical' && i+1===Number(axis.value)/100))
}
function preset(kind) {
  choice = kind
  sources.forEach((s,i) => {
    const size=byId(s.id+'Size'), weight=byId(s.id+'Weight')
    size.value = choice==='optical' ? s.size : 100
    weight.value = choice==='optical' ? s.weights[Number(axis.value)/100-1] : axis.value
    const change = () => { paintSource(s,i); nameMix('manual') }
    range(size.id,change,v=>v+'%')
    range(weight.id,change)
  })
  nameMix(choice)
}
range('axis',() => preset(choice))
readingSize.onchange()
byId('plain').onclick = () => preset('plain')
byId('optical').onclick = () => preset('optical')
toggle('lab-grid','optics','no-grid',true)
toggle('blur','optics','soft')
byId('restore-lab').onclick = () => {
  if (pressed(byId('blur'))) byId('blur').click()
  if (!pressed(byId('lab-grid'))) byId('lab-grid').click()
  axis.value=400
  readingSize.value=16
  readingSize.onchange()
  choice='optical'
  axis.oninput()
}
const revealNumbers = () => {
  if (location.hash==='#numbers') byId('numbers').open=true
}
revealNumbers()
window.addEventListener('hashchange',revealNumbers)
