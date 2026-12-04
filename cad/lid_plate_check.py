# Lid bending check (Claude, 2026-12-04). Derived; gasket stress 3-5 MPa is an estimate, not a datasheet value.
# Axisymmetric plate check for the lid: gasket ring load at r=b pushing up,
# held at the bolt circle r=a (simply supported idealisation, 6 bolts smeared).
import numpy as np
a=19.0; b=12.0          # bolt circle radius, gasket mean radius (mm)
E=20000.0; nu=0.15      # FR-4 flexural modulus (MPa), Poisson
def defl(t,P):
    D=E*t**3/(12*(1-nu**2))
    # Roark/Timoshenko: simply supported solid plate, ring load P at radius b.
    # deflection at r<=b (constant-curvature zone) evaluated at r=b relative to edge
    r=np.linspace(0,a,2001); dr=r[1]-r[0]
    # moment-curvature via shear: Q(r) = P/(2 pi r) for r>b else 0
    Q=np.where(r>b,P/(2*np.pi*np.maximum(r,1e-9)),0.0)
    # D d/dr[(1/r) d/dr(r w')] = -Q  -> integrate numerically with BCs w'(0)=0, M(a)=0, w(a)=0
    # integrate f = (1/r)(r w')' : f' = -Q/D
    f=np.cumsum(-Q/D)*dr; 
    # f = w'' + w'/r ; for axisymmetric, (r w')' = r f -> r w' = int r f + C1 r^2/2*2? use C1: w' = (1/r)int0^r s f ds + C1 r
    I=np.cumsum(r*f)*dr
    wp0=np.where(r>0,I/np.maximum(r,1e-9),0.0)
    # add homogeneous C1*r (curvature const). M_r = -D(w''+nu w'/r) = 0 at a
    wpp0=np.gradient(wp0,dr)
    Ma=-(wpp0[-1]+nu*wp0[-1]/a)   # /D
    C1=-Ma/(1+nu)                 # since w=C1 r^2/2 -> w''=C1, w'/r=C1
    wp=wp0+C1*r
    w=np.cumsum(wp)*dr; w=w-w[-1]
    ib=np.argmin(abs(r-b))
    return w[ib], w[0]
for P in (500,800,1200):
    for t in (1.6,2.0,2.4,3.2):
        wb,w0=defl(t,P)
        print(f"P={P:5d} N  t={t} mm  lift at gasket r12 = {abs(wb)*1000:6.1f} um   centre {abs(w0)*1000:6.1f} um")
# gasket load estimate
A=np.pi/4*(26**2-22**2); S=A/(np.pi*(26+22)*1.5)
print(f"gasket area {A:.1f} mm2, shape factor {S:.2f}")
for s in (3,4,5): print(f"  at {s} MPa -> {A*s:.0f} N")
