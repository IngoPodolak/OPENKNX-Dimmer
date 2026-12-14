import sys, os, tempfile, math
import vtk, cadquery as cq
from model import *

def actor_for(shapes, color, opacity=1.0):
    comp = cq.Compound.makeCompound([s.val() if hasattr(s,'val') else s for s in shapes])
    fn = tempfile.mktemp(suffix='.stl')
    cq.exporters.export(cq.Workplane().add(comp), fn, tolerance=0.05, angularTolerance=0.15)
    r = vtk.vtkSTLReader(); r.SetFileName(fn); r.Update()
    n = vtk.vtkPolyDataNormals(); n.SetInputConnection(r.GetOutputPort()); n.SetFeatureAngle(35); n.Update()
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(n.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m)
    p = a.GetProperty(); p.SetColor(*C[color]); p.SetOpacity(opacity)
    p.SetAmbient(0.25); p.SetDiffuse(0.8); p.SetSpecular(0.25 if color in ('metal','gold','fuse','lever') else 0.08); p.SetSpecularPower(30)
    if color in ('led',): p.SetAmbient(0.9)
    os.remove(fn)
    return a

def render(parts, out, cam_pos, focal, up=(0,1,0), size=(1600,1200), view_angle=28, scale=None):
    groups = {}
    for c, s in parts: groups.setdefault(c, []).append(s)
    ren = vtk.vtkRenderer()
    ren.GradientBackgroundOn(); ren.SetBackground(0.80,0.82,0.85); ren.SetBackground2(0.97,0.97,0.98)
    for c, ss in groups.items(): ren.AddActor(actor_for(ss, c))
    cam = ren.GetActiveCamera(); cam.SetPosition(*cam_pos); cam.SetFocalPoint(*focal); cam.SetViewUp(*up); cam.SetViewAngle(view_angle)
    ren.ResetCameraClippingRange()
    lk = vtk.vtkLightKit(); lk.SetKeyLightIntensity(0.85); lk.AddLightsToRenderer(ren)
    # SSAO
    basic = vtk.vtkRenderStepsPass(); ssao = vtk.vtkSSAOPass(); ssao.SetRadius(6); ssao.SetKernelSize(64); ssao.SetBias(0.05); ssao.BlurOn(); ssao.SetDelegatePass(basic)
    ren.SetPass(ssao)
    w = vtk.vtkRenderWindow(); w.SetOffScreenRendering(1); w.SetMultiSamples(0); w.AddRenderer(ren); w.SetSize(size[0]*2, size[1]*2)
    w.Render()
    f = vtk.vtkWindowToImageFilter(); f.SetInput(w); f.Update()
    sh = vtk.vtkImageResize(); sh.SetInputConnection(f.GetOutputPort()); sh.SetOutputDimensions(size[0], size[1], 1); sh.Update()
    pw = vtk.vtkPNGWriter(); pw.SetFileName(out); pw.SetInputConnection(sh.GetOutputPort()); pw.Write()
    print('wrote', out)

if __name__ == '__main__':
    which = sys.argv[1]
    os.makedirs('img', exist_ok=True)
    if which == 'din_front':
        render(din_device(), 'img/01_hutschiene_front.png', (-150,150,270), (0,-4,35))
    elif which == 'din_rail':
        render(din_rail(260)+din_device(), 'img/02_hutschiene_seitlich.png', (230,-120,170), (0,0,25), view_angle=30)
    elif which == 'din_explode':
        render(din_device(explode=40), 'img/03_hutschiene_explosion.png', (-260,-260,260), (0,0,85), view_angle=34)
    elif which == 'din_close':
        render(din_device(), 'img/04_hutschiene_bedienfeld.png', (-20,-60,190), (-5,0,58), view_angle=30)
    elif which == 'ap_closed':
        render(ap_device(), 'img/05_aufputz_geschlossen.png', (-190,-230,300), (0,0,30))
    elif which == 'ap_open':
        render(ap_device(open_lid=True), 'img/06_aufputz_offen.png', (-220,-300,330), (0,55,30), view_angle=36)
