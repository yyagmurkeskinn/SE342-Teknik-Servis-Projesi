"""Teknik Servis ve Tamir Takip Sistemi - Python 3 / SQLite."""
import argparse
from contextlib import closing
import hashlib
import hmac
import html
import os
import secrets
import sqlite3
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server
from alerts import eligible_alerts, THRESHOLD

ROOT = Path(__file__).resolve().parent
STATES = ['Açık', 'Atandı', 'İncelendi', 'Teklif Onayı Bekleniyor',
          'Onarım Onaylandı', 'Onarım Devam Ediyor', 'Onarım Tamamlandı', 'Reddedildi', 'Teslim Edildi']
CUSTOMER, TECH, OFFICER = 'Müşteri', 'Teknisyen', 'Servis Görevlisi'
PENDING = 'Müşteri Kararı Bekleniyor'

def connect(path):
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys = ON')
    return db

def initialize(path):
    if Path(path).exists():
        raise FileExistsError('Veritabanı zaten var; mevcut veriler silinmedi.')
    with closing(connect(path)) as db, db:
        db.executescript((ROOT/'schema.sql').read_text(encoding='utf-8-sig'))
        db.executescript((ROOT/'seed.sql').read_text(encoding='utf-8-sig'))

def now():
    return datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')

class RuleError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status

def require(condition, message, status=400):
    if not condition:
        raise RuleError(message, status)

def clean(value, name, limit=500):
    value = value.strip()
    require(0 < len(value) <= limit, f'{name} 1–{limit} karakter olmalıdır.')
    return value

def positive_amount(value):
    try:
        n = Decimal(value.strip())
        require(n.is_finite() and Decimal('0') < n <= Decimal('99999999.99')
                and n == n.quantize(Decimal('.01')), 'Tutar 0,01–99.999.999,99 TL ve en fazla iki ondalık olmalıdır.')
        return float(n)
    except InvalidOperation:
        raise RuleError('Geçerli bir tutar girin.')

def integer(value):
    try:
        return int(value)
    except (ValueError, TypeError):
        raise RuleError('Geçerli bir kayıt seçin.')

def visible_requests(db, user):
    where, args = '', ()
    if user['rol'] == CUSTOMER:
        where, args = 'WHERE c.musteri_id = ?', (user['kullanici_id'],)
    elif user['rol'] == TECH:
        where, args = 'WHERE s.teknisyen_id = ?', (user['kullanici_id'],)
    return db.execute(f'''
        SELECT s.*, c.cihaz_bilgisi, c.musteri_id, m.ad_soyad AS musteri,
               t.ad_soyad AS teknisyen, f.tutar, f.durum AS teklif_durumu,
               f.karar_zamani, o.baslangic_zamani, o.bitis_zamani,
               o.aciklama AS onarim_aciklamasi, tes.teslim_zamani
        FROM SERVIS_TALEBI s JOIN CIHAZ c ON c.cihaz_id=s.cihaz_id
        JOIN KULLANICI m ON m.kullanici_id=c.musteri_id
        LEFT JOIN KULLANICI t ON t.kullanici_id=s.teknisyen_id
        LEFT JOIN FIYAT_TEKLIFI f ON f.talep_id=s.talep_id
        LEFT JOIN ONARIM o ON o.talep_id=s.talep_id
        LEFT JOIN TESLIM tes ON tes.talep_id=s.talep_id
        {where} ORDER BY s.talep_id DESC
    ''', args).fetchall()

