from pathlib import Path
import shutil, sys
out=Path(sys.argv[1] if len(sys.argv)>1 else "dist")
shutil.copytree(Path(__file__).parent/"web",out,dirs_exist_ok=True)
(out/"mode.js").write_text("window.ORBIT_DEMO = true;\n")
