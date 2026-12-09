// 侧边栏：里面嵌的是在线的 BrainDictionary 查看器。查看器加载好后会发来 ready，这时把待查的文字交给它；
// 之后每次右键 / 快捷键选了新文字，直接发过去，不重新加载 3D。
const ORIGIN = 'https://yhjiao96.github.io'
const frame = document.getElementById('viewer')
let ready = false, pending = null, last = 0

function push() {
  if (!ready || !pending) return
  frame.contentWindow.postMessage({ type: 'braindict:q', text: pending.text }, ORIGIN)
  last = pending.t
  pending = null
}
function take(q) {
  if (!q || q.t <= last || !q.text) return
  pending = q
  push()
}

window.addEventListener('message', e => {
  if (e.origin !== ORIGIN || e.source !== frame.contentWindow || e.data?.type !== 'braindict:ready') return
  ready = true
  push()
})
chrome.storage.session.get('query').then(r => take(r.query))
chrome.storage.onChanged.addListener((changes, area) => { if (area === 'session' && changes.query) take(changes.query.newValue) })
