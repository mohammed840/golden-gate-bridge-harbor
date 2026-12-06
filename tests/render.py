"""Render judge evidence from CAD faces using a depth buffer."""
import numpy as np
from PIL import Image, ImageDraw


def unit(v):
    return v / np.linalg.norm(v)


def triangle(image, depth, p, color):
    x, y, z = p.T
    h, w = depth.shape
    left, right = max(0, int(np.floor(min(x)))), min(w, int(np.ceil(max(x)))+1)
    top, bottom = max(0, int(np.floor(min(y)))), min(h, int(np.ceil(max(y)))+1)
    if right <= left or bottom <= top:
        return
    denom = (y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
    if abs(denom) < 1e-9:
        return
    xx = np.arange(left, right)[None, :] + .5 - x[2]
    yy = np.arange(top, bottom)[:, None] + .5 - y[2]
    a = ((y[1]-y[2])*xx+(x[2]-x[1])*yy)/denom
    b = ((y[2]-y[0])*xx+(x[0]-x[2])*yy)/denom
    c = 1-a-b
    d = a*z[0]+b*z[1]+c*z[2]
    sub = depth[top:bottom, left:right]
    hit = (a >= 0) & (b >= 0) & (c >= 0) & (d > sub)
    sub[hit] = d[hit]
    image[top:bottom, left:right][hit] = color


def render(doc, parts, name, w, h, perspective):
    direction, target = ((416,-108,-17),(530,-36,97)) if perspective else ((1,-1.8,.62),(0,0,90))
    lens, span, center, twist = 34., 1040., (0,0), 0.
    if name == 'Inspection detail':
        direction, target = (77,-110,15), (210,0,85)
        lens = 43.
    elif name in doc.views:
        v = doc.views.get(name).dxf
        direction, target = v.direction, v.target
        perspective = bool(v.get('view_mode',0)&1)
        lens, span, center, twist = v.focal_length, v.height, v.center, v.view_twist
    direction = np.asarray(direction,dtype=float)
    if np.linalg.norm(direction)<1e-8:
        direction=np.array([1.,-2.,.4])
    fwd = -unit(direction)
    right = unit(np.cross(fwd,[0,0,1] if abs(fwd[2])<.999 else [0,1,0]))
    up = np.cross(right,fwd)
    right,up = right*np.cos(twist)+up*np.sin(twist), up*np.cos(twist)-right*np.sin(twist)
    basis=np.stack([right,up,fwd]).T
    eye=np.asarray(target)+(direction if perspective else -fwd*8000)
    span=max(float(span),1)
    focal=h*max(1.,min(float(lens),300.))/28.8
    img=np.full((h,w,3),244,dtype=np.uint8)
    depth=np.full((h,w),-np.inf)
    light=unit(np.array([.6,-.65,1.]))
    for part in parts:
        cv=np.einsum("ij,jk->ik",part.vertices-eye,basis)
        if cv[:,2].max() <= 1:
            continue
        for indices in part.faces:
            p=cv[indices]
            if p[:,2].max() <= 1:
                continue
            if p[:,2].min() <= 1:
                poly=[]
                for a,b in zip(p,np.roll(p,-1,axis=0)):
                    if a[2]>=1:poly.append(a)
                    if (a[2]>=1)!=(b[2]>=1):poly.append(a+(b-a)*(1-a[2])/(b[2]-a[2]))
                if len(poly)<3:continue
                p=np.array(poly)
            v=part.vertices[indices[:3]]
            normal=np.cross(v[1]-v[0],v[2]-v[0])
            if np.linalg.norm(normal)<1e-10:continue
            normal=unit(normal)
            if np.dot(normal,eye-v[0])<0:normal=-normal
            color=np.clip(np.array(part.rgb)*(.64+.43*max(0,np.dot(normal,light))),0,255)
            factor=focal/p[:,2] if perspective else h/span
            xy=p[:,:2].copy()
            if perspective:
                # DCS center is on the target plane.
                xy=xy*factor[:,None]-np.asarray(center)[:2]*focal/max(np.linalg.norm(direction),1)
            else:xy=(xy-np.asarray(center)[:2])*factor
            screen=np.column_stack([w/2+xy[:,0],h/2-xy[:,1],1/p[:,2] if perspective else -p[:,2]])
            for i in range(1,len(p)-1):
                triangle(img,depth,screen[[0,i,i+1]],color)
    return Image.fromarray(img)


def evidence(doc, parts, out):
    hero=render(doc,parts,'Tower perspective',1920,1280,True).resize((960,640),Image.Resampling.LANCZOS)
    wide=render(doc,parts,'Full bridge',1920,860,False).resize((960,430),Image.Resampling.LANCZOS)
    detail=render(doc,parts,'Inspection detail',1440,510,True).resize((960,340),Image.Resampling.LANCZOS)
    sheet=Image.new('RGB',(960,1476),'white')
    draw=ImageDraw.Draw(sheet)
    for name,im,y in [('Tower perspective',hero,0),('Full bridge',wide,662)]:
        draw.text((8,y+4),name+(' (standard inspection camera)' if name not in doc.views else ''),fill='black')
        sheet.paste(im,(0,y+22))
    draw.text((8,1118),'Deck and cable detail (fixed comparison camera)',fill='black')
    sheet.paste(detail,(0,1136))
    sheet.save(out)
