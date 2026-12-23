"""Original 3D artwork in the Unique Vision colours. bl/bin/python art3d.py <scene> <pixels> <samples>"""
import bpy, math, sys, random
from mathutils import Vector
from math import sin, cos, pi, radians as rad
S=bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in (1,3,5)]; return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in c)
def mat(n,col,metal=0,rough=.35,coat=0,emit=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=next(x for x in m.node_tree.nodes if x.type=="BSDF_PRINCIPLED")
    c=lin(col) if isinstance(col,str) else col
    b.inputs["Base Color"].default_value=(*c,1); b.inputs["Metallic"].default_value=metal; b.inputs["Roughness"].default_value=rough
    b.inputs["Coat Weight"].default_value=coat; b.inputs["Coat Roughness"].default_value=.08
    if emit: b.inputs["Emission Color"].default_value=(*c,1); b.inputs["Emission Strength"].default_value=emit
    return m
GOLD=mat("gold",(1.0,.50,.085),1,.21); SATIN=mat("satin",(1.0,.47,.075),1,.38)
NAVY=mat("navy","#12419E",0,.42,.5); DEEP=mat("deep","#0B2A6B",0,.38,.6); WHITE=mat("white","#F4F6FB",0,.35,.4); SILVER=mat("silver",(.86,.89,.95),1,.18)
GREEN=mat("g","#1B8F49",0,.35,.6); RED=mat("r","#C8102E",0,.35,.6); PURPLE=mat("p","#6A22A0",0,.35,.6); BLUE=mat("b","#0F6BD6",0,.35,.6); BLACK=mat("k","#10141F",0,.4,.4); WOOD=mat("w","#F0C48A",0,.6); PINK=mat("pk","#E96A78",0,.6)
YEL=mat("y","#F5B300",0,.3,.7)
def pages():
    m=mat("pages","#F7F1E1",0,.7); t=m.node_tree; b=next(x for x in t.nodes if x.type=="BSDF_PRINCIPLED")
    c=t.nodes.new("ShaderNodeTexCoord"); w=t.nodes.new("ShaderNodeTexWave"); w.bands_direction="Z"; w.inputs["Scale"].default_value=16; w.inputs["Distortion"].default_value=.6; w.inputs["Detail"].default_value=1
    r=t.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color=(.60,.52,.38,1); r.color_ramp.elements[1].color=(.95,.91,.80,1); r.color_ramp.elements[1].position=.55
    t.links.new(c.outputs["Object"],w.inputs["Vector"]); t.links.new(w.outputs["Fac"],r.inputs["Fac"]); t.links.new(r.outputs["Color"],b.inputs["Base Color"]); return m
PAGES=pages()
def link(me,m,smooth=True):
    o=bpy.data.objects.new("o",me); S.collection.objects.link(o)
    if m: me.materials.append(m)
    if smooth and hasattr(me,"polygons"):
        for p in me.polygons: p.use_smooth=True
    return o
def mesh(v,f,m,smooth=True):
    me=bpy.data.meshes.new("m"); me.from_pydata(v,[],f); me.update(); return link(me,m,smooth)
def bevel(o,w,seg=4):
    b=o.modifiers.new("b","BEVEL"); b.width=w; b.segments=seg; b.limit_method="ANGLE"; b.angle_limit=rad(35); b.harden_normals=True; return o
def box(d,loc,m,bv=.03):
    x,y,z=[a/2 for a in d]; v=[(i*x,j*y,k*z) for i in(-1,1) for j in(-1,1) for k in(-1,1)]
    o=mesh(v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m); o.location=loc; return bevel(o,bv) if bv else o
def lathe(pr,m,n=128,loc=(0,0,0)):
    v=[(r*cos(2*pi*i/n),r*sin(2*pi*i/n),z) for r,z in pr for i in range(n)]
    f=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(pr)-1) for i in range(n)]
    L=len(pr)-1
    if pr[0][0]>0 and pr[-1][0]>0: f+=[(L*n+i,L*n+(i+1)%n,(i+1)%n,i) for i in range(n)]
    else: f+=[tuple(range(n))[::-1],tuple(L*n+i for i in range(n))]
    o=mesh(v,f,m); o.location=loc; return bevel(o,.02,3)
