# Perfboard layout for the S3 SuperMini pot node (v1.24). Grid (col,row), top view, USB up.
import json, itertools
W,H = 18,16
P = {}  # hole -> (net, label, part)
def pin(c,r,net,label,part): 
    assert (c,r) not in P, ((c,r),P.get((c,r)),net); P[(c,r)]=(net,label,part)
# SuperMini
L=[("TX43","nc"),("RX44","nc"),("1","nc"),("2","nc"),("3","nc"),("4","nc"),("5","RELAY"),("6","DKNOB"),("7","SLP")]
R=[("5V","5V"),("GND","GND"),("3V3","3V3"),("13","RING_IN"),("12","RING_OUT_PRE"),("11","FLT"),("10","WIPER"),("9","AIN_A"),("8","AIN_B")]
for i,(l,n) in enumerate(L): pin(1,i,n,l,"U1")
for i,(l,n) in enumerate(R): pin(7,i,n,l,"U1")
# DRV8833 logic row (silkscreen order from build photos), VM end up
D=[("VM","5V"),("GND","GND"),("FLT","FLT"),("BIN1","nc"),("BIN2","nc"),("SLP","SLP"),("AIN2","AIN_A"),("AIN1","AIN_B")]
for i,(l,n) in enumerate(D): pin(9,2+i,n,l,"U2")
O=[("BS","nc"),("AS","nc"),("BOUT1","nc"),("BOUT2","nc"),("AOUT2","MB"),("AOUT1","MA")]
for i,(l,n) in enumerate(O): pin(15,4+i,n,l,"U2")
# headers
for c,r,n,l,p in [(16,15,"GND","GND","J1"),(17,15,"5V","5V","J1"),
  (15,11,"RELAY","IN","J6"),(16,11,"GND","GND","J6"),(17,11,"5V","VCC","J6"),
  (13,13,"MA","AOUT1","J4"),(14,13,"MB","AOUT2","J4"),
  (9,13,"RING_IN","IN","J2"),(10,13,"RING_OUT","OUT","J2"),(11,13,"GND","GND","J2"),
  (2,13,"GND","pin 3","J3"),(3,13,"3V3","pin 2","J3"),(4,13,"WIPER","pin 4","J3"),
  (0,11,"DKNOB","wiper","J5"),(0,12,"GND","GND","J5"),(0,13,"3V3","3V3","J5")]: pin(c,r,n,l,p)
# passives: (part, value, hole a, net a, hole b, net b)
PAS=[("C1","100nF",(2,11),"GND",(4,11),"WIPER"),
     ("C2","100nF",(1,11),"DKNOB",(1,12),"GND"),
     ("C3","10uF",(11,0),"5V",(11,1),"GND"),
     ("C4","100nF",(12,0),"5V",(12,1),"GND"),
     ("R1","220R",(10,10),"RING_OUT_PRE",(10,12),"RING_OUT")]
for p,v,a,na,b,nb in PAS: pin(*a,na,"",p); pin(*b,nb,"",p)
# bare traces (bottom), polylines of adjacent holes
def run(net,*pts):
    out=[]
    for a,b in zip(pts,pts[1:]):
        (c0,r0),(c1,r1)=a,b; assert c0==c1 or r0==r1
        dc=(c1>c0)-(c1<c0); dr=(r1>r0)-(r1<r0); c,r=c0,r0; out.append((c,r))
        while (c,r)!=(c1,r1): c+=dc; r+=dr; out.append((c,r))
    return (net,pts,out)
T=[run("5V",(7,0),(17,0),(17,15)), run("5V",(9,0),(9,2)),
   run("GND",(7,1),(8,1),(8,3),(9,3)),
   run("GND",(9,3),(10,3),(10,1),(16,1),(16,15)),
   run("GND",(16,12),(11,12),(11,13)),
   run("FLT",(7,5),(8,5),(8,4),(9,4)),
   run("AIN_A",(7,7),(8,7),(8,8),(9,8)),
   run("AIN_B",(7,8),(7,9),(8,9),(9,9)),
   run("GND",(7,1),(2,1),(2,13)),       # pot ground, own trace to the GND pin
   run("GND",(2,12),(0,12)),            # knob ground joins pot ground, not power ground
   run("3V3",(7,2),(3,2),(3,13)),
   run("WIPER",(7,6),(4,6),(4,13)),
   run("DKNOB",(1,7),(0,7),(0,11)),(1,11) and run("DKNOB",(0,11),(1,11)),
   run("RELAY",(1,6),(0,6)) if False else None,
   run("RING_OUT",(10,12),(10,13)),
]
T=[t for t in T if t]
# insulated wires (bottom side, solder to the joint at each end)
WI=[("SLP",(1,8),(9,7)),("RELAY",(1,6),(15,11)),("RING_IN",(7,3),(9,13)),
    ("RING_OUT_PRE",(7,4),(10,10)),("3V3",(3,10),(0,13)),
    ("MA",(15,9),(13,13)),("MB",(15,8),(14,13))]
# --- checks
occ=dict((h,v[0]) for h,v in P.items())
for net,_,holes in T:
    for h in holes:
        assert 0<=h[0]<W and 0<=h[1]<H, h
        if h in occ: assert occ[h]==net, ("short",h,occ[h],net)
        occ[h]=net
for net,a,b in WI: assert occ.get(a)==net and occ.get(b)==net,(net,a,b,occ.get(a),occ.get(b))
# connectivity
par={}
def f(x):
    while par.setdefault(x,x)!=x: x=par[x]
    return x
def u(a,b): par[f(a)]=f(b)
for net,_,holes in T:
    for a,b in zip(holes,holes[1:]): u(a,b)
for net,a,b in WI: u(a,b)
nets={}
for h,n in occ.items():
    if n!="nc": nets.setdefault(n,set()).add(f(h))
bad={n:len(s) for n,s in nets.items() if len(s)>1}
print("nets:",sorted(nets)); print("disconnected:",bad or "none")
# placement clearances: holes under module bodies that hold top-side parts
U1=(0.5,-0.6,7.5,8.5); U2=(8.6,1.6,15.4,9.4)
for p,v,a,na,b,nb in PAS:
    for (c,r) in (a,b):
        for (x0,y0,x1,y1),nm in ((U1,"U1"),(U2,"U2")):
            assert not(x0<c<x1 and y0<r<y1),(p,"under",nm)
json.dump({"W":W,"H":H,"pins":[[c,r,*v] for (c,r),v in P.items()],
  "traces":[[n,[list(p) for p in pts]] for n,pts,_ in T],
  "wires":[[n,list(a),list(b)] for n,a,b in WI],
  "pas":[[p,v,list(a),list(b)] for p,v,a,na,b,nb in PAS]},open("layout.json","w"))
print("ok")
