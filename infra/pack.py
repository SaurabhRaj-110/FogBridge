"""Build a single CloudFormation SAM template without an S3 deployment bucket."""
from pathlib import Path
import json
root = Path(__file__).resolve().parent.parent
app = root/'app'
assets = {('/' if n=='index.html' else '/'+n):(app/n).read_text() for n in
          ('index.html','style.css','night.svg','app.js')}
code=(app/'engine.py').read_text()+'\nASSETS = '+repr(assets)+'\n'
source=(app/'server.py').read_text().replace('from engine import change, initial, plan','')
lookup="(ROOT / (path[1:] or 'index.html')).read_text()"
assert lookup in source
code+=source.replace(lookup,'ASSETS[path]')
compile(code,'index.py','exec')
template=(root/'template.yaml').read_text()
template=template.replace('CodeUri: app/', 'InlineCode: '+json.dumps(code,ensure_ascii=False)).replace('server.handler','index.handler')
# JSON-style YAML scalars must preserve Python escapes and line breaks.
assert len(template.encode()) < 51200, 'Inline template too large. Use sam deploy instead.'
(root/'FogBridge.yaml').write_text(template)