def tube(pts,r,m,closed=False,taper=None):
    c=bpy.data.curves.new("c","CURVE"); c.dimensions="3D"; c.bevel_depth=r; c.bevel_resolution=8; c.use_fill_caps=True; s=c.splines.new("POLY"); s.points.add(len(pts)-1)
    for i,(p,q) in enumerate(zip(s.points,pts)): p.co=(*q,1); p.radius=taper(i/(len(pts)-1)) if taper else 1
    s.use_cyclic_u=closed; s.use_smooth=True; return link(c,m)
def smooth(P,n=16):
    P=[Vector(p) for p in P]; P=[2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]; out=[]
    for i in range(1,len(P)-2):
        a,b,c,d=P[i-1:i+3]
        for k in range(n):
            t=k/n; out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return out+[P[-2]]
def ball(r,loc,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=r,location=loc); o=bpy.context.object; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth=True
    return o
def plate(pts,th,m,bv=.04,holes=()):
    """Flat outline in the X-Z plane, extruded along Y."""
    c=bpy.data.curves.new("p","CURVE"); c.dimensions="2D"; c.fill_mode="BOTH"; c.extrude=th/2-bv; c.bevel_depth=bv; c.bevel_resolution=5; c.offset=-bv
    for q in (pts,*holes):
        s=c.splines.new("POLY"); s.points.add(len(q)-1); s.use_cyclic_u=True
        for p,(x,z) in zip(s.points,q): p.co=(x,z,0,1)
    o=link(c,m); o.rotation_euler=(pi/2,0,0); return o
def group(objs,loc=(0,0,0),rot=(0,0,0),k=1):
    e=bpy.data.objects.new("e",None); S.collection.objects.link(e)
    for o in objs:
        if o.parent is None: o.parent=e
    e.location=loc; e.rotation_euler=[rad(a) for a in rot]; e.scale=(k,)*3; return e
def new(fn,*a,loc=(0,0,0),rot=(0,0,0),k=1,**kw):
    b=set(bpy.data.objects); fn(*a,**kw); return group([o for o in bpy.data.objects if o not in b],loc,rot,k)
# ---------- objects ----------
def cap():
    b=box((2.7,2.7,.10),(0,0,.62),NAVY,.035); t=box((2.74,2.74,.035),(0,0,.585),GOLD,.012)
    lathe([(.0,.0),(.98,.0),(.95,.12),(.90,.56),(.0,.58)],DEEP); lathe([(.90,.0),(1.0,.0),(.985,.14),(.90,.14)],GOLD)
    lathe([(0,.66),(.13,.66),(.13,.70),(.07,.75),(0,.76)],GOLD)
    P=smooth([(0,0,.735),(.5,-.5,.71),(1.05,-1.05,.70),(1.34,-1.34,.69),(1.43,-1.43,.55),(1.44,-1.44,.2),(1.44,-1.44,-.15)]); tube(P,.032,GOLD)
    x=1.44; ball(.095,(x,-x,-.2),GOLD); lathe([(0,-.42),(.10,-.42),(.115,-.30),(.09,-.24),(0,-.24)],GOLD,64,(x,-x,0))
    random.seed(4)
    for i in range(90):
        a=random.random()*2*pi; r=.10*math.sqrt(random.random()); z=-1.15-random.random()*.06
        tube(smooth([(x+r*cos(a),-x+r*sin(a),-.40),(x+1.25*r*cos(a),-x+1.25*r*sin(a),-.75),(x+1.7*r*cos(a),-x+1.7*r*sin(a),z)],5),.011,SATIN)
def book(col,w=3.1,d=2.15,h=.44):
    t=.055
    box((w,d,t),(0,0,h/2-t/2),col,.02); box((w,d,t),(0,0,-h/2+t/2),col,.02)
    box((w-.10,d-.14,h-2*t),(0,.03,0),PAGES,.01)
    n=14; pr=[(-d/2+.05-.11*cos(a),h/2*sin(a)) for a in [(-pi/2+pi*i/n) for i in range(n+1)]]; pr+=[(-d/2+.09,h/2),(-d/2+.09,-h/2)]
    def ex(x0,x1,g,m):
        q=[(y-(g if i<=n else 0),z*(1+g*2.2)) for i,(y,z) in enumerate(pr)]; k=len(q); v=[(x0,y,z) for y,z in q]+[(x1,y,z) for y,z in q]
        bevel(mesh(v,[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)]+[tuple(range(k))[::-1],tuple(range(k,2*k))],m),.008,2)
    ex(-w/2,w/2,0,col)
    for x in (-w*.36,-w*.30,w*.30,w*.36): ex(x-.028,x+.028,.012,GOLD)
