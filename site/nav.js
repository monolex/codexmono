const menuButton = document.querySelector('.menu-toggle')
const mast = document.querySelector('.mast')
const menuLinks = mast.querySelectorAll('a[href^="/#"]')
const hideMenu = () => menuButton.setAttribute('aria-expanded','false')
if (location.pathname==='/compare') mast.querySelector('[href="/compare"]').setAttribute('aria-current','page')
if (location.pathname==='/') {
  for (const link of menuLinks) link.setAttribute('href',link.hash)
}

menuButton.onclick = () => menuButton.setAttribute('aria-expanded',menuButton.getAttribute('aria-expanded')!=='true')
document.addEventListener('click',event => {
  if (!menuButton.contains(event.target)) hideMenu()
})
document.addEventListener('focusin',event => {
  if (!event.target.closest('#menu,.menu-toggle')) hideMenu()
})
document.addEventListener('keydown',event => {
  if (event.key==='Escape' && menuButton.getAttribute('aria-expanded')==='true') {
    hideMenu()
    menuButton.focus()
  }
})
matchMedia('(max-width:965px)').addEventListener('change',hideMenu)
window.addEventListener('pageshow',hideMenu)

function markSection() {
  let current = ''
  if (location.pathname==='/glyphs') current = '#characters'
  if (location.pathname.startsWith('/notes/')) current = '#notes'
  if (location.pathname==='/') {
    for (const a of menuLinks) {
      if (document.querySelector(a.hash).getBoundingClientRect().top<=mast.offsetHeight+80) current=a.hash
    }
    if (window.scrollY+window.innerHeight>=document.documentElement.scrollHeight-2) current='#download'
  }
  for (const a of menuLinks) {
    if (a.hash===current) a.setAttribute('aria-current','location')
    else a.removeAttribute('aria-current')
  }
}
window.addEventListener('pageshow',markSection)
if (location.pathname==='/') {
  window.addEventListener('scroll',markSection,{passive:true})
  window.addEventListener('resize',markSection)
}
window.addEventListener('hashchange',hideMenu)
