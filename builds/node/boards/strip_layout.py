# 20x80 strip: cols c0..5 = A..F, rows r0..27 = 1..28. DRV at row 1 end, SuperMini at row 28 end.
import json
W,H=6,28
P={}
def pin(c,r,net,label,part):
    assert (c,r) not in P,((c,r),P.get((c,r)),net); P[(c,r)]=(net,label,part)
SMP=[("8","AIN_B"),("9","AIN_A"),("10","WIPER"),("11","FLT"),("12","RING_OUT_PRE"),("13","RING_IN"),("3V3","3V3"),("GND","GND"),("5V","5V")]
for i,(l,n) in enumerate(SMP): pin(5,19+i,n,l,"U1")
OFF=[("7","SLP"),("6","DKNOB"),("5","RELAY"),("4","nc"),("3","nc"),("2","nc"),("1","nc"),("RX44","nc"),("TX43","nc")]  # c=-1, off board
D=[("VM","5V"),("GND","GND"),("FLT","FLT"),("BIN1","nc"),("BIN2","nc"),("SLP","SLP"),("AIN2","AIN_B"),("AIN1","AIN_A")]
for i,(l,n) in enumerate(D): pin(5,1+i,n,l,"U2")
O=[("BS","nc"),("AS","nc"),("BOUT1","nc"),("BOUT2","nc"),("AOUT2","MB"),("AOUT1","MA")]
for i,(l,n) in enumerate(O): pin(0,3+i,n,l,"U2")
HD=[(0,10,"MA","M+ (AOUT1)","J3"),(0,11,"MB","M− (AOUT2)","J3"),(0,12,"WIPER","pin 4","J3"),(0,13,"3V3","pin 2","J3"),(0,14,"GND","pin 3","J3"),
    (0,15,"GND","GND","J5"),(0,16,"3V3","3V3","J5"),
    (5,12,"GND","GND","J6"),(5,13,"5V","VCC","J6"),
    (5,15,"GND","GND","J2"),(5,16,"RING_OUT","OUT","J2"),(5,17,"RING_IN","IN","J2")]
for h in HD: pin(*h)
PAS=[("C3","10uF",(3,10),"5V",(4,10),"GND"),("C4","100nF",(3,11),"5V",(4,11),"GND"),
     ("R1","220R",(4,17),"RING_OUT_PRE",(4,16),"RING_OUT")]
for p,v,a,na,b,nb in PAS: pin(*a,na,"",p); pin(*b,nb,"",p)
def run(net,*pts):
    out=[]
    for a,b in zip(pts,pts[1:]):
        (c0,r0),(c1,r1)=a,b; assert c0==c1 or r0==r1
        dc=(c1>c0)-(c1<c0); dr=(r1>r0)-(r1<r0); c,r=c0,r0; out.append((c,r))
        while (c,r)!=(c1,r1): c+=dc; r+=dr; out.append((c,r))
    return (net,pts,out)
T=[run("MA",(0,8),(0,10)), run("MB",(0,7),(1,7),(1,11),(0,11)),
   run("WIPER",(5,21),(3,21),(3,12),(0,12)),
   run("3V3",(5,25),(2,25),(2,13),(0,13)),
   run("GND",(5,26),(1,26),(1,14),(0,14)), run("GND",(1,15),(0,15)),
   run("5V",(5,1),(3,1),(3,11)),
   run("GND",(5,2),(4,2),(4,15),(5,15)), run("GND",(4,12),(5,12)),
   run("RING_OUT",(4,16),(5,16))]
# insulated wires, top side, like the yellow/blue/red ones on your build
WI=[("AIN_A",(5,20),(5,8)),("AIN_B",(5,19),(5,7)),("FLT",(5,22),(5,3)),("SLP",(-1,19),(5,6)),
    ("5V",(3,10),(5,27)),("GND",(4,10),(5,26)),("5V",(3,11),(5,13)),
    ("RING_IN",(5,24),(5,17)),("RING_OUT_PRE",(5,23),(4,17)),("3V3",(2,16),(0,16))]
occ={h:v[0] for h,v in P.items()}
for i,(l,n) in enumerate(OFF): occ[(-1,19+i)]=n
for net,_,hs in T:
    for h in hs:
        assert 0<=h[0]<W and 0<=h[1]<H,h
        if h in occ: assert occ[h]==net,("short",h,occ[h],net)
        occ[h]=net
for n,a,b in WI: assert occ.get(a)==n and occ.get(b)==n,(n,a,b,occ.get(a),occ.get(b))
par={}
def f(x):
    while par.setdefault(x,x)!=x: x=par[x]
    return x
def u(a,b): par[f(a)]=f(b)
for _,_,hs in T:
    for a,b in zip(hs,hs[1:]): u(a,b)
for n,a,b in WI: u(a,b)
nets={}
for h,n in occ.items():
    if n not in("nc","DKNOB","RELAY"): nets.setdefault(n,set()).add(f(h))
print("disconnected:",{n:len(s) for n,s in nets.items() if len(s)>1} or "none", "| nets:",len(nets))
# top-side parts and header pins must clear module bodies: U2 rows ~0..9.4, U1 rows ~18.4..27.6
for h,(n,l,p) in P.items():
    if p[0] in "JCR": assert 9.5<h[1]<18.4,(p,h)
json.dump({"W":W,"H":H,"pins":[[c,r,*v] for (c,r),v in P.items()],"off":[[-1,19+i,n,l] for i,(l,n) in enumerate(OFF)],
  "traces":[[n,[list(p) for p in pts]] for n,pts,_ in T],"wires":[[n,list(a),list(b)] for n,a,b in WI],
  "pas":[[p,v,list(a),list(b)] for p,v,a,na,b,nb in PAS]},open("layout.json","w"))
print("ok")