def dna(n=2.1,L=4.4,r=.55,m1=GOLD,m2=WHITE):
    N=260; f=lambda t,p:(r*cos(2*pi*n*t+p),r*sin(2*pi*n*t+p),(t-.5)*L)
    tube([f(i/N,0) for i in range(N+1)],.085,m1); tube([f(i/N,pi) for i in range(N+1)],.085,m2)
    K=int(n*9)
    for i in range(K):
        t=(i+.5)/K; a,b=Vector(f(t,0)),Vector(f(t,pi)); c=(a+b)/2; tube([a,c],.042,SATIN); tube([c,b],.042,SILVER); ball(.115,a,m1); ball(.115,b,m2)
def atom(R=1.5,m=GOLD,core=BLUE):
    for i in range(3):
        a=i*pi/3+pi/2; P=[]
        for k in range(200):
            t=2*pi*k/200; x,z=R*cos(t),R*.40*sin(t); P.append((x*cos(a)-z*sin(a),.25*sin(t+i*2.1),x*sin(a)+z*cos(a)))
        tube(P,.036,m,True); q=P[[22,150,60][i]]; ball(.13,q,WHITE)
    random.seed(2)
    for v in [(0,0,0),(.2,-.1,.12),(-.18,-.12,.1),(.04,-.2,-.16),(-.1,.12,-.2),(.18,.1,-.1),(-.02,-.05,.26)]: ball(.2,v,core if random.random()<.55 else m)
def gear(R=1.2,teeth=12,m=GOLD,th=.42,hub=.42):
    P=[]
    for i in range(teeth):
        for f,r in ((-.27,.80),(-.17,1),(.17,1),(.27,.80)): a=2*pi*(i+f)/teeth; P.append((R*r*cos(a),R*r*sin(a)))
    c=lambda r,n=72,x=0,y=0:[(x+r*cos(-2*pi*i/n),y+r*sin(-2*pi*i/n)) for i in range(n)]
    H=[c(R*hub*.55)]+[c(R*.13,40,R*.56*cos(a),R*.56*sin(a)) for a in [2*pi*k/6 for k in range(6)]]
    plate(P,th,m,.035,H); lathe([(R*hub*.55,-th*.7),(R*hub*.85,-th*.7),(R*hub*.85,th*.7),(R*hub*.55,th*.7)],SILVER).rotation_euler=(pi/2,0,0)
def arrow(w=6,h=4.2,t=.5,th=.34,m=GOLD):
    p0,p1,p2=(0,h*.36),(w*.25,0),(w,h); u=Vector((p2[0]-p1[0],p2[1]-p1[1])).normalized(); n=Vector((-u.y,u.x)); b=Vector(p2)-u*t*2.4; e=Vector(p1)
    Q=[p0,(p1[0],t*1.25),tuple(b+n*t*.55),tuple(b+n*t*1.35),p2,tuple(b-n*t*1.35),tuple(b-n*t*.55),(p1[0]+t*.35,-t*.05),(p1[0]-t*.45,0)]
    plate(Q[::-1],th,m,.05)
def scroll(L=2.6):
    sp=[]
    for i in range(140): a=i/139*2*pi*2.6; r=.12+.018*a; sp.append((r*cos(a),r*sin(a)))
    k=len(sp); v=[(x,y,z) for z in(-L/2,L/2) for x,y in sp]; o=mesh(v,[(i,i+1,i+1+k,i+k) for i in range(k-1)],WHITE); s=o.modifiers.new("s","SOLIDIFY"); s.thickness=.014
    lathe([(.40,-.16),(.435,-.16),(.435,.16),(.40,.16)],GOLD); 
    P=[(.17*(1+.14*cos(12*a))*1.7*cos(a),.17*(1+.14*cos(12*a))*1.7*sin(a)) for a in [2*pi*i/120 for i in range(120)]]; q=plate(P,.10,GOLD,.03); q.location=(0,-.46,0); ball(.13,(0,-.50,0),SATIN).scale=(1,.4,1)
