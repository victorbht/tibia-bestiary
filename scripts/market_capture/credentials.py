"""Collector credentials stay in the OS keychain, never reports or command arguments."""
import hashlib
import os
from pathlib import Path
import platform
import subprocess
import tempfile
from urllib.parse import urlsplit

DEFAULT_API='https://tibiatracker.onrender.com'
CONFIG=Path.home()/'Library/Application Support/TibiaTracker/market-collector.json'


def origin(api):
    target=urlsplit(api)
    if target.username or target.password or target.query or target.fragment or target.path not in ('','/')or not target.hostname:
        raise ValueError('Informe somente a origem da API, sem caminho ou credenciais.')
    if target.scheme!='https'and not(target.scheme=='http'and target.hostname in ('localhost','127.0.0.1','::1')):
        raise ValueError('A API deve usar HTTPS.')
    return api.rstrip('/')


def helper():
    if platform.system()!='Darwin':raise ValueError('Configure BESTIARY_COLLECTOR_TOKEN no ambiente deste computador.')
    source=Path(__file__).with_name('collector_keychain.swift');digest=hashlib.sha256(source.read_bytes()).hexdigest()
    cache=Path.home()/'Library/Caches/TibiaTracker';cache.mkdir(parents=True,exist_ok=True,mode=0o700)
    binary=cache/'collector-keychain';stamp=cache/'collector-keychain.sha256'
    if not binary.exists()or not stamp.exists()or stamp.read_text()!=digest:
        with tempfile.TemporaryDirectory(dir=cache)as temp:
            target=Path(temp)/'keychain'
            subprocess.run(['xcrun','swiftc','-O',str(source),'-o',str(target)],check=True,capture_output=True,timeout=180)
            target.chmod(0o700);target.replace(binary);stamp.write_text(digest)
    return binary


def load_token(api=DEFAULT_API):
    token=os.environ.get('BESTIARY_COLLECTOR_TOKEN','').strip()
    if not token:
        result=subprocess.run([str(helper()),'read',origin(api)],capture_output=True,text=True,timeout=60)
        if result.returncode:raise ValueError('Configure o envio automático pela opção 5 do atalho.')
        token=result.stdout.strip()
    if not token or '\n'in token or '\r'in token:raise ValueError('Credencial do coletor inválida.')
    return token


def store_token(api,token):
    result=subprocess.run([str(helper()),'store',origin(api)],input=token,capture_output=True,text=True,timeout=60)
    if result.returncode:raise ValueError('Não foi possível guardar a credencial no Chaves do macOS.')
