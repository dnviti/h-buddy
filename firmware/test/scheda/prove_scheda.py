"""Prove sulla scheda HW-394 con il firmware «banco»: ./alto carica hw394 banco && python3 test/scheda/prove_scheda.py

Mette una configurazione finta e alla fine la cancella: su una scheda già configurata si ferma subito. Circa 15 minuti.
"""
import re, sys, time
from seriale import S
s=S();ok=0;ko=[]
def riga(t,p): return [l.strip() for l in t.splitlines() if re.search(p,l)]
def v(n,c,x=''):
    global ok
    ok+=bool(c); 
    if not c: ko.append(n)
    print('ok ' if c else 'NO ',n,str(x)[:160].replace('\r\n',' '))
def codice(r): m=re.search(r'HTTP/1.1 (\d+)',r[0]);return int(m.group(1)) if m else 0
def csrf(r): m=re.search(r'"csrf":"(\w{32})"',r[0].replace('\r\n',''));return m.group(1) if m else ''
s.reset();t=s.leggi(5);print('\n'.join(riga(t,'salute|rete:|voce|E [(]')))
r=s.http('GET','/api/stato')
if '"configurazione":true' not in r[0]: print('SCHEDA GIA CONFIGURATA: mi fermo');sys.exit(3)
k=csrf(r)
v('nome H-Buddy','"nome":"H-Buddy"' in r[0].replace('\r\n','') and 'H-Buddy-' in t)
# richieste malformate
H='Host: 192.168.4.1\r\n'
for n,raw,att in [
 ('riga a caso','boh\r\n\r\n',(400,)),('metodo strano','PUT / HTTP/1.1\r\n'+H+'\r\n',(405,501,400)),
 ('percorso lungo','GET /'+'a'*600+' HTTP/1.1\r\n'+H+'\r\n',(414,)),('intestazione lunga','GET / HTTP/1.1\r\n'+H+'X: '+'b'*2000+'\r\n\r\n',(431,)),
 ('senza host','GET /api/stato HTTP/1.1\r\n\r\n',(302,)),('host altrui POST','POST /api/accesso HTTP/1.1\r\nHost: male.it\r\nContent-Length: 2\r\n\r\n{}',(421,)),
 ('json rotto',f'PATCH /api/config HTTP/1.1\r\n{H}X-CSRF: {k}\r\nContent-Length: 5\r\n\r\n{{"a":',(400,)),
 ('json annidato',f'PATCH /api/config HTTP/1.1\r\n{H}X-CSRF: {k}\r\nContent-Length: 40\r\n\r\n'+'['*40,(400,)),
 ('corpo enorme dichiarato',f'PATCH /api/config HTTP/1.1\r\n{H}X-CSRF: {k}\r\nContent-Length: 99999999\r\n\r\nx',(413,)),
 ('corpo negativo',f'PATCH /api/config HTTP/1.1\r\n{H}X-CSRF: {k}\r\nContent-Length: -5\r\n\r\nx',(400,413)),
 ('corpo che non arriva',f'PATCH /api/config HTTP/1.1\r\n{H}X-CSRF: {k}\r\nContent-Length: 50\r\n\r\n{{',(408,0)),
 ('vivo senza sessione',f'GET /api/vivo HTTP/1.1\r\n{H}Origin: http://192.168.4.1\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n',(401,)),
 ('aggiorna senza sessione',f'POST /api/aggiorna HTTP/1.1\r\n{H}Content-Length: 4\r\n\r\nabcd',(401,))]:
    r=s.http('','',raw=raw,sec=15);v(n,codice(r) in att,(codice(r),r[1]))
