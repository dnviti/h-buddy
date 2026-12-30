"""Commands to the "bench" firmware over serial. Needs pyserial."""
import json, os, re, time
import serial


class S:
    def __init__(s):
        p=serial.Serial();p.port=os.environ.get('PORT', '/dev/ttyUSB0');p.baudrate=115200;p.timeout=.1;p.dtr=False;p.rts=False;p.open();s.p=p;s.log=''
    def reset(s): s.p.rts=True;time.sleep(.1);s.p.rts=False
    def read(s,sec,until=None):
        f=time.time()+sec;t=''
        while time.time()<f:
            d=s.p.read(4096).decode('utf8','replace');t+=d
            if until and re.search(until,t): 
                break
        s.log+=t;return t
    def cmd(s,c,sec=8,until=None):
        b=(c+'\n').encode()
        for i in range(0,len(b),200): s.p.write(b[i:i+200]);s.p.flush();time.sleep(.02)
        return s.read(sec,until)
    def http(s,m,u,body=None,h={},host='192.168.4.1',sec=12,raw=None):
        if raw is None:
            b='' if body is None else (body if isinstance(body,str) else json.dumps(body,ensure_ascii=False))
            r=f'{m} {u} HTTP/1.1\r\nHost: {host}\r\n'+''.join(f'{k}: {v}\r\n' for k,v in h.items())
            if body is not None: r+=f'Content-Length: {len(b.encode())}\r\n'
            r+='\r\n'+b
        else: r=raw
        r=r.replace('\\','\\\\').replace('\r','\\r').replace('\n','\\n')
        t=s.cmd('http '+r,sec,r'>>>[^\n]*\n')
        m_=re.search(r'<<<\r?\n?(.*?)>>>([^\n]*)',t,re.S)
        return (m_.group(1),m_.group(2)) if m_ else (t,'NOTHING')
