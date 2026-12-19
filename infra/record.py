"""Capture a captioned demo from real interactions with the deployed AWS endpoint."""
import re, sys, tempfile, subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright

url=sys.argv[1].rstrip('/')
local = url == "http://127.0.0.1:3000"
if not local and not re.fullmatch(r'https://[a-z0-9]+\.execute-api\.ap-south-1\.amazonaws\.com',url):
    raise SystemExit('Pass the Mumbai HTTP API URL from deploy.sh')
with sync_playwright() as tool, tempfile.TemporaryDirectory() as folder:
    browser=tool.chromium.launch()
    page=browser.new_page(viewport={'width':1440,'height':1050})
    page.set_default_timeout(15000)
    page.goto(url)
    page.locator('#approve').wait_for()
    page.wait_for_function("document.getElementById('runtime').textContent.length>0")
    assert ('Local Python + SQLite' if local else 'AWS Lambda + DynamoDB') in page.locator('#runtime').inner_text()
    captures=[]
    if local:
        import os,html
        log=(Path(os.environ.get('RUNNER_TEMP','.'))/'sam.log').read_text(errors='replace')
        assert 'Invoking server.handler' in log or 'START RequestId' in log, log[-500:]
    def take(title, subtitle, selector='body', seconds=9):
        page.mouse.move(1,1)
        page.evaluate("document.getElementById('caption')?.remove()")
        path=Path(folder)/f'{len(captures):02}.png'
        page.evaluate("""([a,b,selector])=>{
          const old=document.querySelector('#caption');if(old)old.remove();
          const target=document.querySelector(selector);
          const rect=target.getBoundingClientRect();
          const y=rect.top+scrollY;
          const el=document.createElement('div');
          el.id='caption';
          el.style.cssText='position:fixed;inset:auto 0 0;z-index:1000;background:#102d38;color:white;padding:22px 68px;height:140px;font:25px/1.5 Arial';
          const t=document.createElement('div');
          t.style.cssText='font:bold 32px/1.45 Arial;color:#c8f59f';
          t.textContent=a;el.append(t,document.createTextNode(b));document.body.append(el);
          document.body.style.paddingBottom='160px';
          window.scrollTo(0,Math.max(0,y-60));
        }""",[title,subtitle,selector])
        page.screenshot(path=str(path))
        captures.append((path,seconds))
    take('FogBridge   /   The last shuttle','A winter night in Kanpur. Twelve students are waiting. Twelve more are arriving by train.')
    take('Should the driver wait?','Gate estimates include walking time. The shuttle must leave by 22:20. All travel data here is simulated.','.timeline')
    page.locator('#why').click()
    take('Every minute is an option','For each departure, we evaluate 16 arrival combinations. Lower bars mean lower expected cost.')
    page.locator('#minute').focus()
    page.keyboard.press('End')
    take('Waiting for everyone has a price','At 22:20 all 24 can board in the model. But waiting costs 315.6 rider-minutes.','#estimate')
    page.locator('#ops').click()
    take('The starting recommendation is 22:17','The model balances time spent waiting against a 40-minute penalty per missed ride.')
    page.locator('#fog').click()
    page.locator('.time',has_text='22:11').wait_for()
    take('More fog. An earlier departure.','The Delhi group slips by 15 minutes. Even the earliest modelled arrival is beyond the cutoff.')
    take('Eight students need a fallback','Dispatch can see which group needs help. Waiting for that train can no longer get them aboard.','.timeline')
    page.locator('#approve').click()
    page.locator('#approve',has_text='Open rider').wait_for()
    take('A human approves the change','Dispatch approves 22:11. AWS SAM runs the Lambda handler locally with SQLite.' if local else 'Dispatch approves 22:11. The updated trip is stored in DynamoDB.','.timeline')
    room=page.evaluate("localStorage.getItem('room')")
    rider=browser.new_page(viewport={'width':1440,'height':1050})
    rider.goto(url+'/#room='+room)
    rider.locator('#rider').wait_for()
    dispatch,page=page,rider
    take('The rider sees the same plan','Rider 17 gets directions to the campus desk. The app never promises an unbooked ride.')
    page.select_option('#rider','0')
    page.locator('#claim').click()
    page.locator('#claim',has_text='Seat claimed').wait_for()
    take('A rider at Gate 2 checks in','A conditional write protects capacity. A stale update must refresh and retry.')
    if local:
        rider_page=page
        page=browser.new_page(viewport={'width':1440,'height':1050})
        log=(Path(os.environ.get('RUNNER_TEMP','.'))/'sam.log').read_text(errors='replace')
        import subprocess
        ver=subprocess.check_output(['sam','--version'],text=True).strip()
        lines=[l[:105] for l in log.splitlines() if any(t in l for t in ['START RequestId','END RequestId','POST /api','REPORT RequestId','Invoking server.handler'])]
        assert lines
        page.set_content('<body style="padding:65px;background:#112d3a;color:#ccf69b;font:26px monospace"><h1>AWS SAM · Local execution</h1><p>'+html.escape(ver)+'</p><p>$ sam local start-api --warm-containers EAGER --port 3000</p><pre style="color:white;font-size:21px;white-space:pre-wrap">'+html.escape('\n'.join(lines[-10:]))+'</pre></body>')
        take('Inside the local AWS runtime','Actual SAM CLI output from this replay. Cloud deployment uses DynamoDB in place of local SQLite.')
        page.close()
    else:
        take('One real cloud request','The receipt below the rider card shows the Lambda invocation and DynamoDB operation.','#runtime')
    page=dispatch
    page.bring_to_front()
    page.locator('.metrics',has_text='1 / 24').wait_for()
    take('Both views agree','The coordinator now sees one seat claimed. The browser refreshes the room every four seconds.')
    report=page
    page=browser.new_page(viewport={'width':1440,'height':1050})
    import html
    rows=[line.strip('|').split('|') for line in Path('docs/results.md').read_text().splitlines() if line.startswith('|') and '---' not in line]
    table=''.join('<tr>'+''.join('<td style="border-bottom:1px solid #84ad9f;padding:24px">'+html.escape(x)+'</td>' for x in row)+'</tr>' for row in rows)
    page.set_content('<body style="padding:65px;background:#f4f6f3;color:#153b38;font:26px Arial"><h1>Which policy gets riders home?</h1><p>1,000 simulated journeys · Seed 20261219 · Averages per trip</p><table style="background:white;border-collapse:collapse;width:100%;font-size:23px">'+table+'</table><p id="estimate">Lower cost is better. Waiting until cutoff carries more people.</p></body>')
    take('Tested on 1,000 synthetic journeys','85.37 vs 193.88 average rider-minutes of waiting compared with a capped 15-minute rule.')
    take('Where the model loses','In 110 runs the fixed rule scored better. Real deployment needs calibrated local arrival data.','#estimate')
    page=report
    page.locator('#ops').click()
    take('FogBridge   /   A decision people can explain','Show who can make it, who needs a backup and why the shuttle should leave.')
    browser.close()
    playlist=Path(folder)/'shots.txt'
    playlist.write_text(''.join(f"file '{path}'\nduration {seconds}\n" for path,seconds in captures)+f"file '{captures[-1][0]}'\n")
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(playlist),
                    '-vf','fps=24,scale=1234:900,setsar=1,pad=1600:900:182:0:color=0x102d38',
                    '-preset','veryfast','-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart','FogBridge.mp4'],check=True)
    print('Created FogBridge.mp4 from live app captures. Inspect before publishing.')
