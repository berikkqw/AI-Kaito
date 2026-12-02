import sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path[:0]=[str(root/'.deps'),str(root)]
from doai.island import main
raise SystemExit(main())
