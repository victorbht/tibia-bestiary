import importlib.util
from pathlib import Path
import pytest
spec=importlib.util.spec_from_file_location('database_backup',Path(__file__).resolve().parents[2]/'scripts/database_backup.py')
backup=importlib.util.module_from_spec(spec);spec.loader.exec_module(backup)


def test_connection_credentials_stay_in_environment_not_command_arguments(monkeypatch):
    monkeypatch.setenv('BACKUP_TEST_URL','postgresql://admin:p%40ss%24word@localhost:5432/tracker')
    env,kwargs=backup.connection_config('BACKUP_TEST_URL')
    assert kwargs['password']=='p@ss$word' and env['PGPASSWORD']=='p@ss$word'
    assert backup.identity(kwargs)==('localhost','5432','tracker')
    monkeypatch.setenv('BACKUP_TEST_URL','sqlite:///./data.db')
    with pytest.raises(ValueError):backup.connection_config('BACKUP_TEST_URL')


def test_private_backup_destination_rejects_shared_or_symlink_directory(tmp_path):
    private=tmp_path/'private';assert backup.private_directory(private)==private
    assert private.stat().st_mode&0o077==0
    shared=tmp_path/'shared';shared.mkdir();shared.chmod(0o755)
    with pytest.raises(ValueError):backup.private_directory(shared)
    link=tmp_path/'link';link.symlink_to(private,target_is_directory=True)
    with pytest.raises(ValueError):backup.private_directory(link)


def test_same_database_restore_is_rejected_before_any_connection(tmp_path,monkeypatch):
    import hashlib,json
    archive=tmp_path/'backup.dump';archive.write_bytes(b'archive')
    manifest=tmp_path/'backup.json';manifest.write_text(json.dumps({'archive':archive.name,'format_version':1,'schema':'tracker','sha256':hashlib.sha256(archive.read_bytes()).hexdigest()}))
    for key in ['BESTIARY_DATABASE_URL','BESTIARY_RESTORE_DATABASE_URL']:monkeypatch.setenv(key,'postgresql://admin:private@localhost/db')
    monkeypatch.setattr(backup.psycopg,'connect',lambda **_:pytest.fail('Source/target equality must be checked first'))
    with pytest.raises(ValueError,match='origem'):backup.verify_restore(archive,manifest)
    archive.write_bytes(b'broken')
    with pytest.raises(ValueError,match='confere'):backup.verify_restore(archive,manifest)


def test_backup_rejects_a_different_client_major_version(monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setenv('TRACKER_PG_BIN_DIR','/private/postgresql/16/bin')
    assert backup.program('pg_dump')=='/private/postgresql/16/bin/pg_dump'
    monkeypatch.setattr(backup.subprocess,'run',lambda *a,**k:SimpleNamespace(returncode=0,stdout='pg_dump (PostgreSQL) 18.1'))
    with pytest.raises(ValueError,match='mesma versão'):backup.check_client('pg_dump',16)
    monkeypatch.setattr(backup.subprocess,'run',lambda *a,**k:SimpleNamespace(returncode=0,stdout='pg_dump (PostgreSQL) 16.4'))
    backup.check_client('pg_dump',16)
