"""CI-only restore test in a separate temporary database; never targets production."""
import os,tempfile,uuid
from pathlib import Path
import psycopg
from psycopg import sql
from database_backup import connection_config,create_backup,verify_restore

if os.getenv('GITHUB_ACTIONS')!='true':raise SystemExit('Este teste cria um banco temporário apenas no CI.')
_,source=connection_config('BESTIARY_DATABASE_URL')
if source['host']not in ('localhost','127.0.0.1'):raise SystemExit('O teste exige PostgreSQL local de CI.')
name='tracker_restore_'+uuid.uuid4().hex
with psycopg.connect(**source,autocommit=True)as admin:
    admin.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(name)))
    try:
        os.environ['BESTIARY_RESTORE_DATABASE_URL']='postgresql://'+source['user']+':'+source['password']+'@localhost:'+str(source['port'])+'/'+name
        with tempfile.TemporaryDirectory(prefix='tracker-backup-ci-')as directory:
            Path(directory).chmod(0o700)
            archive,manifest=create_backup(directory)
            result=verify_restore(archive,manifest)
            assert result['verified'] and result['tables']>0
            print('PostgreSQL: consistent private backup and isolated restore verified')
    finally:admin.execute(sql.SQL('DROP DATABASE {} WITH (FORCE)').format(sql.Identifier(name)))