def operate(db, user, form):
    action = form.get('action', '')
    uid, role = user['kullanici_id'], user['rol']
    roles = {'create': CUSTOMER, 'assign': OFFICER, 'diagnose': TECH, 'quote': TECH,
             'decide': CUSTOMER, 'start': TECH, 'finish': TECH, 'deliver': OFFICER}
    require(action in roles, 'Bilinmeyen işlem.')
    require(role == roles[action], 'Bu işlem için yetkiniz yok.', 403)
    if action == 'create':  # FR-01
        device = clean(form.get('device', ''), 'Cihaz bilgisi', 200)
        fault = clean(form.get('fault', ''), 'Arıza açıklaması')
        cid = db.execute('INSERT INTO CIHAZ(musteri_id,cihaz_bilgisi) VALUES (?,?)', (uid, device)).lastrowid
        rid = db.execute('INSERT INTO SERVIS_TALEBI(cihaz_id,ariza_aciklamasi) VALUES (?,?)', (cid, fault)).lastrowid
        return f'Talep #{rid} açıldı.'
    rid = integer(form.get('request_id'))
    row = db.execute('''SELECT s.*, c.musteri_id FROM SERVIS_TALEBI s
                        JOIN CIHAZ c ON c.cihaz_id=s.cihaz_id WHERE s.talep_id=?''', (rid,)).fetchone()
    require(row is not None, 'Talep bulunamadı.', 404)
    if role == TECH:
        require(row['teknisyen_id'] == uid, 'Bu talep size atanmamış.', 403)
    if role == CUSTOMER:
        require(row['musteri_id'] == uid, 'Bu talep size ait değil.', 403)
    state = row['durum']
    if action == 'assign':  # FR-02
        require(state == 'Açık' and row['teknisyen_id'] is None, 'Sadece atanmamış açık taleplere teknisyen atanabilir.', 409)
        tid = integer(form.get('technician_id'))
        require(db.execute('SELECT 1 FROM KULLANICI WHERE kullanici_id=? AND rol=?', (tid, TECH)).fetchone(), 'Geçerli bir teknisyen seçin.')
        db.execute('UPDATE SERVIS_TALEBI SET teknisyen_id=?,gorevli_id=? WHERE talep_id=?', (tid, uid, rid))
        next_state = 'Atandı'
    elif action == 'diagnose':  # FR-03
        require(state == 'Atandı', 'Talep incelemeye uygun değil.', 409)
        diagnosis = clean(form.get('diagnosis', ''), 'Arıza tespiti')
        db.execute('UPDATE SERVIS_TALEBI SET ariza_tespiti=? WHERE talep_id=?', (diagnosis, rid))
        next_state = 'İncelendi'
    elif action == 'quote':  # FR-04
        require(state == 'İncelendi', 'Teklif yalnızca inceleme sonrasında oluşturulur.', 409)
        amount = positive_amount(form.get('amount', ''))
        db.execute('INSERT INTO FIYAT_TEKLIFI(talep_id,tutar) VALUES (?,?)', (rid, amount))
        next_state = 'Teklif Onayı Bekleniyor'
    elif action == 'decide':  # FR-05
        require(state == 'Teklif Onayı Bekleniyor', 'Talep müşteri kararı beklemiyor.', 409)
        decision = form.get('decision')
        require(decision in ('accept', 'reject'), 'Kabul veya ret seçin.')
        qstate = 'Kabul Edildi' if decision == 'accept' else 'Reddedildi'
        changed = db.execute('UPDATE FIYAT_TEKLIFI SET durum=?,karar_zamani=? WHERE talep_id=? AND durum=?',
                   (qstate, now(), rid, PENDING)).rowcount
        require(changed == 1, 'Bekleyen teklif bulunamadı.', 409)
        next_state = 'Onarım Onaylandı' if decision == 'accept' else 'Reddedildi'
    elif action == 'start':  # FR-06
        require(state == 'Onarım Onaylandı', 'Teklif kabul edilmeden onarım başlatılamaz.', 409)
        require(db.execute("SELECT 1 FROM FIYAT_TEKLIFI WHERE talep_id=? AND durum='Kabul Edildi'", (rid,)).fetchone(),
                'Kabul edilmiş teklif bulunamadı.', 409)
        db.execute('INSERT INTO ONARIM(talep_id,baslangic_zamani) VALUES (?,?)', (rid, now()))
        next_state = 'Onarım Devam Ediyor'
    elif action == 'finish':  # FR-07
        require(state == 'Onarım Devam Ediyor', 'Onarım devam etmiyor.', 409)
        description = clean(form.get('description', ''), 'Yapılan işlem')
        changed = db.execute('UPDATE ONARIM SET bitis_zamani=?,aciklama=? WHERE talep_id=? AND bitis_zamani IS NULL',
                             (now(), description, rid)).rowcount
        require(changed == 1, 'Aktif onarım bulunamadı.', 409)
        next_state = 'Onarım Tamamlandı'
    else:  # FR-08
        require(state == 'Onarım Tamamlandı', 'Yalnızca onarımı tamamlanan cihaz teslim edilebilir.', 409)
        db.execute('INSERT INTO TESLIM(talep_id,gorevli_id,teslim_zamani) VALUES (?,?,?)', (rid, uid, now()))
        next_state = 'Teslim Edildi'
    db.execute('UPDATE SERVIS_TALEBI SET durum=? WHERE talep_id=?', (next_state, rid))
    return f'Talep #{rid}: {next_state}'

