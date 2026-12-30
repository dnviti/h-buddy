"""Tests on the HW-394 board with the "bench" firmware: ./hb flash hw394 bench && python3 test/board/board_tests.py

Writes a fake configuration and erases it at the end: on a board already configured it stops at once. About 15 minutes.
"""
import re, sys, time
from serial_port import S
s=S();ok=0;ko=[]
def line(t,p): return [l.strip() for l in t.splitlines() if re.search(p,l)]
def v(n,c,x=''):
    global ok
    ok+=bool(c); 
    if not c: ko.append(n)
    print('ok ' if c else 'NO ',n,str(x)[:160].replace('\r\n',' '))
def code(r): m=re.search(r'HTTP/1.1 (\d+)',r[0]);return int(m.group(1)) if m else 0
def csrf(r): m=re.search(r'"csrf":"(\w{32})"',r[0].replace('\r\n',''));return m.group(1) if m else ''
s.reset();t=s.read(5);print('\n'.join(line(t,'health|network:|voice|E [(]')))
r=s.http('GET','/api/status')
if '"setup":true' not in r[0]: print('BOARD ALREADY CONFIGURED: stopping');sys.exit(3)
k=csrf(r)
v('name H-Buddy','"name":"H-Buddy"' in r[0].replace('\r\n','') and 'H-Buddy-' in t)
# malformed requests
H='Host: 192.168.4.1\r\n'
for n,raw,att in [
 ('random line','dunno\r\n\r\n',(400,)),('strange method','PUT / HTTP/1.1\r\n'+H+'\r\n',(405,501,400)),
 ('long path','GET /'+'a'*600+' HTTP/1.1\r\n'+H+'\r\n',(414,)),('long header','GET / HTTP/1.1\r\n'+H+'X: '+'b'*2000+'\r\n\r\n',(431,)),
 ('without host','GET /api/status HTTP/1.1\r\n\r\n',(302,)),('foreign host POST','POST /api/login HTTP/1.1\r\nHost: evil.example\r\nContent-Length: 2\r\n\r\n{}',(421,)),
 ('broken json',f'PATCH /api/config HTTP/1.1\r\n{H}X-CSRF: {k}\r\nContent-Length: 5\r\n\r\n{{"a":',(400,)),
 ('nested json',f'PATCH /api/config HTTP/1.1\r\n{H}X-CSRF: {k}\r\nContent-Length: 40\r\n\r\n'+'['*40,(400,)),
 ('huge body declared',f'PATCH /api/config HTTP/1.1\r\n{H}X-CSRF: {k}\r\nContent-Length: 99999999\r\n\r\nx',(413,)),
 ('negative body',f'PATCH /api/config HTTP/1.1\r\n{H}X-CSRF: {k}\r\nContent-Length: -5\r\n\r\nx',(400,413)),
 ('body that never arrives',f'PATCH /api/config HTTP/1.1\r\n{H}X-CSRF: {k}\r\nContent-Length: 50\r\n\r\n{{',(408,0)),
 ('live without a session',f'GET /api/live HTTP/1.1\r\n{H}Origin: http://192.168.4.1\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n',(401,)),
 ('update without a session',f'POST /api/update HTTP/1.1\r\n{H}Content-Length: 4\r\n\r\nabcd',(401,))]:
    r=s.http('','',raw=raw,sec=15);v(n,code(r) in att,(code(r),r[1]))
