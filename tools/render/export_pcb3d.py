# Headless driver for the pcb2blender KiCad exporter (v2.17.5), for KiCad 10:
#   export_pcb3d.py <exporter dir> <board.kicad_pcb> <out.pcb3d>
# The plugin itself expects the PCB editor GUI (pcbnew.GetBoard, pcbnew.ExportVRML); this supplies both headless.
import sys, types, pathlib
import pcbnew
exp_dir, pcb, out = sys.argv[1:4]
board = pcbnew.LoadBoard(pcb)
pcbnew.GetBoard = lambda: board            # the plugin reads the GUI's board
def ExportVRML(path, scale, unspec, dnp, models, relpaths, subdir, x, y):
    # the plugin calls pcbnew.ExportVRML (GUI only); kicad-cli runs the same exporter headless
    import subprocess, os
    assert scale == 0.001 and (x, y) == (0.0, 0.0)
    cmd = [os.path.join(os.path.dirname(sys.executable), 'kicad-cli.exe'), 'pcb', 'export', 'vrml', '--force', '--units', 'm',
           '--user-origin', '0x0mm', '-o', str(path)]
    if not unspec: cmd.append('--no-unspecified')
    if not dnp: cmd.append('--no-dnp')
    if models: cmd += ['--models-dir', str(subdir)] + (['--models-relative'] if relpaths else [])
    cmd.append(pcb)
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stdout[-300:], r.stderr[-300:])
    return r.returncode == 0
pcbnew.ExportVRML = ExportVRML
pkg = types.ModuleType('p2b'); pkg.__path__ = [str(pathlib.Path(exp_dir) / 'plugins')]; sys.modules['p2b'] = pkg
import importlib
export = importlib.import_module('p2b.export')
boarddefs, ignored = export.get_boarddefs(board)
export.export_pcb3d(out, boarddefs)
print('wrote', out)