def e(value):
    return html.escape(str(value if value is not None else '—'), quote=True)

def money(value):
    return f'{value:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.') + ' TL'

def form_action(action, token, rid='', fields='', label='Kaydet', kind=''):
    return f'<form method="post" action="/action" class="inline"><input type="hidden" name="csrf" value="{e(token)}"><input type="hidden" name="action" value="{e(action)}"><input type="hidden" name="request_id" value="{e(rid)}">{fields}<button class="{kind}">{e(label)}</button></form>'

def task_action(row, user, techs, token):
    rid, state, role = row['talep_id'], row['durum'], user['rol']
    def f(action, label, fields='', kind=''):
        return form_action(action, token, rid, fields, label, kind)
    if role == OFFICER and state == 'Açık':
        opts = ''.join(f'<option value="{t["kullanici_id"]}">{e(t["ad_soyad"])}</option>' for t in techs)
        return f('assign', 'Teknisyen ata', '<label>Teknisyen<select name="technician_id" required>'+opts+'</select></label>')
    if role == TECH and state == 'Atandı':
        return f('diagnose', 'Tespiti kaydet', '<label>Arıza tespiti<input name="diagnosis" required maxlength="500" placeholder="Tespit edilen arıza"></label>')
    if role == TECH and state == 'İncelendi':
        return f('quote', 'Teklif gönder', '<label>Teklif (TL)<input name="amount" type="number" min=".01" max="99999999.99" step=".01" required placeholder="2500.00"></label>')
    if role == CUSTOMER and state == 'Teklif Onayı Bekleniyor':
        return f('decide', 'Kabul et', '<input type="hidden" name="decision" value="accept">') + f('decide', 'Reddet', '<input type="hidden" name="decision" value="reject">', 'danger')
    if role == TECH and state == 'Onarım Onaylandı':
        return f('start', 'Onarımı başlat')
    if role == TECH and state == 'Onarım Devam Ediyor':
        return f('finish', 'Onarımı tamamla', '<label>Yapılan işlem<input name="description" required maxlength="500" placeholder="Onarım açıklaması"></label>')
    if role == OFFICER and state == 'Onarım Tamamlandı':
        return f('deliver', 'Teslimi kaydet')
    return '<span class="muted">Bu aşamada işlem yok</span>'