def steth(m=BLACK,q=1):
    for s in (-1,1):
        tube(smooth([(s*.42,0,2.5),(s*.62,0,2.25),(s*.80,0,1.7),(s*.70,0,1.0),(s*.32,0,.42),(s*.06,0,.1)]),.06,SILVER); ball(.13,(s*.38,0,2.53),m).scale=(1.2,1,.9)
        tube(smooth([(s*.60,0,.80),(s*.32,0,.42),(s*.05,0,.08)]),.105,m)
    tube(smooth([(x*q,y,z) for x,y,z in [(0,0,.18),(0,0,-.5),(-.25,-.05,-1.3),(-1.0,-.1,-1.9),(-1.75,-.1,-1.3),(-1.7,-.1,-.4),(-1.62,-.12,.05)]]),.115,m)
    L=[lathe([(0,-.10),(.30,-.12),(.60,-.06),(.64,.04),(.60,.10),(.0,.10)],SILVER),lathe([(.0,.10),(.54,.10),(.54,.135),(.0,.15)],WHITE),lathe([(.53,.08),(.66,.08),(.66,.155),(.53,.155)],GOLD),lathe([(0,-.42),(.16,-.42),(.16,-.1),(0,-.1)],SILVER,64)]
    g=group(L,(-1.6*q,-.18,.62),(78,0,-12*q)); tube(smooth([(-1.62*q,-.12,.0),(-1.61*q,-.1,.25),(-1.6*q,-.05,.5)]),.075,SILVER)
def cross(m=WHITE):
    a,b=.34,1.0; plate([(-a,-b),(a,-b),(a,-a),(b,-a),(b,a),(a,a),(a,b),(-a,b),(-a,a),(-b,a),(-b,-a),(-a,-a)],.42,m,.10)
