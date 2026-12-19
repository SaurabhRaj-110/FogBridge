from pathlib import Path
from base64 import b64encode
root=Path(__file__).resolve().parent.parent
app=root/'app'
js=(app/'app.js').read_text()
js=js[:js.index('async function call')]+(root/'infra/offline.js').read_text()+js[js.index('async function update'):]
js=js.replace("params.get('room') || localStorage.getItem('room')","null").replace("localStorage.getItem('owner:'+room) || ","")
js=js[:js.index("      localStorage.setItem")]+js[js.index("      mode='ops'; data=null;"):]
js=js.replace('Connected · v','Offline preview · v')
html=(app/'index.html').read_text().replace('<button id="share"','<button hidden id="share"')
css=(app/'style.css').read_text().replace('/night.svg','data:image/svg+xml;base64,'+b64encode((app/'night.svg').read_bytes()).decode())
html=html.replace('<link rel="stylesheet" href="/style.css">','<style>'+css+'</style>').replace('<script src="/app.js" defer></script>','').replace('</body>','<script>'+js+'</script></body>')
(root/'FogBridge-preview.html').write_text(html)