print(s.cmd('status',2).strip())
r=s.http('PATCH','/api/config',{'general':{'name':'Test'},'network':{'ssid':'NETWORK-THAT-DOES-NOT-EXIST','password':'doesnotexist1'},'access':{'password':'bench-test-1'}},{'X-CSRF':k})
v('first setup',code(r)==200);h={'Cookie':re.search(r'hb=\w+',r[0]).group(0),'X-CSRF':csrf(r)}
v('config without secrets','doesnotexist1' not in s.http('GET','/api/config',h=h)[0])
v('fake firmware',code(s.http('POST','/api/update','x'*900,h))==400)
v('volume',code(s.http('POST','/api/command',{'action':'volume','value':33},h))==200)
v('virtual button','no_microphones' in s.http('POST','/api/command',{'action':'button'},h)[0])
v('ask without assistant',code(s.http('POST','/api/ask',{'text':'hello'},h))==409)
r=s.http('GET',f'/api/live',h={**h,'Origin':'http://192.168.4.1','Upgrade':'websocket','Connection':'Upgrade','Sec-WebSocket-Key':'dGhlIHNhbXBsZSBub25jZQ==','Sec-WebSocket-Version':'13'},sec=20)
v('live',code(r)==101,r[1])
for i in range(5): r=s.http('POST','/api/login',{'password':'wrong'})
v('attempts lockout',code(r)==429 and code(s.http('POST','/api/login',{'password':'bench-test-1'}))==429)
v('log','lines' in s.http('GET','/api/log',h=h)[0]);v('diagnostics','tasks' in s.http('GET','/api/diagnostics',h=h)[0])
# button
t=s.cmd('press 200',2);v('short press','action: talk' in t);t=s.cmd('press 2000',4);v('press 2 s: still short','action: talk' in t and 'mute:' not in t);t=s.cmd('press 7000',9);v('press released at 7 s','action' not in t and 'factory reset' not in t and 'mute:' not in t)
t=s.cmd('press 4000',6);v('press 4 s: mute','from button: microphones off' in t and 'NOT' not in t)
v('mute in the page','"muted":true' in s.http('GET','/api/status',h=h)[0].replace('\r\n',''))
v('talk while muted','"result":"muted"' in s.http('POST','/api/command',{'action':'button'},h)[0])
v('malformed mute',code(s.http('POST','/api/command',{'action':'mute','enabled':'no'},h))==400)
# memory over 300 requests
a=int(re.search(r'memory (\d+)',s.cmd('status',3,'temperature')).group(1))
for i in range(300): s.http('GET',['/api/status','/api/config','/','/api/log'][i%4],h=h)
time.sleep(3);t=s.cmd('status',3,'temperature');b=int(re.search(r'memory (\d+)',t).group(1));v('memory after 300 requests',a-b<2500,(a,b));print(t.strip())
# update
t=s.cmd('copy',60,'copy: [^\n]*\n');v('firmware copy','copy: ESP_OK' in t,line(t,'ota|copy'));t=s.read(8);v('new one on trial','on trial' in t and 'app1' in t+s.log,line(t,'health'))
s.cmd('fault error',1);t=s.read(9);v('broken: automatic rollback','rolled back' in t and 'on trial' not in t,line(t,'health'))
t=s.cmd('copy',60,'copy: [^\n]*\n');s.read(8)
t=s.read(320,'confirmed|going back to the previous');v('healthy without a configured network -> goes back or confirms','confirmed' in t or 'going back' in t,line(t,'health'));s.read(8)
# crashes
s.cmd('fault error',1);t=s.read(8);v('restart after an error','reason: error' in t,line(t,'health'));v('muted after the restart','TEST mute: muted' in s.cmd('mute',2))
s.cmd('fault hang',1);t=s.read(28,'health: H-Buddy [^\n]*\n');v('task hung','reason: watchdog' in t,line(t,'health'));s.read(4)
s.cmd('fault error',1);s.read(7);s.cmd('fault error',1);t=s.read(8);v('recovery after 4','recovery mode' in t,line(t,'health'))
r=s.http('POST','/api/login',{'password':'bench-test-1'});h={'Cookie':re.search(r'hb=\w+',r[0]).group(0),'X-CSRF':csrf(r)}
v('button and stop in recovery',code(s.http('POST','/api/command',{'action':'button'},h))==200 and code(s.http('POST','/api/command',{'action':'stop'},h))==200)
v('page in recovery','Too many crashes' in s.http('GET','/api/status',h=h)[0])
r=s.http('GET','/api/diagnostics',h=h);v('crash summary','last_crash' in r[0]);d=r[0].replace('\r\n','');i=d.find('last_crash');print(d[i:i+420])
v('restart',code(s.http('POST','/api/command',{'action':'restart'},h))==200);t=s.read(8);v('leaves recovery','reason: requested' in t and 'recovery mode' not in t,line(t,'health'))
t=s.cmd('press 10500',16);v('factory reset from the button','factory reset' in t and 'reason: factory_reset' in t,line(t,'health|button'))
v('as new again','"setup":true' in s.http('GET','/api/status')[0])
print(ok,'passed; failed:',ko);sys.exit(bool(ko))
