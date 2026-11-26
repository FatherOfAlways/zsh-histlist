import sys, re, json
def render(data, rows=30, cols=100):
    g=[[' ']*cols for _ in range(rows)]; r=c=0
    def scroll():
        g.pop(0); g.append([' ']*cols)
    s=data.decode('utf-8','replace'); i=0; n=len(s)
    while i<n:
        ch=s[i]
        if ch=='\x1b':
            if i+1<n and s[i+1]=='[':
                m=re.match(r'\x1b\[([?0-9;]*)([ -/]*)([@-~])', s[i:])
                if not m: i+=1; continue
                p,_,f=m.groups(); i+=m.end()
                if p.startswith('?'): continue
                a=[int(x) if x else 0 for x in p.split(';')] if p else []
                k=(a[0] if a else 0) or 1
                if f=='A': r=max(0,r-k)
                elif f=='B': r=min(rows-1,r+k)
                elif f=='C': c=min(cols-1,c+k)
                elif f=='D': c=max(0,c-k)
                elif f=='K':
                    m0=a[0] if a else 0
                    if m0==0: g[r][c:]=[' ']*(cols-c)
                    elif m0==2: g[r]=[' ']*cols
                elif f=='J':
                    m0=a[0] if a else 0
                    if m0==0:
                        g[r][c:]=[' ']*(cols-c)
                        for rr in range(r+1,rows): g[rr]=[' ']*cols
                    elif m0==2: g=[[' ']*cols for _ in range(rows)]
                elif f=='H':
                    r=(a[0]-1 if a and a[0] else 0); c=(a[1]-1 if len(a)>1 and a[1] else 0)
                elif f=='M':
                    for _ in range(k): del g[r]; g.append([' ']*cols)
                elif f=='L':
                    for _ in range(k): g.insert(r,[' ']*cols); g.pop()
                elif f=='P':
                    del g[r][c:c+k]; g[r]+= [' ']*k
                elif f=='@':
                    g[r][c:c]=[' ']*k; del g[r][cols:]
                continue
            elif i+1<n and s[i+1]==']':
                j=s.find('\x07',i); j2=s.find('\x1b\\',i)
                ends=[x for x in (j+1 if j>=0 else None, j2+2 if j2>=0 else None) if x]
                i=min(ends) if ends else n; continue
            else: i+=2; continue
        if ch=='\r': c=0
        elif ch=='\n':
            if r==rows-1: scroll()
            else: r+=1
        elif ch=='\b': c=max(0,c-1)
        elif ch in '\x07\x0f\x0e': pass
        elif ord(ch)<32: pass
        else:
            if c>=cols:
                c=0
                if r==rows-1: scroll()
                else: r+=1
            g[r][c]=ch; c+=1
        i+=1
    lines=[''.join(x).rstrip() for x in g]
    while lines and not lines[-1]: lines.pop()
    return lines, (r,c)
if __name__=='__main__':
    raw=open(sys.argv[1],'rb').read()
    offs=[int(x) for x in sys.argv[2:]] or [len(raw)]
    for o in offs:
        lines,cur=render(raw[:o])
        print(f'--- screen @ {o} (cursor {cur})')
        for l in lines: print('|'+l)
