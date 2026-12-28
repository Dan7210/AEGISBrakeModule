"""KiCad 10 finishing: project-local 3D models, R16 DNP label on silk. Usage: post10.py <stage dir>
(FOOTPRINT.Models() hands back copies in KiCad 10, so model paths are rewritten in the file text.)"""
import pcbnew, sys, os, re, shutil
ST = sys.argv[1]; PCB = os.path.join(ST, 'MotorcycleBLC.kicad_pcb')
K3D = os.environ.get('KICAD_DIR', 'C:/Program Files/KiCad/10.0') + '/share/kicad/3dmodels/'
LOC = os.path.join(ST, 'AEGIS.3dshapes')
SWMODEL = 'SW-SMD_4P-L5.1-W5.1-P3.70-LS6.5-TL_H1.5.step'     # EasyEDA model for XKB TS-1187A (C318884); none in KiCad lib
USBMODEL = 'USB-C_SMD-TYPE-C-31-M-12.wrl'                      # EasyEDA model for HRO TYPE-C-31-M-12 (C165948); none in KiCad lib

b = pcbnew.LoadBoard(PCB)
r16 = [f for f in b.GetFootprints() if f.GetReference() == 'R16'][0]
ref = r16.Reference(); ref.SetLayer(pcbnew.F_SilkS); ref.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(70.0), pcbnew.FromMM(62.9)))
b.Save(PCB)

t = open(PCB, encoding='utf8').read()
used = set()
def model_block(m):
    s = m.group(0); fn = m.group(1)
    if 'SW_Push_1P1T_XKB_TS-1187A' in fn:
        base = SWMODEL
    elif 'USB_C_Receptacle_HRO_TYPE-C-31-M-12' in fn:
        base = USBMODEL
        # align on the shell-leg holes: EasyEDA model origin sits 0.58 mm behind KiCad origin (checked against render: body front on the Fab outline, pins on pads)
        s = re.sub(r'\(offset\s*\(xyz [^)]*\)\s*\)', '(offset (xyz 0 -0.58 0))', s)
        s = re.sub(r'\(rotate\s*\(xyz [^)]*\)\s*\)', '(rotate (xyz 0 0 180))', s)
    elif fn.startswith('${KICAD10_3DMODEL_DIR}/'):
        rel = fn[len('${KICAD10_3DMODEL_DIR}/'):]; base = os.path.basename(rel)
        if not os.path.exists(os.path.join(LOC, base)):
            shutil.copy(K3D + rel, os.path.join(LOC, base)); print('copied', base)
    else:
        base = os.path.basename(fn)
    used.add(base)
    if not os.path.exists(os.path.join(LOC, base)): print('MISSING model', base)
    return s.replace('"%s"' % fn, '"${KIPRJMOD}/AEGIS.3dshapes/%s"' % base, 1)
t = re.sub(r'\(model "([^"]+)"(?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)', model_block, t)
open(PCB, 'w', encoding='utf8').write(t)
for fn in sorted(os.listdir(LOC)):
    stem = os.path.splitext(fn)[0]
    if not any(os.path.splitext(u)[0] == stem for u in used):
        os.remove(os.path.join(LOC, fn)); print('removed unused', fn)
print('models in use', sorted(used))
