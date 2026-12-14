"""Упаковка обученной сети, шрифтов и интерфейса в один локальный файл."""
import base64, json, csv
from sim import ROOT, OUT
web=ROOT/'web'
def read(name):
    return (web/name).read_text(encoding='utf-8-sig')
def records(name):
    with (OUT/name).open(encoding='utf-8-sig') as f:
        return [{k:(float(v) if k in ('MAE_h','RMSE_h','R2') else v) for k,v in row.items()} for row in csv.DictReader(f)]
data=json.loads((ROOT/'models/networks.json').read_text())
data.update(scores=[r for r in records('metrics.csv') if r['split']=='test'],groups=records('by_load.csv'))
style=read('style.css')
for code,lang in [('CYR','cyrillic'),('LAT','latin')]:
    style=style.replace('__'+code+'__',base64.b64encode((web/f'onest-{lang}-wght-normal.woff2').read_bytes()).decode())
html=read('template.html').replace('__STYLE__',style).replace('__SCRIPT__',read('warehouse.js')+'\n'+read('app.js')).replace('__DATA__',json.dumps(data))
html=html.replace('<head>','<head><!-- '+read('LICENSE')+' -->')
(ROOT/'Прогноз.html').write_text(html,encoding='utf8')
# Та же автономная страница для GitHub Pages.
(ROOT/'docs').mkdir(exist_ok=True)
(ROOT/'docs/index.html').write_bytes((ROOT/'Прогноз.html').read_bytes())
