"""Test planı beklenen sonuçları kod çalıştırmadan önce tanımlar.
Her senaryo yeni seed veritabanı ve yerel HTTP sunucusu kullanır.
"""
import argparse
from contextlib import closing
import hashlib
import http.cookiejar
import json
import re
import sqlite3
import sys
import tempfile
import threading
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from wsgiref.simple_server import make_server, WSGIRequestHandler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import app

# ID, requirement, tür, ön koşul/veri, adımlar, beklenen sonuç
PLAN = [
('TC-01','FR-01','Normal / Regresyon','Seed; müşteri 1; cihaz Test Telefon; arıza Ekran kırık','Müşteri 1 seç; talep oluştur; DB kaydını oku','HTTP 200; yeni ID 7, sahip 1, durum Açık.'),
('TC-02','FR-02','Normal / Regresyon','Seed; müşteri 1 yeni talep #7; görevli 6; teknisyen 4','Talep aç; görevli ile teknisyen ata; DB kaydını oku','HTTP 200; #7 teknisyen 4, görevli 6, Atandı.'),
('TC-03','FR-06','Negatif / Regresyon','Seed; teknisyen 4; #1 teklif bekliyor','Onarımı başlatmayı HTTP POST ile dene; DB kaydını oku','HTTP 409; #1 teklif bekler, onarım kaydı 0.'),
('TC-04','FR-03','Normal','Seed; teknisyen 4; #6 Atandı; Fan arızası','Tespit kaydet; DB durum ve tespiti oku','HTTP 200; #6 İncelendi, Fan arızası.'),
('TC-05','FR-03','Negatif','Seed; teknisyen 4; #6; boşluk','Boş tespit gönder; DB durumunu oku','HTTP 400; #6 Atandı, tespit NULL.'),
('TC-06','FR-04','Normal / Entegrasyon','Seed; #6 incelenir; teknisyen 4; 1200','Tespit kaydet; teklif gönder; DB teklif ve talebi oku','HTTP 200; 1200 TL, Müşteri Kararı Bekleniyor, Teklif Onayı Bekleniyor.'),
('TC-07','FR-04 / NFR-03','Sınır değer / Negatif','Seed; #6 incelenir; 0 ve -1','İki geçersiz teklif gönder; DB kaydını oku','Her ikisi HTTP 400; teklif sayısı 0, durum İncelendi.'),
('TC-08','FR-04','Sınır değer','Seed; #6 incelenir; 0.01','En küçük geçerli tutarı gönder; DB tutarını oku','HTTP 200; 0,01 TL saklanır.'),
('TC-09','FR-05','Normal','Seed; müşteri 1; #1 bekliyor','Kabul et; DB teklif ve karar zamanını oku','HTTP 200; teklif Kabul Edildi, talep Onarım Onaylandı, karar zamanı dolu.'),
('TC-10','FR-05 / FR-06','Negatif / Entegrasyon','Seed; müşteri 1; #1; teknisyen 4','Teklifi reddet; onarım başlatmayı dene','Ret HTTP 200; başlatma HTTP 409; Reddedildi, onarım yok.'),
('TC-11','FR-05 / NFR-02','Negatif','Seed; müşteri 2; başka müşteriye ait #1','Müşteri 2 ile #1 kabul POST; DB teklifini oku','HTTP 403; teklif Müşteri Kararı Bekleniyor olarak kalır.'),
('TC-12','FR-06 / FR-07 / FR-08','Entegrasyon','Seed; #1; müşteri 1, teknisyen 4, görevli 6','Kabul; başlat; tamamla; teslim; DB zamanlarını oku','Dört HTTP 200; Teslim Edildi; başlangıç/bitiş/teslim zamanları sıralı, açıklama kayıtlı.'),
('TC-13','FR-08','Negatif','Seed; görevli 6; #2 onarım devam ediyor','Teslim POST; DB teslim kaydını oku','HTTP 409; teslim yok, durum değişmez.'),
('TC-14','FR-08','Negatif','Seed; görevli 6; #4 teslim edildi','Tekrar teslim POST; teslim sayısını oku','HTTP 409; teslim sayısı 1.'),
('TC-15','FR-02 / NFR-02','Negatif','Seed; #7 yeni, görevli 6; teknisyen olmayan müşteri 1','Geçersiz teknisyen ata; DB durumunu oku','HTTP 400; #7 Açık, teknisyen NULL.'),
('TC-16','FR-09','Sınır değer','Seed; #1 2500 TL beklemede; #5 900 TL beklemede','Görevli panelini GET ile aç; uyarı listesini incele','Uyarı yalnızca #1 için görünür; #5 ve kabul edilmiş #2 yok.'),
('TC-17','FR-09','Sınır değer / Negatif','Seed; #6 incelenir; teklif 2499.99','Teklif oluştur; görevli panelini aç','HTTP 200; #6 için uyarı yok, mevcut #1 uyarısı sürer.'),
('TC-18','FR-09','Sınır değer / Entegrasyon','Seed; #6 incelenir; teklif 2500.01','Teklif oluştur; görevli panelini aç','HTTP 200; #6 ve #1 için uyarı görünür.'),
('TC-19','FR-10','Entegrasyon','Seed; #1 2500; müşteri 1','Panelde uyarıyı gör; teklifi kabul et; yeniden aç','Kabul HTTP 200; #1 uyarısı kaybolur; uyarı paneli görünmez.'),
('TC-20','FR-10','Entegrasyon','Seed; #1 2500; müşteri 1','Panelde uyarıyı gör; teklifi reddet; yeniden aç','Ret HTTP 200; #1 uyarısı kaybolur; uyarı paneli görünmez.'),
('TC-21','FR-09 / NFR-02','Negatif / Yetki','Seed; müşteri 2, teknisyen 5; #1 başka sahip/atama','Her iki rolün panelini aç','#1 ve uyarı paneli görünmez; erişilmeyen talep bilgisi yok.'),
('TC-22','NFR-02','Negatif / Yetki matrisi','Seed; 3 rol, 8 işlem','Her işlem için iki yetkisiz rol ile doğrudan POST dene','16/16 HTTP 403; DB tablo içerikleri değişmez.'),
('TC-23','NFR-03','Negatif / Veri bütünlüğü','Seed; hatalı FK, tekrar PK, 0 ve -1 fiyat','Her birini doğrudan DB işleminde dene; bütünlük kontrolü','4/4 IntegrityError; integrity_check ok; foreign_key_check boş.'),
('TC-24','NFR-01','Performans','Seed; 1000 talebe tamamlanan ayrı DB','Vizeye ait iki SQL sorgusunu beşer kez çalıştır; süreyi ölç','Her çalıştırma 2 saniyeden kısa; 1000 talep.'),
('TC-25','FR-01 / FR-02 / FR-03 / FR-04 / FR-05 / FR-06 / FR-07 / FR-08','Uçtan uca / Entegrasyon','Seed; yeni cihaz #7; müşteri 2, görevli 6, teknisyen 5; fiyat 3200','Talep aç, ata, incele, teklif, kabul, başlat, bitir, teslim; DB verilerini ve uyarıyı kontrol et','8 adım HTTP 200; #7 Teslim Edildi; teklif 3200 kabul, onarım ve teslim kayıtlı; uyarı teklif sonrası var, kabul sonrası yok.'),
('TC-26','FR-04','Negatif','Seed; #6 incelenir; 1250 ve 1500','Bir teklif gönder; ikinci teklif gönder; DB sayısını oku','İlk HTTP 200, ikinci HTTP 409; tek teklif ve 1250 TL.'),
]
BASE = {'TC-01','TC-02','TC-03'}