def render(db, user, token, message='', error=False):
    users = db.execute('SELECT * FROM KULLANICI ORDER BY kullanici_id').fetchall()
    techs = [u for u in users if u['rol'] == TECH]
    rows = visible_requests(db, user)
    active = sum(r['durum'] not in ('Reddedildi', 'Teslim Edildi') for r in rows)
    waiting = sum(r['teklif_durumu'] == PENDING for r in rows)
    finished = sum(r['durum'] == 'Teslim Edildi' for r in rows)
    options = ''.join(f'<option value="{u["kullanici_id"]}" {"selected" if u["kullanici_id"] == user["kullanici_id"] else ""}>{e(u["ad_soyad"])} · {e(u["rol"])}</option>' for u in users)
    new_request = ''
    if user['rol'] == CUSTOMER:
        new_request = '<section class="panel"><h2>Yeni servis talebi</h2>'+form_action('create', token, fields='<label>Cihaz bilgisi<input name="device" maxlength="200" required placeholder="Örn. Lenovo Laptop"></label><label>Arıza açıklaması<input name="fault" maxlength="500" required placeholder="Sorunu açıklayın"></label>', label='Talep oluştur')+'</section>'
    cards = []
    for r in rows:
        info = ''.join(f'<div><span>{e(k)}</span><strong>{e(v)}</strong></div>' for k,v in [
            ('Müşteri', r['musteri']), ('Teknisyen', r['teknisyen']), ('Arıza', r['ariza_aciklamasi']), ('Tespit', r['ariza_tespiti']),
            ('Teklif', money(r['tutar']) if r['tutar'] is not None else None), ('Teklif durumu', r['teklif_durumu']),
            ('Onarım', r['onarim_aciklamasi']), ('Teslim zamanı (UTC)', r['teslim_zamani'])])
        color = 'done' if r['durum']=='Teslim Edildi' else 'closed' if r['durum']=='Reddedildi' else 'waiting' if r['durum']=='Teklif Onayı Bekleniyor' else 'active'
        cards.append(f'<article class="ticket" id="talep-{r["talep_id"]}"><div class="tickethead"><div><span class="eyebrow">TALEP #{r["talep_id"]}</span><h3>{e(r["cihaz_bilgisi"])}</h3></div><span class="status {color}">{e(r["durum"])}</span></div><div class="facts">{info}</div><div class="actions">{task_action(r,user,techs,token)}</div></article>')
    alerts = eligible_alerts(rows)  # FR-09: role-filtered live DB records
    alert_panel = ''
    if alerts:  # FR-10: no stale saved alert; re-evaluated on every render
        items = ''.join(f'<li data-alert-request="{r["talep_id"]}"><a href="#talep-{r["talep_id"]}">Talep #{r["talep_id"]} · {e(r["cihaz_bilgisi"])}</a> — <span class="amount">{money(r["tutar"])}</span> · Müşteri kararı bekleniyor</li>' for r in alerts)
        alert_panel = f'<section id="rule-alerts" class="alertpanel" aria-label="Kurallı uyarılar"><h2>Dikkat gerektiren teklifler ({len(alerts)})</h2><p>{money(THRESHOLD)} ve üzeri, henüz müşteri kararı alınmamış teklifler.</p><ul>{items}</ul></section>' 
    return f'''<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TSTS | Teknik Servis</title><link rel="stylesheet" href="/static/style.css"></head>
    <body><div class="shell"><aside><div class="brand"><span class="logo">TS</span><div>Teknik Servis<small>VE TAMİR TAKİP</small></div></div><nav><a href="#overview" class="selected">Genel bakış</a><a href="#requests">Servis talepleri</a></nav><div class="asidefoot">SE342 · Final projesi<br>Yağmur Keskin</div></aside><main><header><div><div class="eyebrow">SERVİS YÖNETİMİ</div><h1>Servis takip paneli</h1><p>Arıza kaydından cihaz teslimine kadar tüm süreç.</p></div><form action="/session" method="post" class="profile"><label>Demo kullanıcı seçimi<select name="user_id">{options}</select></label><button>Değiştir</button></form></header>
    <div class="demo">Eğitim amaçlı demo · Rol seçimi gerçek kimlik doğrulama değildir.</div>
    {'<div role="alert" class="notice '+('error' if error else 'success')+'">'+e(message)+'</div>' if message else ''}
    <section id="overview" class="metrics"><div><span>Görünen talepler</span><b>{len(rows)}</b></div><div><span>Açık süreç</span><b>{active}</b></div><div><span>Teklif bekleyen</span><b>{waiting}</b></div><div><span>Teslim edilen</span><b>{finished}</b></div></section>
    {new_request}{alert_panel}<section id="requests"><div class="sectionhead"><h2>Servis talepleri</h2><span>{len(rows)} kayıt</span></div><div class="tickets">{''.join(cards) or '<div class="panel">Görüntülenebilir talep bulunamadı.</div>'}</div></section><footer>SQLite veritabanı · SE342 Software Validation and Testing</footer></main></div></body></html>'''

