# src.html ＋ ops.json（全運用のダイヤ）＋フォント → 山手線E235系LCD.html（1ファイルで動く完成版）
# 準備: pip install fonttools brotli
#       apt install fonts-morisawa-bizud-gothic fonts-texgyre fonts-noto-cjk
#       npm install --no-save @fontsource/istok-web@6.0.2
# 実行: python3 build.py （このフォルダで）
import base64,io,re,sys
from fontTools import subset
from fontTools.ttLib import TTFont
src=open('src.html',encoding='utf8').read()
src=src.replace('/*OPS*/null',open('ops.json',encoding='utf8').read())   # 全運用（平日・土休日・年末年始）
txt=set(re.sub(r'<style>.*?</style>','',src,flags=re.S))|set(map(chr,range(32,127)))|set('āīūēōĀĪŪĒŌ')
kana=set(map(chr,range(0x3041,0x30ff)))
import json
src=src.replace("/*CHARS*/''",json.dumps(''.join(sorted(c for c in txt|kana if ord(c)>0x2ff)),ensure_ascii=False))   # Adobe Fonts に先に頼む字
full=set()
for a in range(0x88,0x99):   # JIS第1水準＋記号・全角英数（運行情報の自由入力用）
    for b in range(0x40,0xfd):
        try: full.add(bytes([a,b]).decode('cp932'))
        except: pass
for a in range(0x81,0x85):
    for b in range(0x40,0xfd):
        try: full.add(bytes([a,b]).decode('cp932'))
        except: pass
B='/usr/share/fonts/truetype/bizud-gothic/';H='/usr/share/texmf/fonts/opentype/public/tex-gyre/'
I='node_modules/@fontsource/istok-web/files/istok-web-latin-700-normal.woff2'
lat={c for c in txt if ord(c)<0x250}
css=''
def wide(f):   # 実車のかっこ・句読点は全角幅（元の書体は半角に詰まっている）
    c=f.getBestCmap();g=f['glyf'];u=f['head'].unitsPerEm
    for ch,sh in (('（',.5),('）',0),('、',0),('。',0)):
        if ord(ch) not in c:continue
        k=c[ord(ch)];q=g[k];w,l=f['hmtx'][k];d=int(u*sh)
        q.coordinates.translate((d,0));q.recalcBounds(g);f['hmtx'][k]=(u,l+d)
import math
def sharp(f,lim=.075,chars=None):   # 角の丸めを取り、直線どうしの交点まで伸ばす
    from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
    from fontTools.ttLib import newTable
    import array
    g=f['glyf'];u=f['head'].unitsPerEm*lim
    for n in g.keys():
        q=g[n]
        if q.numberOfContours<=0:continue
        out=[];fl=[];ends=[];s=0
        for e in q.endPtsOfContours:
            P=[(x,y,q.flags[i]&1) for i,(x,y) in list(enumerate(q.coordinates))[s:e+1]];s=e+1
            R=[]   # 暗黙のオンカーブを補う
            for i,a in enumerate(P):
                R.append(a);b=P[(i+1)%len(P)]
                if not a[2] and not b[2]:R.append(((a[0]+b[0])/2,(a[1]+b[1])/2,1))
            k=next(i for i,a in enumerate(R) if a[2]);R=R[k:]+R[:k]
            on=[i for i,a in enumerate(R) if a[2]];seg=[]
            for j,i in enumerate(on):
                m=on[(j+1)%len(on)];seg.append([R[i],R[(i+1)%len(R)] if (i+1)%len(R)!=m else None,R[m]])
            # 短い曲線の連なりを、両側の接線の交点に置きかえる
            N=len(seg);L=lambda a:math.hypot(a[2][0]-a[0][0],a[2][1]-a[0][1]);used=[0]*N;new=[]
            def tan(a,end):
                p,c,r=a
                if c is None:return (r[0]-p[0],r[1]-p[1])
                return (r[0]-c[0],r[1]-c[1]) if end else (c[0]-p[0],c[1]-p[1])
            i0=next((i for i in range(N) if L(seg[i])>=u),0);i=0;pts=[]
            while i<N:
                a=seg[(i0+i)%N]
                if a[1] is not None and L(a)<u:
                    j=i
                    while j+1<N and seg[(i0+j+1)%N][1] is not None and L(seg[(i0+j+1)%N])<u:j+=1
                    A=a[0];B=seg[(i0+j)%N][2];pv=seg[(i0+i-1)%N];nx=seg[(i0+j+1)%N];d1=tan(pv,1);d2=tan(nx,0);cr=d1[0]*d2[1]-d1[1]*d2[0];n1,n2=math.hypot(*d1),math.hypot(*d2);S=abs(cr)/(n1*n2+1e-9);dot=(d1[0]*d2[0]+d1[1]*d2[1])/(n1*n2+1e-9)
                    if math.hypot(B[0]-A[0],B[1]-A[1])<u*1.3 and (S>.5 or dot<-.5) and S>.2 and L(pv)>u*.25 and L(nx)>u*.25:
                        t=((B[0]-A[0])*d2[1]-(B[1]-A[1])*d2[0])/cr
                        if 0<t*n1<u*2:pts.append((A[0],A[1],1));pts.append((A[0]+d1[0]*t,A[1]+d1[1]*t,1));i=j+1;continue
                pts.append(a[0])
                if a[1]:pts.append(a[1])
                i+=1
            out+=[(round(x),round(y)) for x,y,_ in pts];fl+=[o for *_,o in pts];ends.append(len(out)-1)
        q.coordinates=GlyphCoordinates(out);q.flags=array.array('B',fl);q.endPtsOfContours=ends;q.recalcBounds(g)
        if hasattr(q,'program'):q.program.fromBytecode(b'')
N='/usr/share/fonts/opentype/noto/NotoSansCJK-';num={'SC':2,'SCB':2,'KO':1,'KOB':1}   # 中国語・韓国語の案内文だけ
zh='现在暂时停止运行。由此给您带来的不便，我们深表歉意。';ko='현재 운행이 중단되고 있습니다. 불편을 끼쳐드려 대단히 죄송합니다.'
for n,p,c in [('LU',B+'BIZUDPGothic-Regular.ttf',txt|kana),('LUB',B+'BIZUDPGothic-Bold.ttf',txt),('LM',B+'BIZUDGothic-Regular.ttf',txt|full),('HV',H+'texgyreheros-regular.otf',lat),('HVB',H+'texgyreheros-bold.otf',lat),('HVI',H+'texgyreheros-italic.otf',set('0123456789')),('SC',N+'Regular.ttc',set(zh)),('KO',N+'Regular.ttc',set(ko)),('SCB',N+'Bold.ttc',set('优先座位')),('KOB',N+'Bold.ttc',set('노약자석')),('FR',I,set('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'))]:
    f=TTFont(p,fontNumber=num.get(n,-1));o=subset.Options();o.flavor='woff2';o.layout_features=['kern'];o.hinting=False;o.name_IDs=[0,1,2,13,14];o.notdef_outline=True
    s=subset.Subsetter(o);s.populate(unicodes=[ord(x) for x in c if len(x)==1]);s.subset(f)
    if n in('LU','LUB'):wide(f)
    if n=='FR':sharp(f)
    b=io.BytesIO();f.flavor='woff2';f.save(b)
    print(n,len(b.getvalue())//1024,'KB');css+=f"@font-face{{font-family:{n};src:url(data:font/woff2;base64,{base64.b64encode(b.getvalue()).decode()}) format('woff2')}}\n"
open('山手線E235系LCD.html','w',encoding='utf8').write(src.replace('/*FONTS*/',css))
