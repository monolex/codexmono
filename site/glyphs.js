const el = id => document.getElementById(id)
const root = '/characters/rc2/'
const book = document.querySelector('.book')
const groups = {
  latin: ['Latin & digits','Compare the curves of O and 0, then follow the alphabet through accented letters and phonetic forms.'],
  hangul: ['Hangul','All modern Korean syllables share the same scale and center. Each one advances two cells.'],
  han: ['Han','The basic CJK Unified Ideographs mapped in EA Hermes use Simplified Chinese forms. Look up a character such as 漢 or 字.'],
  kana: ['Kana','Hiragana, katakana and their extended forms. Compare full-width カ and half-width ｶ.'],
  greek: ['Greek','Greek and polytonic letters, including the symbols that turn up in source code and mathematics.'],
  cyrillic: ['Cyrillic','Cyrillic capitals, lowercase letters, extensions and combining marks.'],
  emoji: ['Emoji','These emoji are complete in a single code point. For keycaps, flags and joined pictures, open Emoji sequences.'],
  sequences: ['Emoji sequences','Each of these fully qualified Unicode 17 sequences combines multiple code points in two cells. Some variants share one monochrome drawing.'],
  icons: ['Nerd icons','Developer icons in private-use slots include terminals, tools, file types and Powerline separators. Names follow Nerd Fonts 3.5.1.'],
  terminal: ['Terminal graphics','Box drawing, block elements and legacy computing symbols. Terminals sometimes draw their own shapes over these cells.'],
  braille: ['Braille','Every eight-dot combination, including the blank pattern. The same positions also form progress indicators.'],
  math: ['Math & arrows','Operators, relations and arrows built for inline expressions.'],
  symbols: ['Symbols','Punctuation, currency, technical signs and other symbols. Some accept an emoji presentation selector.'],
  jamo: ['Hangul jamo','Korean consonants, vowels and compatibility forms. Some join neighboring letters when typed in a line.'],
  'east-asian': ['East Asian forms','Radicals, Bopomofo, full-width punctuation, compatibility ideographs and related forms.'],
  marks: ['Marks & controls','Combining marks sit on a dotted circle here. Invisible characters have code labels. Copying a mark gives you the mark alone.'],
  private: ['Private use','Additional private-use assignments in Hermes. Their meaning depends on the font and application.']
}
const codes = text => Array.from(text,c=>c.codePointAt(0).toString(16).toUpperCase().padStart(4,'0'))
const label = text => codes(text).map(code=>'U+'+code).join(' ')
const hex = text => codes(text).join('-')
const hash = (key,text) => '#'+key+'/'+hex(text)
const counts = {}
let sets, pageSize, current, selected

function parse(text) {
  const value = text.trim()
  if (!value) return text
  if (/^(?:U\+)?[a-f\d]{4,6}(?:[\s-]+(?:U\+)?[a-f\d]{4,6})*$/i.test(value)) {
    const nums = value.split(/[\s-]+/).map(n=>parseInt(n.replace(/^U\+/i,''),16))
    return nums.every(n=>n<=0x10ffff) ? String.fromCodePoint(...nums) : ''
  }
  return value
}

function at(key,index) {
  if (key==='sequences') return sets[key][index]
  for (const [low,high] of sets[key]) {
    if (index<=high-low) return String.fromCodePoint(low+index)
    index-=high-low+1
  }
}

function indexOf(key,text) {
  if (key==='sequences') return sets[key].indexOf(text)
  if (Array.from(text).length!==1) return -1
  const code=text.codePointAt(0)
  let index=0
  for (const [low,high] of sets[key]) {
    if (code<low) break
    if (code<=high) return index+code-low
    index+=high-low+1
  }
  return -1
}

function lookup(event) {
  event.preventDefault()
  const text = parse(el('query').value)
  const key = Object.keys(groups).find(id=>indexOf(id,text)>=0)
  if (!key) {
    el('message').textContent='No entry found. Enter one character, an emoji sequence or a code such as U+D55C.'
    return
  }
  el('query').value=''
  el('query').blur()
  el('message').textContent=''
  const destination=hash(key,text)
  if (location.hash===destination) display()
  else location.hash=destination
}

function pageLink(key,num) {
  return hash(key,at(key,(num-1)*pageSize))
}

function setPaging(key,page,last) {
  const select = el('page')
  select.replaceChildren()
  for (let n=1;n<=last;n++) select.add(new Option('Page '+n+' of '+last,n))
  select.value=page
  for (const [step,id] of [[-1,'previous'],[-1,'back-page'],[1,'next'],[1,'forward-page']]) {
    const link=el(id)
    if (page+step>=1 && page+step<=last) link.href=pageLink(key,page+step)
    else link.removeAttribute('href')
  }
}

const invisible = text => /^[\p{Cc}\p{Cf}\p{Z}\u034F\u2800\uFE00-\uFE0F\uEC03]$/u.test(text)
function drawing(key,text) {
  if (/^[\u2500-\u259F]$/u.test(text)) {
    const ns='http://www.w3.org/2000/svg'
    const cell=document.createElementNS(ns,'svg')
    cell.setAttribute('viewBox','0 0 600 1320')
    cell.classList.add('terminal-cell')
    const glyph=document.createElementNS(ns,'text')
    glyph.setAttribute('y','1020')
    glyph.setAttribute('font-size','1000')
    glyph.textContent=text
    cell.append(glyph)
    return cell
  }
  if (invisible(text)) return hex(text)
  return key==='marks' && /^\p{M}$/u.test(text) ? '◌'+text : text
}
function fillTiles(key,part) {
  el('tiles').replaceChildren(...part.map(([text,name])=>{
    const tile=document.createElement('a')
    tile.href=hash(key,text)
    tile.title=label(text)+' · '+name
    tile.setAttribute('aria-label',tile.title)
    tile.tabIndex=-1
    tile.classList.toggle('blank',invisible(text))
    tile.append(drawing(key,text))
    return tile
  }))
}