def create_app(path):
    secret = secrets.token_bytes(32)
    def signature(uid):
        return hmac.new(secret, str(uid).encode(), hashlib.sha256).hexdigest()
    def cookie(uid):
        return f'tsts={uid}.{signature(uid)}; Path=/; HttpOnly; SameSite=Lax'
    def user_id(environ):
        for item in environ.get('HTTP_COOKIE','').split(';'):
            name, sep, value = item.strip().partition('=')
            if name == 'tsts' and sep:
                uid, sep, sign = value.partition('.')
                if sep and uid.isascii() and uid.isdigit() and len(uid) < 10 and sign.isascii() and hmac.compare_digest(sign, signature(uid)):
                    return int(uid)
        return 6
    def app(environ, start_response):
        method, route = environ['REQUEST_METHOD'], environ['PATH_INFO']
        def respond(body, status=200, headers=None, ctype='text/html; charset=utf-8'):
            reasons = {200:'OK',303:'See Other',400:'Bad Request',403:'Forbidden',404:'Not Found',409:'Conflict',413:'Payload Too Large',500:'Internal Server Error'}
            data = body if isinstance(body, bytes) else body.encode('utf-8')
            start_response(f'{status} {reasons[status]}', [('Content-Type',ctype),('Content-Length',str(len(data))),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('Content-Security-Policy',"default-src 'self'; style-src 'self'; script-src 'none'; form-action 'self'; frame-ancestors 'none'")] + (headers or []))
            return [data]
        if route == '/static/style.css' and method == 'GET':
            return respond((ROOT/'static'/'style.css').read_bytes(), ctype='text/css; charset=utf-8')
        db = connect(path)
        try:
            uid = user_id(environ)
            user = db.execute('SELECT * FROM KULLANICI WHERE kullanici_id=?', (uid,)).fetchone()
            if user is None:
                return respond('Geçersiz kullanıcı.',403)
            token = signature(uid)
            if method == 'GET' and route == '/':
                return respond(render(db,user,token),headers=[('Set-Cookie',cookie(uid))])
            if method == 'POST' and route in ('/session','/action'):
                try:
                    length = int(environ.get('CONTENT_LENGTH') or '0')
                    require(0 <= length <= 16384, 'İstek çok büyük.', 413)
                    data = parse_qs(environ['wsgi.input'].read(length).decode('utf-8'),keep_blank_values=True)
                    form = {k:v[-1] for k,v in data.items()}
                    if route == '/session':
                        new_id = integer(form.get('user_id'))
                        require(db.execute('SELECT 1 FROM KULLANICI WHERE kullanici_id=?',(new_id,)).fetchone(),'Kullanıcı bulunamadı.')
                        return respond('',303,[('Location','/'),('Set-Cookie',cookie(new_id))])
                    provided = form.get('csrf','')
                    require(provided.isascii() and hmac.compare_digest(provided,token),'Geçersiz oturum isteği.',403)
                    with db:
                        db.execute('BEGIN IMMEDIATE')
                        msg = operate(db,user,form)
                    return respond(render(db,user,token,msg))
                except RuleError as ex:
                    return respond(render(db,user,token,str(ex),True),ex.status)
                except (sqlite3.IntegrityError, UnicodeError):
                    return respond(render(db,user,token,'İşlem veri bütünlüğü kuralı nedeniyle reddedildi.',True),409)
            return respond('Sayfa bulunamadı.',404)
        finally:
            db.close()
    return app

def main():
    p = argparse.ArgumentParser(description='Teknik servis takip sistemi')
    p.add_argument('--db',default=str(ROOT/'teknik_servis.db'))
    p.add_argument('--port',type=int,default=8000)
    p.add_argument('--init-only',action='store_true')
    args=p.parse_args()
    if not Path(args.db).exists():
        initialize(args.db)
    if not args.init_only:
        print(f'Çalışıyor: http://127.0.0.1:{args.port}',flush=True)
        with make_server('127.0.0.1',args.port,create_app(args.db)) as server:
            server.serve_forever()
if __name__=='__main__':
    main()
