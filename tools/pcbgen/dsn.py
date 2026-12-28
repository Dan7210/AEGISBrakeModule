import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1])
if sys.argv[2]=='export': print(pcbnew.ExportSpecctraDSN(b,sys.argv[3]))
else:
    print(pcbnew.ImportSpecctraSES(b,sys.argv[3])); b.Save(sys.argv[1])
