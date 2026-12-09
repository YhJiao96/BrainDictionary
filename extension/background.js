// BrainDictionary 插件后台：右键菜单 / 快捷键 → 打开侧边栏，并把选中的文字交给侧边栏。
// 文字只存在浏览器本地的 session 存储里，由侧边栏用 postMessage 交给查看器页面，不放进网址。

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({ id: 'braindict', title: chrome.i18n.getMessage('menu'), contexts: ['selection'] })
  chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true })
})

const send = text => chrome.storage.session.set({ query: { text, t: Date.now() } })

chrome.contextMenus.onClicked.addListener((info, tab) => {
  if (info.menuItemId !== 'braindict') return
  chrome.sidePanel.open({ windowId: tab.windowId })        // 必须在用户操作的同步回调里调用
  send(info.selectionText ?? '')
})

chrome.commands.onCommand.addListener((command, tab) => {
  if (command !== 'lookup-selection' || !tab) return
  chrome.sidePanel.open({ windowId: tab.windowId })
  chrome.scripting.executeScript({ target: { tabId: tab.id }, func: () => String(getSelection()) })
    .then(r => { const text = r?.[0]?.result; if (text) send(text) })
    .catch(() => {})        // 浏览器内置页面、PDF 阅读器等不允许读取选区：只打开侧边栏
})
