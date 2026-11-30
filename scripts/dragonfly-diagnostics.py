"""Read desktop logs on the failed test disk using a native, read-only mount."""
from pathlib import Path
import shutil
import sys

from build import dragonfly_helper, prepare_seed
from dragonfly_vbox import install

location = Path(sys.argv[1]).resolve()
disk = location / "dragonfly-amd64.vdi"
if disk.is_file():
    work = location / "inspection"
    work.mkdir()
    helper = dragonfly_helper(work)
    try:
        install(work, helper, None, prepare_seed(work, "dragonfly", "inspect"), disk)
    finally:
        log = work / "install.log"
        if log.is_file():
            (location / "evidence").mkdir(exist_ok=True)
            shutil.copyfile(log, location / "evidence" / "guest-diagnostics.log")
