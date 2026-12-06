import math, random
from pathlib import Path
from ezdxf.math import Vec3
import ezdxf
from ezdxf.colors import rgb2int
root=Path('/app')
doc=ezdxf.readfile(root/'input/starter.dxf');space=doc.modelspace()
palette={'Tower steel':(156,55,38),'Tower trim':(183,68,43),'Main cables':(156,61,45),'Suspenders':(114,71,63),'Deck trusses':(161,65,44),'Roadway':(83,84,84),'Sidewalks':(167,161,151),'Railings':(171,76,51),'Concrete':(139,136,127),'Lane markings':(235,227,201),'Tower portals':(153,53,36),'Tower cross braces':(144,53,38),'Truss web':(143,61,43),'Bay water':(167,180,181),'Headlands':(146,145,134)}
for layer,color in palette.items():
    if layer not in doc.layers:doc.layers.new(layer)
    doc.layers.get(layer).rgb=color
for e in list(space):
    if e.dxf.layer in {'Tower steel','Tower trim'}:
        ys=[v[1] for v in e.vertices]; zs=[v[2] for v in e.vertices]
        if (min(ys)<0<max(ys) or e.dxf.layer=='Tower trim' and max(zs)-min(zs)<6 and max(zs)<220):space.delete_entity(e)
def mesh(layer,v,f):
    e=space.add_mesh(dxfattribs={'layer':layer})
    with e.edit_data() as data:data.vertices=v;data.faces=f
    return e
def loft(layer,rings):
    n=len(rings[0]);k=len(rings)
    return mesh(layer,sum(rings,[]),[tuple(reversed(range(n)))]+[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(k-1) for i in range(n)]+[tuple(range((k-1)*n,k*n))])
def ring(x,y,z,l,w):
    return [(x+a*l/2,y+b*w/2,z) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
def box(layer,x,y,z,l,w,h):return loft(layer,[ring(x,y,z,l,w),ring(x,y,z+h,l,w)])
def beam(layer,a,b,w,h):
    a,b=Vec3(a),Vec3(b);t=(b-a).normalize();u=t.cross((0,1,0) if abs(t.y)<.9 else (1,0,0)).normalize();v=t.cross(u)
    return loft(layer,[[p+u*i*w/2+v*j*h/2 for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]] for p in (a,b)])
for x in (-640,640):
    # Sloped portal soffits form small chamfers at the tower legs.
    for z,h in [(117,8),(154,8),(187,8),(217,7)]:
        for ya,yb,drop1,drop2 in [(-15,-10,3,0),(-10,10,0,0),(10,15,0,3)]:
            loft('Tower portals',[[(x-4.5,ya,z-drop1),(x+4.5,ya,z-drop1),(x+4.5,yb,z-drop2),(x-4.5,yb,z-drop2)],ring(x,(ya+yb)/2,z+h,9,yb-ya)])
        for side in (-1,1):box('Tower trim',x+side*4.5,0,z+h-.7,.4,30,.7)
    for z0,z1,y0,y1 in [(9,36,16,15),(38,63,15,14)]:
        for face in (-1,1):
            for sign in (-1,1):
                beam('Tower cross braces',(x+face*3.5,sign*y0,z0),(x+face*3.5,-sign*y1,z1),2.9,2.1)
        box('Tower cross braces',x,0,z1,11,y1*2+1,2.5)
    box('Tower cross braces',x,0,7,13,37,2.2)
    for z,l,w,h in [(-2,43,63,3),(1,39,59,2)]:
        def pier(z,l,w):
            return [(x+l*.5*math.cos(2*math.pi*i/24),w*.5*math.sin(2*math.pi*i/24),z) for i in range(24)]
        loft('Concrete',[pier(z,l,w),pier(z+h,l,w)])
for side in (-1,1):
    y=side*13.2
    for i in range(121):
        x=-983+i*1966/120
        beam('Truss web',(x,y,65.3),(x,y,73.55),.43,.48)
        if i<120:
            end=x+1966/120
            beam('Truss web',(x,y,73.4 if i%2==0 else 65.5),(end,y,65.5 if i%2==0 else 73.4),.43,.48)
    for z in (75.65,76.15):box('Railings',0,y,z,1966,.14,.14)
    for a,b,n in [(-983,-640,32),(-640,640,96),(640,983,32)]:
        for i in range(1,n,2):
            x=a+(b-a)*i/n;t=abs(x)
            top=85+140*(t/640)**2 if t<=640 else 225-193*((t-640)/343)+43*((t-640)/343)**2
            beam('Suspenders',(x,y,73.5),(x,side*(13.2+2.1*min(t/640,1)),top),.23,.23)
# A level bay plane and two independently editable, stylized shoreline meshes.
mesh('Bay water',[(-2400,-2600,-.6),(2000,-2600,-.6),(2000,2600,-.6),(-2400,2600,-.6)],[(0,1,2,3)])
for side in (-1,1):
    verts=[];faces=[];rows=49;cols=15;rng=random.Random(33+side)
    for j in range(rows):
        y=(j-24)*75
        shore=870+75*math.sin(y/370+side)+48*math.sin(y/190)
        for k in range(cols):
            u=k/(cols-1); x=shore+1050*u
            h=-2+u**.70*(100+46*math.sin(y/390+side)+24*math.sin(x/110+y/250))+rng.uniform(-5,5)*u
            # Cut a gentle approach bench under each end of the roadway.
            mix=math.exp(-(y/105)**2)*max(0,1-abs(x-983)/300)
            h=h*(1-mix)+min(73,max(-2,(x-shore)*.8-2))*mix
            verts.append((x*side,y,h))
    for j in range(rows-1):
        for k in range(cols-1):
            a=j*cols+k
            for f in [(a,a+1,a+cols+1),(a,a+cols+1,a+cols)]:faces.append(f if side==1 else f[::-1])
    mesh('Headlands',verts,faces)
eye=Vec3(946,-144,80);aim=Vec3(530,-36,97)
style=doc.rootdict['ACAD_VISUALSTYLE']['Shaded'].dxf.handle
portrait={'direction':eye-aim,'target':aim,'view_mode':1,'focal_length':34,'render_mode':4,'visual_style_handle':style}
doc.views.new('Tower perspective',dxfattribs={**portrait,'height':300,'width':480,'center':(0,0)})
doc.views.new('Full bridge',dxfattribs={'direction':(1,-1.8,.62),'target':(0,0,90),'height':1040,'width':2210,'center':(0,0),'render_mode':4,'visual_style_handle':style})
doc.set_modelspace_vport(300,(0,0),dxfattribs={**portrait,'grid_on':0,'ucs_icon':0,'aspect_ratio':1.6})
doc.saveas(root/'output/bridge.dxf')
