"""Private garden of the eastern water palace. Only the outer street is walkable."""
from math import pi, sin, cos, tau
from random import Random


def build(b,t):
    x,y,w,d,h = (b[k] for k in ('x','z','w','d','h'))
    rng = Random(448)
    t.frame(x,y)
    t.box(0,0,-.05,w,d,h+.05,'salt',top='bone')
    # Stone cloister with a glazed frieze and cedar lattice screens.
    for k in range(4):
        a=k*pi/2
        u,v = (w,d) if k%2==0 else (d,w)
        t.frame(x+v*.5*sin(a),y-v*.5*cos(a),0,a)
        t.box(0,.32,h-.25,u,.72,.49,'chalk')
        t.box(0,.33,h+.24,u,.73,.11,'teal')
        t.front(0,h-.64,u,.33,.025,'pattern')
        t.front(0,.02,u,.48,.024,'limestone')
        n=round(u/3.9)
        for i in range(n):
            px=u*((i+.5)/n-.5)
            t.arch(px,.83,.79,.91,'shutter')
            for s in (-1,1):
                t.box(px+s*1.23,-.08,0,.24,.27,h-.66,'marble')
                t.box(px+s*1.23,-.08,h-.79,.39,.34,.2,'brass')
        for i in range(n*2):
            t.box(u*((i+.5)/(n*2)-.5),.35,h+.35,.31,.31,.32,'chalk')
    t.frame(x,y,h)
    for sign in (-1,1):
        for i in range(25):
            t.rect(i-12,sign*8.7,.01,.955,.81,'pattern' if i%3 else 'bluetile')
        for i in range(13):
            t.rect(sign*13.6,i-6,.01,.81,.965,'pattern')
    # Inlaid, scalloped reflecting pool. Mirror the rills but not the planting.
    for u in (-5,5):
        t.lathe(u,0,[(.01,4.45),(.38,4.48),(.52,4.34)],'bluetile',16)
        t.lathe(u,0,[(.53,4.13),(.54,4.13)],'water',16)
        t.band(u,0,.562,2.88,2.97,'aqua')
        t.band(u,0,.563,3.55,3.66,'aqua')
    t.lathe(0,0,[(0,6.16),(.35,6.2),(.55,6.16)],'pattern',8,pi/8)
    t.lathe(0,0,[(.56,5.85),(.57,5.85)],'water',8,pi/8)
    t.star(0,0,.58,4.15,'aqua')
    t.star(0,0,.59,3.4,'turquoise')
    t.lathe(0,0,[(.6,1.79),(.93,1.63),(1.38,.54),(2,.41),(2.35,1.85),(2.57,1.87)],'marble')
    t.lathe(0,0,[(2.57,1.94),(2.7,1.94)],'brass')
    t.lathe(0,0,[(2.7,1.79),(2.71,1.79)],'turquoise')
    t.lathe(0,0,[(2.71,.21),(3.22,.31),(3.49,.071)],'gold')
    for u in (-11.6,11.6):
        for j in range(-2,3):
            v=j*2.7
            t.lathe(u,v,[(.012,1.18),(.34,1.14)],'clay',10)
            t.lathe(u,v,[(.33,.18),(1,.18)],'bark',8)
            top=rng.uniform(3.45,5.25)
            t.lathe(u,v,[(.58,.49),(1.37,1.02),(2.66,.86),(top,.06)],'pine' if j%2 else 'palm',9)
    for u,v,sign in [(-6,6.66,1),(6,-6.66,-1)]:
        t.box(u,v,.01,8,2.64,.38,'limestone',top='mud')
        for j in (-1,0,1):
            t.palm(u+j*2.73,v,.38,1.03 if j else .77)
        t.box(-u,v,.02,6.6,2.36,.15,'rug')
        for i in range(3):
            t.box(-u+1.5*(i-1),v+.65*sign,.17,1.3,.74,.28,'saffron' if i==1 else 'teal')
    t.frame()