function selectTile(index) {
  const [text,name,width]=current.part[index]
  selected=text
  const tile=el('tiles').children[index]
  const old=el('tiles').querySelector('[aria-current]')
  if (old) {
    old.removeAttribute('aria-current')
    old.tabIndex=-1
  }
  tile.tabIndex=0
  tile.setAttribute('aria-current','true')
  const large=el('large')
  large.classList.toggle('blank',invisible(text))
  large.replaceChildren(drawing(current.key,text))
  large.dataset.cells=width/600
  large.style.width=invisible(text) ? '' : Math.max(width/1000,.6)+'em'
  el('label').textContent=displayName(name)
  el('unicode').textContent=label(text)
  el('width').textContent=width===0 ? 'Zero advance' : width===600 ? '1 cell · 600 units' : width===1200 ? '2 cells · 1,200 units' : width+' font units'
  el('copy').textContent='Copy character'
  el('try').href='/#tester/u-'+hex(text)+'/'+el('weight').value
  document.title=label(text)+' · '+groups[current.key][0]+' · CodexMono'
}

function displayName(name) {
  if (name.startsWith('CJK UNIFIED IDEOGRAPH-')) return 'CJK unified ideograph'
  if (name.startsWith('HANGUL SYLLABLE ')) return 'Hangul syllable '+name.slice(16)
  if (name!==name.toUpperCase()) return name
  return name.split(' ').map((word,i)=>word.length===1 || word==='CJK' ? word :
    i===0 ? word[0]+word.slice(1).toLowerCase() : word.toLowerCase()).join(' ')
}

async function display() {
  const address=location.hash
  const [requested,point]=address.slice(1).split('/')
  const key=Object.hasOwn(groups,requested) ? requested : 'latin'
  const text=point ? parse(point) : key==='latin' ? 'A' : at(key,0)
  const index=Math.max(0,indexOf(key,text))
  const page=1+Math.floor(index/pageSize)
  el('message').textContent=''
  if (current?.key!==key || current.page!==page) {
    const path=root+key+'-'+page
    const font=new FontFace('Sheet-'+key+'-'+page,'url('+path+'.woff2)',{weight:'100 800'})
    el('spread').setAttribute('aria-busy','true')
    try {
      const [part]=await Promise.all([fetch(path+'.json').then(r=>r.json()),font.load()])
      if (location.hash!==address) return
      if (current) document.fonts.delete(current.font)
      document.fonts.add(font)
      book.style.setProperty('--page-font',font.family)
      current={key,page,part,font}
      el('group').value=key
      el('set-name').textContent=groups[key][0]
      el('description').textContent=counts[key].toLocaleString('en-US')+(key==='sequences'?' sequences. ':' characters. ')+groups[key][1]
      setPaging(key,page,Math.ceil(counts[key]/pageSize))
      el('interval').textContent=key==='sequences' ? '' : label(part[0][0])+' – '+label(part.at(-1)[0])
      fillTiles(key,part)
    } catch {
      if (location.hash===address) {
        el('message').textContent='This page could not load. '
        const retry=document.createElement('button')
        retry.textContent='Try again'
        retry.onclick=display
        el('message').append(retry)
      }
      return
    }
  }
  selectTile(index%pageSize)
  el('spread').setAttribute('aria-busy','false')
}

function setWeight() {
  const value=el('weight').value
  book.style.setProperty('--weight',value)
  el('value').value=value
  el('weight').style.setProperty('--fill',(value-100)/7+'%')
  if (selected) el('try').href='/#tester/u-'+hex(selected)+'/'+value
}

el('weight').oninput=setWeight
setWeight()
el('copy').onclick=async()=>{
  try {
    await navigator.clipboard.writeText(selected)
    el('copy').textContent='Copied'
  } catch {
    el('query').value=selected
    el('query').select()
    el('message').textContent='The character is selected in the search box. Copy it with your keyboard.'
  }
}
el('tiles').onkeydown=event=>{
  const columns=Number(getComputedStyle(book).getPropertyValue('--columns'))
  const delta={ArrowLeft:-1,ArrowRight:1,ArrowUp:-columns,ArrowDown:columns}[event.key]
  if (!delta || event.altKey || event.metaKey || event.ctrlKey) return
  event.preventDefault()
  const target=el('tiles').children[Array.from(el('tiles').children).indexOf(event.target)+delta]
  if (target) {
    target.focus()
    target.click()
  }
}
for (const id of ['back-page','forward-page','to-tools']) {
  el(id).onclick=event=>{
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
    el('tools').scrollIntoView()
    if (id==='to-tools') el('page').focus({preventScroll:true})
  }
}

async function start() {
  const index=await fetch(root+'index.json').then(r=>r.json())
  sets=index.sets
  pageSize=index.pageSize
  for (const [key,[name]] of Object.entries(groups)) {
    counts[key]=key==='sequences' ? sets[key].length : sets[key].reduce((n,[a,b])=>n+b-a+1,0)
    el('group').add(new Option(name+' · '+counts[key].toLocaleString('en-US'),key))
  }
  el('group').onchange=()=>{location.hash=el('group').value}
  el('page').onchange=()=>{location.hash=pageLink(current.key,Number(el('page').value))}
  el('lookup').onsubmit=lookup
  window.addEventListener('hashchange',display)
  window.addEventListener('pageshow',event=>{if (event.persisted) display()})
  display()
}
start().catch(()=>{el('message').textContent='The character index could not load. Reload this page to try again.'})
