"""Однократное извлечение параметров из НИР_3 и выгрузки. Для повторного обучения не требуется."""
import csv, hashlib, io, json, re, sys, zipfile
from pathlib import Path
from docx import Document
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
folder = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parents[1]/'К сдаче/Финальная версия'
doc = next(folder.glob('*_НИР_3.edited.docx'))
arc = next(folder.glob('*_НИР_3_Выгрузки_Business_Studio.zip'))
z = zipfile.ZipFile(arc)
def read_csv(part):
    buf = z.read(next(x for x in z.namelist() if x.endswith(part))).decode('utf-8-sig')
    return list(csv.DictReader(io.StringIO(buf)))
def sec(t):
    h,m,s = map(int,t.split(':'))
    return 3600*h+60*m+s
def rows(i):
    return [[c.text for c in r.cells] for r in tables[i].rows[1:]]
tables = Document(doc).tables
pdf = PdfReader(io.BytesIO(z.read(next(x for x in z.namelist() if '05 -' in x))))
report = ' '.join(pdf.pages[0].extract_text().split())
assert all(v in report for v in ['21.12.2025 09:00:00','30.12.2025 18:00:00','13:35:14','1 017,01'])
totals = read_csv('Итоги 20 запусков.csv')
steps = read_csv('Результаты по операциям.csv')
run = next(r for r in totals if r['Код запуска']=='001C')
assert run['Завершено']==run['Создано экземпляров']=='63'
actual = {r['Процесс или шаг'].split()[0]:r for r in steps if r['Код запуска']=='001C' and r['Основной процесс']=='0'}
assert 'осмотр' in actual['A8']['Процесс или шаг'] and 'Подтвердить' in actual['A7']['Процесс или шаг']
roles = {a:(i,r[0],int(r[2])) for i,r in enumerate(rows(7)) for a in r[1].split(', ')}
operations=[]
for a,name,work,queue,full,cost in rows(6):
    code = {'A7':'A8','A8':'A7'}.get(a,a)
    n=int(actual[code]['Завершено'])
    assert n==(16 if a=='A7' else 63)
    operations.append([a,name,*roles[a],sec(work),sec(queue),n,code,actual[code]['Процесс или шаг']])
assert len(operations)==15
with (ROOT/'data/operations.csv').open('w',encoding='utf-8-sig',newline='') as f:
    out=csv.writer(f)
    out.writerow('id,name,role_id,role,rub_per_h,service_s,reference_queue_s,visits,export_id,export_name'.split(','))
    out.writerows(operations)
ref=dict(sources={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (doc,arc)},
         run='001C',start='2025-12-21T09:00:00',end='2025-12-30T18:00:00',hours=225,
         jobs=int(run['Завершено']),duration_s=sec(rows(5)[6][2]),cost_rub=1017.01,
         weighted_service_s=sum(r[5]*r[7] for r in operations)/63,
         weighted_queue_s=sum(r[6]*r[7] for r in operations)/63)
print(ref)
(ROOT/'data/reference.json').write_text(json.dumps(ref,ensure_ascii=False,indent=2),encoding='utf8')