def pencil(L=4.2,m=YEL):
    def hexa(r0,r1,z0,z1,mt,n=6): return mesh([(r0*cos(2*pi*i/n),r0*sin(2*pi*i/n),z0) for i in range(n)]+[(r1*cos(2*pi*i/n),r1*sin(2*pi*i/n),z1) for i in range(n)],[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+[tuple(range(n))[::-1],tuple(range(n,2*n))],mt,False)
    bevel(hexa(.26,.26,.6,L-.6,m),.03); lathe([(0,0),(.028,0),(.255,.62),(0,.62)],WOOD); lathe([(0,-.02),(.012,-.02),(.095,.20),(0,.20)],BLACK,64)
    lathe([(0,L-.62),(.27,L-.62),(.27,L-.55),(.255,L-.52),(.27,L-.48),(.255,L-.44),(.27,L-.40),(.27,L-.30),(0,L-.30)],GOLD); lathe([(0,L-.31),(.25,L-.31),(.25,L-.05),(.19,L+.02),(0,L+.03)],PINK)
def cube(ch,m):
    box((1.2,1.2,1.2),(0,0,0),m,.14); F=bpy.data.fonts.load(bpy.path.abspath("//r3d/m900.ttf") if bpy.data.filepath else "r3d/m900.ttf",check_existing=True)
    for c,rot,loc in ((ch[0],(pi/2,0,0),(0,-.605,0)),(ch[1],(pi/2,0,pi/2),(.605,0,0)),(ch[2],(0,0,0),(0,0,.605))):
        t=bpy.data.curves.new("t","FONT"); t.body=c; t.font=F; t.size=1.12; t.align_x="CENTER"; t.align_y="CENTER"; t.extrude=.03; t.bevel_depth=.012; o=link(t,WHITE); o.location=loc; o.rotation_euler=rot
def trophy():
    lathe([(0,0),(.95,0),(.95,.42),(.80,.52),(0,.52)],DEEP); lathe([(.80,.50),(.97,.38),(.97,.44),(.80,.56)],GOLD)
    lathe([(0,.52),(.62,.52),(.55,.62),(.22,.78),(.13,1.0),(.20,1.12),(.13,1.24),(.16,1.42),(.55,1.70),(.86,2.15),(.98,2.75),(1.02,3.2),(1.08,3.24),(1.08,3.30),(.98,3.30),(.92,2.75),(.78,2.2),(0,1.8)],GOLD)
    for s in (-1,1): tube(smooth([(s*.97,0,2.95),(s*1.45,0,3.05),(s*1.66,0,2.65),(s*1.42,0,2.15),(s*.95,0,1.95),(s*.70,0,1.88)]),.075,GOLD)
    P=[((.42 if i%2==0 else .18)*sin(pi*i/5),(.42 if i%2==0 else .18)*cos(pi*i/5)) for i in range(10)]; q=plate(P[::-1],.12,WHITE,.03); q.location=(0,-1.0,2.55); q.rotation_euler=(rad(82),0,0)
def podium(R=2.5,h=.32):
    lathe([(0,-h),(R,-h),(R,-.07),(R-.05,0),(0,0)],DEEP,200); lathe([(R-.01,-.17),(R+.035,-.17),(R+.035,-.10),(R-.01,-.10)],GOLD,200); lathe([(R*.86,-.0),(R*.875,-.0),(R*.875,.012),(R*.86,.012)],GOLD,200)
def orbs(L):
    for x,y,z,r,m in L: ball(r,(x,y,z),m)
def stack():
    z=.22
    for c,r,x in ((GREEN,4,0),(RED,-7,.06),(PURPLE,5,-.05),(BLUE,-3,.03)): new(book,c,loc=(x,0,z),rot=(0,0,r)); z+=.445
    return z-.22
# ---------- scenes: (width, height of view) ----------
def hero():
    new(podium,loc=(0,0,0)); z=stack(); new(cap,loc=(0,.12,z+.20),rot=(9,-7,8),k=1.12)
    new(arrow,w=7.6,h=5.7,t=.62,loc=(-3.5,1.9,-.05)); new(atom,loc=(-2.55,.4,4.15),rot=(12,10,-14),k=.86)
    new(dna,loc=(3.05,.6,2.0),rot=(6,-14,0),k=.74); new(pencil,loc=(-2.75,-.3,.05),rot=(0,14,0),k=.62)
    orbs([(-3.3,-.6,2.6,.13,GOLD),(2.2,-1,-.0+.16,.16,GOLD),(1.8,-1.3,.10,.10,WHITE),(3.75,.3,4.2,.11,WHITE),(-1.3,1,5.15,.10,GOLD),(-2.0,-1.5,.13,.13,BLUE)])
    return 8.6,7.9,(.05,0,2.45)
def neet():
    new(steth,loc=(.55,-.5,2.05),rot=(0,0,-8),k=1.0); new(dna,m1=GOLD,m2=WHITE,loc=(-2.15,.9,2.6),rot=(5,14,0),k=1.02); new(cross,loc=(2.35,.5,3.55),rot=(8,-8,-24),k=.74)
    orbs([(-.9,.2,4.6,.13,GOLD),(2.6,-.4,1.5,.15,GOLD),(-3.0,-.4,.9,.12,WHITE),(1.9,0,4.95,.09,WHITE)]); return 7.4,5.6,(0,0,2.45)
def jee():
    new(gear,1.55,14,loc=(-1.15,.2,1.95),rot=(4,8,-26)); new(gear,.98,10,SILVER,loc=(1.12,.0,1.05),rot=(4,18,-26)); new(atom,core=BLUE,loc=(1.75,-.2,3.7),rot=(10,8,-16),k=.98)
    orbs([(-2.6,-.3,4.2,.15,GOLD),(-.2,.2,4.65,.10,WHITE),(2.7,-.4,1.6,.13,WHITE),(-3.0,0,.9,.11,GOLD)]); return 7.4,5.6,(0,0,2.45)
def senior():
    new(book,PURPLE,loc=(0,0,.45),rot=(0,0,-5)); new(book,BLUE,loc=(.05,0,.90),rot=(0,0,6)); new(cap,loc=(0,.12,1.41),rot=(12,-9,10),k=1.3)
    new(scroll,loc=(-2.65,-.5,1.75),rot=(0,22,14),k=.95); orbs([(-1.9,.3,4.3,.14,GOLD),(2.75,.2,3.9,.12,WHITE),(2.7,-.5,.6,.16,GOLD),(-3.1,.2,3.5,.09,WHITE)]); return 7.6,6.0,(0,0,1.95)
def found():
    new(book,BLUE,loc=(.1,.3,.45),rot=(0,0,-4),k=1.08); new(cube,"ABC",RED,loc=(-1.15,-.1,1.32),rot=(0,0,-20)); new(cube,"B2D",GREEN,loc=(.45,.1,1.32),rot=(0,0,-30),k=1.0); new(cube,"C35",PURPLE,loc=(-.45,0,2.53),rot=(0,0,-14))
    new(pencil,loc=(1.75,-.6,.35),rot=(0,14,0),k=.98); orbs([(-2.6,0,3.3,.15,GOLD),(-2.9,-.3,1.2,.12,WHITE),(1.0,.4,4.3,.11,WHITE),(-1.6,.3,4.5,.09,GOLD)]); return 7.6,6.0,(0,0,2.45)
def cup():
    new(trophy,k=1.0); orbs([(-1.7,0,3.9,.12,GOLD),(1.9,0,3.8,.10,WHITE),(1.75,-.4,.5,.16,GOLD),(-1.6,-.4,.3,.12,WHITE)]); return 4.6,4.6,(0,0,1.95)
def careers():
    new(podium,3.2,loc=(0,0,0)); z=stack(); new(cap,loc=(0,.12,z+.20),rot=(9,-7,8),k=1.12)
    new(gear,1.15,12,loc=(-2.75,.9,3.55),rot=(4,14,-24)); new(steth,BLACK,-1,loc=(2.35,.1,2.55),rot=(0,0,6),k=.82); new(dna,loc=(-2.65,-.2,1.35),rot=(4,10,0),k=.58)
    new(arrow,w=5.6,h=5.4,t=.5,loc=(-2.7,2.2,.2)); orbs([(-1.2,-1.9,.14,.14,GOLD),(1.0,-2.1,.11,.11,WHITE),(-3.5,.2,2.4,.11,WHITE),(.2,1.2,5.4,.10,GOLD)]); return 8.6,8.0,(0,0,2.3)
name,px,spp=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
W,H,T=globals()[name]()
# ---------- camera and light ----------
c=bpy.data.cameras.new("c"); c.lens=85; c.sensor_width=36; cam=bpy.data.objects.new("c",c); S.collection.objects.link(cam); S.camera=cam
D=max(W,H*1.0)*85/36*(1 if W>=H else 1); el=rad(13); t=Vector(T); cam.location=t+Vector((0,-D*cos(el),D*sin(el))); cam.rotation_euler=(t-cam.location).to_track_quat("-Z","Y").to_euler()
def area(loc,size,power,col=(1,1,1),sy=None):
    l=bpy.data.lights.new("l","AREA"); l.energy=power; l.color=col; l.size=size
    if sy: l.shape="RECTANGLE"; l.size_y=sy
    o=bpy.data.objects.new("l",l); S.collection.objects.link(o); o.location=t+Vector(loc); o.rotation_euler=(-Vector(loc)).to_track_quat("-Z","Y").to_euler()
area((-6,-7,6),5,1250,(1,.96,.90)); area((7,-4,3),2.2,620,(.72,.84,1),7); area((-7,2,2),1.6,520,(.55,.75,1),7); area((2,6,6),5,900,(.75,.87,1)); area((0,-10,-1),7,190)
w=bpy.data.worlds.new("w"); S.world=w; w.use_nodes=True; bg=next(n for n in w.node_tree.nodes if n.type=="BACKGROUND"); bg.inputs[0].default_value=(.62,.56,.52,1); bg.inputs[1].default_value=.42
r=S.render; r.engine="CYCLES"; r.film_transparent=True; k=px/max(W,H); r.resolution_x=round(W*k); r.resolution_y=round(H*k); r.resolution_percentage=100
S.cycles.samples=spp; S.cycles.use_denoising=True; S.cycles.denoiser="OPENIMAGEDENOISE"; S.cycles.max_bounces=8; S.cycles.use_adaptive_sampling=True; S.cycles.adaptive_threshold=.02
r.image_settings.file_format="OPEN_EXR"; r.image_settings.color_depth="16"; r.image_settings.color_mode="RGBA"; r.filepath=f"r3d/{name}.exr"
bpy.ops.render.render(write_still=True)
