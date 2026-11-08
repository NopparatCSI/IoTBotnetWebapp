"""One local writer per ledger directory; released by the OS on process exit."""
import os
from pathlib import Path
class Busy(Exception):pass
class Lock:
    def __init__(self,path,*,existing=False):
        self.file=Path(path).open('r+b' if existing else 'a+b');self.locked=False
        try:
            if not existing and self.file.seek(0,2)==0:self.file.write(b'0');self.file.flush()
            self.file.seek(0)
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(self.file.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.file.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.locked=True
        except OSError as e:self.file.close();raise Busy('SINGLE_WRITER')from e
    def close(self):
        if self.locked:
            self.file.seek(0)
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(self.file.fileno(),msvcrt.LK_UNLCK,1)
            else:
                import fcntl
                fcntl.flock(self.file.fileno(),fcntl.LOCK_UN)
            self.locked=False
        self.file.close()