print(s.cmd('stato',2).strip())
r=s.http('PATCH','/api/config',{'generale':{'nome':'Prova'},'rete':{'ssid':'RETE-CHE-NON-ESISTE','password':'nonesiste1'},'accesso':{'password':'banco-prova-1'}},{'X-CSRF':k})
v('prima configurazione',codice(r)==200);h={'Cookie':re.search(r'alto=\w+',r[0]).group(0),'X-CSRF':csrf(r)}
v('config senza segreti','nonesiste1' not in s.http('GET','/api/config',h=h)[0])
v('firmware falso',codice(s.http('POST','/api/aggiorna','x'*900,h))==400)
v('volume',codice(s.http('POST','/api/comando',{'azione':'volume','valore':33},h))==200)
v('tasto virtuale','senza_microfoni' in s.http('POST','/api/comando',{'azione':'tasto'},h)[0])
v('chiedi senza assistente',codice(s.http('POST','/api/chiedi',{'testo':'ciao'},h))==409)
r=s.http('GET',f'/api/vivo',h={**h,'Origin':'http://192.168.4.1','Upgrade':'websocket','Connection':'Upgrade','Sec-WebSocket-Key':'dGhlIHNhbXBsZSBub25jZQ==','Sec-WebSocket-Version':'13'},sec=20)
v('vivo',codice(r)==101,r[1])
for i in range(5): r=s.http('POST','/api/accesso',{'password':'sbagliata'})
v('blocco tentativi',codice(r)==429 and codice(s.http('POST','/api/accesso',{'password':'banco-prova-1'}))==429)
v('registro','righe' in s.http('GET','/api/registro',h=h)[0]);v('diagnosi','compiti' in s.http('GET','/api/diagnosi',h=h)[0])
# tasto
t=s.cmd('tasto 200',2);v('tasto corto','azione: parla' in t);t=s.cmd('tasto 2000',4);v('tasto 2 s: ancora breve','azione: parla' in t and 'muto:' not in t);t=s.cmd('tasto 7000',9);v('tasto lasciato a 7 s','azione' not in t and 'ripristino' not in t and 'muto:' not in t)
t=s.cmd('tasto 4000',6);v('tasto 4 s: muto','da tasto: microfoni spenti' in t and 'NON' not in t)
v('muto nella pagina','"muto":true' in s.http('GET','/api/stato',h=h)[0].replace('\r\n',''))
v('parla da muto','"esito":"muto"' in s.http('POST','/api/comando',{'azione':'tasto'},h)[0])
v('muto storto',codice(s.http('POST','/api/comando',{'azione':'muto','attivo':'no'},h))==400)
# memoria su 300 richieste
a=int(re.search(r'memoria (\d+)',s.cmd('stato',3,'temperatura')).group(1))
for i in range(300): s.http('GET',['/api/stato','/api/config','/','/api/registro'][i%4],h=h)
time.sleep(3);t=s.cmd('stato',3,'temperatura');b=int(re.search(r'memoria (\d+)',t).group(1));v('memoria dopo 300 richieste',a-b<2500,(a,b));print(t.strip())
# aggiornamento
t=s.cmd('copia',60,'copia: [^\n]*\n');v('copia firmware','copia: ESP_OK' in t,riga(t,'ota|copia'));t=s.leggi(8);v('nuovo in prova','in prova' in t and 'app1' in t+s.log,riga(t,'salute'))
s.cmd('guasto errore',1);t=s.leggi(9);v('rotto: ritorno automatico','annullato' in t and 'in prova' not in t,riga(t,'salute'))
t=s.cmd('copia',60,'copia: [^\n]*\n');s.leggi(8)
t=s.leggi(320,'confermato|torno al precedente');v('sano senza rete configurata -> torna indietro o conferma','confermato' in t or 'torno' in t,riga(t,'salute'));s.leggi(8)
# blocchi
s.cmd('guasto errore',1);t=s.leggi(8);v('riavvio per errore','motivo: errore' in t,riga(t,'salute'));v('muto dopo il riavvio','PROVA muto: muto' in s.cmd('muto',2))
s.cmd('guasto blocco',1);t=s.leggi(28,'salute: H-Buddy [^\n]*\n');v('compito bloccato','motivo: blocco' in t,riga(t,'salute'));s.leggi(4)
s.cmd('guasto errore',1);s.leggi(7);s.cmd('guasto errore',1);t=s.leggi(8);v('recupero dopo 4','modalità di recupero' in t,riga(t,'salute'))
r=s.http('POST','/api/accesso',{'password':'banco-prova-1'});h={'Cookie':re.search(r'alto=\w+',r[0]).group(0),'X-CSRF':csrf(r)}
v('tasto e ferma in recupero',codice(s.http('POST','/api/comando',{'azione':'tasto'},h))==200 and codice(s.http('POST','/api/comando',{'azione':'ferma'},h))==200)
v('pagina in recupero','Troppi blocchi' in s.http('GET','/api/stato',h=h)[0])
r=s.http('GET','/api/diagnosi',h=h);v('riassunto del blocco','ultimo_blocco' in r[0]);d=r[0].replace('\r\n','');i=d.find('ultimo_blocco');print(d[i:i+420])
v('riavvia',codice(s.http('POST','/api/comando',{'azione':'riavvia'},h))==200);t=s.leggi(8);v('esce dal recupero','motivo: richiesta' in t and 'modalità' not in t,riga(t,'salute'))
t=s.cmd('tasto 10500',16);v('ripristino dal tasto','ripristino di fabbrica' in t and 'motivo: ripristino' in t,riga(t,'salute|tasto'))
v('tornata nuova','"configurazione":true' in s.http('GET','/api/stato')[0])
print(ok,'riuscite; fallite:',ko);sys.exit(bool(ko))