class Quiet(WSGIRequestHandler):
    def log_message(self,*args): pass

class Case:
    def __init__(self, path):
        self.path=path
        self.log=[]
        self.server=make_server('127.0.0.1',0,app.create_app(path),handler_class=Quiet)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.url=f'http://127.0.0.1:{self.server.server_port}'
        self.client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.html=''
    def close(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join()
    def request(self, route='/', form=None):
        data=urllib.parse.urlencode(form).encode() if form is not None else None
        try:
            with self.client.open(self.url+route,data=data,timeout=5) as result:
                status=result.status; self.html=result.read().decode()
        except urllib.error.HTTPError as result:
            status=result.code; self.html=result.read().decode()
        self.log.append(f'HTTP {"POST" if data is not None else "GET"} {route} => {status}')
        return status
    def login(self,uid):
        assert self.request('/session',{'user_id':uid})==200
        self.log.append(f'Demo kullanıcı: {uid}')
    def post(self,action,rid=0,**kwargs):
        match=re.search(r'name="csrf" value="([^"]+)"',self.html)
        # Yetkisiz rolün hiçbir formu görünmese bile kendi imzalı demo çerezindeki token kullanılır.
        token=match.group(1) if match else None
        if token is None:
            for h in self.client.handlers:
                if isinstance(h,urllib.request.HTTPCookieProcessor):
                    token=next(c.value.split('.',1)[1] for c in h.cookiejar if c.name=='tsts')
        self.log.append(f'İşlem: {action}, talep={rid}, veri={kwargs}')
        return self.request('/action',{'csrf':token,'action':action,'request_id':rid,**kwargs})
    def query(self,sql,args=()):
        with closing(app.connect(self.path)) as db, db:
            result=[tuple(r) for r in db.execute(sql,args).fetchall()]
        self.log.append(f'SQL {sql} => {result}')
        return result
    def expect(self,actual,expected):
        self.log.append(f'Karşılaştırma: gerçek={actual!r}; beklenen={expected!r}')
        assert actual==expected, f'{actual!r} != {expected!r}'
    def create(self):
        self.login(1); self.expect(self.post('create',device='Test Telefon',fault='Ekran kırık'),200)
    def diagnose(self):
        self.login(4); self.expect(self.post('diagnose',6,diagnosis='Fan arızası'),200)
    def alerts(self):
        return sorted(int(x) for x in re.findall(r'data-alert-request="(\d+)"',self.html))
    def state(self,rid):
        return self.query('SELECT durum FROM SERVIS_TALEBI WHERE talep_id=?',(rid,))[0][0]
    def snapshot(self):
        with closing(app.connect(self.path)) as db, db:
            return '\n'.join(db.iterdump())
    def run(self,tid):
        E=self.expect; Q=self.query; P=self.post; L=self.login; S=self.state
        if tid=='TC-01':
            self.create(); E(Q('SELECT s.talep_id,c.musteri_id,s.durum FROM SERVIS_TALEBI s JOIN CIHAZ c USING(cihaz_id) WHERE s.talep_id=7'),[(7,1,'Açık')])
        elif tid=='TC-02':
            self.create(); L(6); E(P('assign',7,technician_id=4),200); E(Q('SELECT teknisyen_id,gorevli_id,durum FROM SERVIS_TALEBI WHERE talep_id=7'),[(4,6,'Atandı')])
        elif tid=='TC-03':
            L(4); E(P('start',1),409); E(S(1),'Teklif Onayı Bekleniyor'); E(Q('SELECT count(*) FROM ONARIM WHERE talep_id=1'),[(0,)])
        elif tid=='TC-04':
            self.diagnose(); E(Q('SELECT durum,ariza_tespiti FROM SERVIS_TALEBI WHERE talep_id=6'),[('İncelendi','Fan arızası')])
        elif tid=='TC-05':
            L(4); E(P('diagnose',6,diagnosis='   '),400); E(Q('SELECT durum,ariza_tespiti FROM SERVIS_TALEBI WHERE talep_id=6'),[('Atandı',None)])
        elif tid=='TC-06':
            self.diagnose(); E(P('quote',6,amount='1200'),200); E(Q('SELECT tutar,durum FROM FIYAT_TEKLIFI WHERE talep_id=6'),[(1200,app.PENDING)]); E(S(6),'Teklif Onayı Bekleniyor')
        elif tid=='TC-07':
            self.diagnose(); E(P('quote',6,amount='0'),400); E(P('quote',6,amount='-1'),400); E(Q('SELECT count(*) FROM FIYAT_TEKLIFI WHERE talep_id=6'),[(0,)]); E(S(6),'İncelendi')
        elif tid=='TC-08':
            self.diagnose(); E(P('quote',6,amount='0.01'),200); E(Q('SELECT tutar FROM FIYAT_TEKLIFI WHERE talep_id=6'),[(0.01,)])
        elif tid=='TC-09':
            L(1); E(P('decide',1,decision='accept'),200); E(S(1),'Onarım Onaylandı'); E(Q('SELECT durum,karar_zamani IS NOT NULL FROM FIYAT_TEKLIFI WHERE talep_id=1'),[('Kabul Edildi',1)])
        elif tid=='TC-10':
            L(1); E(P('decide',1,decision='reject'),200); L(4); E(P('start',1),409); E(S(1),'Reddedildi'); E(Q('SELECT count(*) FROM ONARIM WHERE talep_id=1'),[(0,)])
        elif tid=='TC-11':
            L(2); E(P('decide',1,decision='accept'),403); E(Q('SELECT durum FROM FIYAT_TEKLIFI WHERE talep_id=1'),[(app.PENDING,)])
        elif tid=='TC-12':
            L(1); E(P('decide',1,decision='accept'),200); L(4); E(P('start',1),200); E(P('finish',1,description='Ekran değişti'),200); L(6); E(P('deliver',1),200); E(S(1),'Teslim Edildi'); E(Q('SELECT o.baslangic_zamani<=o.bitis_zamani AND o.bitis_zamani<=t.teslim_zamani, o.aciklama FROM ONARIM o JOIN TESLIM t USING(talep_id) WHERE o.talep_id=1'),[(1,'Ekran değişti')])
        elif tid=='TC-13':
            L(6); E(P('deliver',2),409); E(S(2),'Onarım Devam Ediyor'); E(Q('SELECT count(*) FROM TESLIM WHERE talep_id=2'),[(0,)])
        elif tid=='TC-14':
            L(6); E(P('deliver',4),409); E(Q('SELECT count(*) FROM TESLIM WHERE talep_id=4'),[(1,)])
        elif tid=='TC-15':
            self.create(); L(6); E(P('assign',7,technician_id=1),400); E(Q('SELECT durum,teknisyen_id FROM SERVIS_TALEBI WHERE talep_id=7'),[('Açık',None)])
        elif tid=='TC-16':
            L(6); E(self.alerts(),[1]); E('id="rule-alerts"' in self.html,True)
        elif tid in ('TC-17','TC-18'):
            self.diagnose(); E(P('quote',6,amount='2499.99' if tid=='TC-17' else '2500.01'),200); L(6); E(self.alerts(),[1] if tid=='TC-17' else [1,6])
        elif tid in ('TC-19','TC-20'):
            L(6); E(self.alerts(),[1]); L(1); E(P('decide',1,decision='accept' if tid=='TC-19' else 'reject'),200); L(6); E(self.alerts(),[]); E('id="rule-alerts"' in self.html,False)
        elif tid=='TC-21':
            for uid in (2,5):
                L(uid); E(self.alerts(),[]); E('id="rule-alerts"' in self.html,False); E('id="talep-1"' in self.html,False)
        elif tid=='TC-22':
            before=self.snapshot()
            allowed={'create':1,'assign':6,'diagnose':4,'quote':4,'decide':1,'start':4,'finish':4,'deliver':6}
            for act,uid in allowed.items():
                for other in {1,4,6}-{uid}:
                    L(other); E(P(act,1),403)
            E(self.snapshot(),before)
        elif tid=='TC-23':
            with closing(app.connect(self.path)) as db, db:
                bad=["INSERT INTO CIHAZ VALUES(99,999,'Test')","INSERT INTO KULLANICI VALUES(1,'Test','Müşteri')","INSERT INTO FIYAT_TEKLIFI VALUES(99,6,0,'Müşteri Kararı Bekleniyor',NULL)","INSERT INTO FIYAT_TEKLIFI VALUES(99,6,-1,'Müşteri Kararı Bekleniyor',NULL)"]
                for sql in bad:
                    try: db.execute(sql); raise AssertionError('Geçersiz veri kabul edildi')
                    except sqlite3.IntegrityError as ex: self.log.append(f'{sql} => {ex}'); db.rollback()
            E(Q('PRAGMA integrity_check'),[('ok',)]); E(Q('PRAGMA foreign_key_check'),[])
        elif tid=='TC-24':
            with closing(app.connect(self.path)) as db, db:
                db.executemany("INSERT INTO SERVIS_TALEBI(cihaz_id,teknisyen_id,ariza_aciklamasi,durum) VALUES (1,4,'Performans testi','Atandı')",[()]*994)
                db.executemany("INSERT INTO FIYAT_TEKLIFI(talep_id,tutar) VALUES (?,100)",[(i,) for i in range(7,1001)])
            E(Q('SELECT count(*) FROM SERVIS_TALEBI'),[(1000,)])
            statements=[s.strip() for s in (ROOT/'queries.sql').read_text(encoding='utf-8-sig').split(';') if s.strip()]
            E(len(statements),2)
            with closing(app.connect(self.path)) as db, db:
                for i,sql in enumerate(statements,1):
                    times=[]
                    for _ in range(5):
                        t=time.perf_counter(); results=db.execute(sql).fetchall(); times.append(time.perf_counter()-t)
                    self.log.append(f'Sorgu {i}: {len(results)} satır; süreler (ms)={[round(t*1000,3) for t in times]}')
                    E(max(times)<2,True)
        elif tid=='TC-25':
            L(2); E(P('create',device='Demo Tablet',fault='Şarj olmuyor'),200); L(6); E(P('assign',7,technician_id=5),200); L(5); E(P('diagnose',7,diagnosis='Soket arızası'),200); E(P('quote',7,amount='3200'),200); E(self.alerts(),[7]); L(2); E(P('decide',7,decision='accept'),200); E(self.alerts(),[]); L(5); E(P('start',7),200); E(P('finish',7,description='Soket değişti'),200); L(6); E(P('deliver',7),200); E(S(7),'Teslim Edildi'); E(Q('SELECT f.tutar,f.durum,o.aciklama,t.gorevli_id FROM FIYAT_TEKLIFI f JOIN ONARIM o USING(talep_id) JOIN TESLIM t USING(talep_id) WHERE f.talep_id=7'),[(3200,'Kabul Edildi','Soket değişti',6)])
        elif tid=='TC-26':
            self.diagnose(); E(P('quote',6,amount='1250'),200); E(P('quote',6,amount='1500'),409); E(Q('SELECT count(*),tutar FROM FIYAT_TEKLIFI WHERE talep_id=6'),[(1,1250)])

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--phase',choices=['baseline','final'],default='final')
    args=parser.parse_args()
    target=ROOT/'evidence'/args.phase
    target.mkdir(parents=True,exist_ok=True)
    report={'phase':args.phase,'run_utc':datetime.now(timezone.utc).isoformat(),'python':sys.version,'sqlite':sqlite3.sqlite_version,
            'app_sha256':hashlib.sha256((ROOT/'app.py').read_bytes()).hexdigest(),
            'schema_sha256':hashlib.sha256((ROOT/'schema.sql').read_bytes()).hexdigest(),
            'seed_sha256':hashlib.sha256((ROOT/'seed.sql').read_bytes()).hexdigest(),'tests':[]}
    for tid,req,typ,pre,steps,expected in PLAN:
        if args.phase=='baseline' and tid not in BASE: continue
        result='PASS'; actual='Tüm beklenen karşılaştırmalar eşleşti.'
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'test.db'; app.initialize(path); case=Case(path)
            try: case.run(tid)
            except AssertionError as ex: result='FAIL'; actual=str(ex); case.log.append(traceback.format_exc())
            except Exception as ex: result='BLOCKED'; actual=f'{type(ex).__name__}: {ex}'; case.log.append(traceback.format_exc())
            finally: case.close()
        log='\n'.join([tid+' | '+req+' | '+typ,'Ön koşul/veri: '+pre,'Adımlar: '+steps,'Beklenen: '+expected, *case.log,'Sonuç: '+result+' | '+actual])
        (target/(tid+'.txt')).write_text(log+'\n',encoding='utf-8')
        report['tests'].append(dict(id=tid,requirement=req,type=typ,precondition=pre,steps=steps,expected=expected,actual=actual,result=result,evidence=f'evidence/{args.phase}/{tid}.txt',jira_bug=None,observations=case.log))
        print(f'{tid}: {result} | {actual}',flush=True)
    (target/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    counts={k:sum(t['result']==k for t in report['tests']) for k in ['PASS','FAIL','BLOCKED']}
    print(counts,flush=True)
    return int(counts['FAIL']+counts['BLOCKED']>0)
if __name__=='__main__': sys.exit(main())
