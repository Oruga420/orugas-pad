import os,time,json,subprocess,sys
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright
site='http://127.0.0.1:48736'
local=Path(os.environ['LOCALAPPDATA'])
def status():
    try:
        with urlopen(site+'/camara/estado',timeout=1) as r: data=json.load(r)
    except OSError: return None
    if data.get('app')!='Orugas-Cam': raise RuntimeError('Verifica el puerto de Orugas Cam')
    return data
def ensure():
    state=status()
    if state is None:
        script=local/'Programs/Orugas-Cam/estudio-local/local/estudio.py'
        if not script.exists(): raise FileNotFoundError(script)
        subprocess.Popen([sys.executable,'-B',str(script)],cwd=script.parent,creationflags=0x08000000)
        for _ in range(40):
            time.sleep(.25)
            state=status()
            if state: break
    if not state: raise RuntimeError('Orugas Cam no responde')
    return state['active']
def power(page):
    page.bring_to_front()
    button=page.locator('#power')
    if button.inner_text(timeout=5000) in ('Encender cámara','Usar MX Brio'):
        button.click(timeout=5000)
if __name__=='__main__':
    if ensure(): sys.exit(0)
    with sync_playwright() as p:
        profile=local/'OrugasPad'/'Cam'
        browser=p.chromium.launch_persistent_context(str(profile),channel='chrome',headless=False,no_viewport=True,
            ignore_default_args=['--enable-automation'],chromium_sandbox=True,
            args=['--window-size=1080,800','--disable-background-timer-throttling'])
        page=browser.pages[0]
        page.goto(site,wait_until='domcontentloaded')
        power(page)
        while not page.is_closed():
            try:
                page.wait_for_timeout(350)
                wake=profile.parent/'encender'
                if wake.exists():
                    wake.unlink(missing_ok=True)
                    if page.url.startswith(site+'/'): power(page)
            except Exception:
                if not page.is_closed(): raise
