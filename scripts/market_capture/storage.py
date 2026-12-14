"""Stop before capture/report writes when the local disk is critically full."""
import errno
from pathlib import Path
import shutil

GIB=1024**3
RUNTIME_RESERVE=128*1024**2
MESSAGE='Espaço insuficiente no disco. Libere pelo menos 2 GB e execute novamente a mesma opção. Os itens ainda não consultados continuam pendentes.'


class StorageError(OSError):
    def __init__(self,detail=''):super().__init__(errno.ENOSPC,MESSAGE+(' '+detail if detail else''))


def ensure_space(*paths,minimum=GIB):
    for value in paths:
        path=Path(value)
        while not path.exists()and path!=path.parent:path=path.parent
        free=shutil.disk_usage(path).free
        if free<minimum:raise StorageError(f'Disponível: {free/1024**2:.0f} MB. Reserva necessária: {minimum/1024**2:.0f} MB.')


def is_full(error):return isinstance(error,OSError)and error.errno==errno.ENOSPC
