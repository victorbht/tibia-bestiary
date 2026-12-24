"""Private PostgreSQL tracker backup and non-destructive restore verification.
Credentials are read from environment variables, never from command arguments.
"""
import argparse,hashlib,json,os,re,stat,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
from sqlalchemy.engine import make_url
import psycopg
from psycopg import sql


def digest(path):
    with Path(path).open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def connection_config(variable):
    value=os.environ.get(variable,'')
    if not value:raise ValueError(f'Configure {variable} no ambiente privado.')
    url=make_url(value)
    if url.get_backend_name()!='postgresql':raise ValueError('O backup operacional exige PostgreSQL.')
    env={**os.environ,'PGHOST':url.host or 'localhost','PGPORT':str(url.port or 5432),'PGDATABASE':url.database or '',
         'PGUSER':url.username or '', 'PGPASSWORD':url.password or '', 'PGSSLMODE':url.query.get('sslmode',os.getenv('BESTIARY_DB_SSLMODE','require'))}
    # libpq keyword arguments avoid password exposure through subprocess argv.
    kwargs={'host':env['PGHOST'],'port':env['PGPORT'],'dbname':env['PGDATABASE'],'user':env['PGUSER'],'password':env['PGPASSWORD'],'sslmode':env['PGSSLMODE'],'connect_timeout':10}
    return env,kwargs


def program(name):
    folder=os.getenv('TRACKER_PG_BIN_DIR')
    return str(Path(folder)/name)if folder else name


def check_client(name,major):
    result=subprocess.run([program(name),'--version'],capture_output=True,text=True,timeout=10)
    match=re.search(r'(\d+)\.',result.stdout)
    if result.returncode or not match or int(match.group(1))!=major:
        raise ValueError('Use clientes pg_dump/pg_restore da mesma versão principal do PostgreSQL de origem. Configure TRACKER_PG_BIN_DIR se necessário.')


def identity(config):return tuple(str(config[k]).lower() for k in ('host','port','dbname'))


def counts(connection):
    names=[r[0]for r in connection.execute("SELECT tablename FROM pg_tables WHERE schemaname='tracker' ORDER BY tablename")]
    return {name:connection.execute(sql.SQL('SELECT count(*) FROM tracker.{}').format(sql.Identifier(name))).fetchone()[0] for name in names}


def private_directory(path):
    path=Path(path).expanduser();path.mkdir(parents=True,exist_ok=True,mode=0o700)
    if path.is_symlink()or path.stat().st_mode&0o077:raise ValueError('Use uma pasta privada com permissão 700.')
    return path


def create_backup(directory,source_env='BESTIARY_DATABASE_URL'):
    env,config=connection_config(source_env);folder=private_directory(directory)
    name='tracker-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    archive=folder/(name+'.dump');manifest=folder/(name+'.json');partial=folder/(name+'.dump.part')
    try:
        with psycopg.connect(**config)as conn:
            major=conn.info.server_version//10000
            check_client('pg_dump',major)
            conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
            snapshot=conn.execute('SELECT pg_export_snapshot()').fetchone()[0]
            totals=counts(conn)
            if not totals:raise ValueError('Nenhuma tabela tracker encontrada; backup recusado.')
            descriptor=os.open(partial,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(descriptor,'wb')as output:
                result=subprocess.run([program('pg_dump'),'--format=custom','--no-owner','--no-privileges','--schema=tracker','--snapshot='+snapshot],env=env,stdout=output,stderr=subprocess.PIPE,timeout=600)
            if result.returncode:raise RuntimeError('O pg_dump falhou. Confira conexão, permissões e versão do cliente PostgreSQL.')
        checksum=digest(partial)
        details={'format_version':1,'postgres_major':major,'exported_at':datetime.now(timezone.utc).isoformat(),'schema':'tracker','tables':totals,'sha256':checksum,'archive':archive.name,'scope':'Backup operacional privado; pode conter dados de todas as contas e configurações internas. Não compartilhar como exportação de personagem.'}
        with os.fdopen(os.open(manifest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w')as file:json.dump(details,file,ensure_ascii=False,indent=2)
        partial.replace(archive)
        return archive,manifest
    except BaseException:
        partial.unlink(missing_ok=True);manifest.unlink(missing_ok=True)
        raise


def verify_restore(archive,manifest,target_env='BESTIARY_RESTORE_DATABASE_URL',source_env='BESTIARY_DATABASE_URL'):
    archive=Path(archive);manifest=Path(manifest)
    if archive.is_symlink()or manifest.is_symlink():raise ValueError('Use arquivos regulares do backup.')
    details=json.loads(manifest.read_text())
    if details.get('format_version')!=1 or details.get('schema')!='tracker' or details.get('archive')!=archive.name:raise ValueError('Manifesto incompatível.')
    if digest(archive)!=details['sha256']:raise ValueError('O arquivo não confere com o manifesto.')
    env,target=connection_config(target_env);_,source=connection_config(source_env)
    if identity(source)==identity(target):raise ValueError('A restauração de teste não pode usar o banco de origem.')
    with psycopg.connect(**target)as conn:
        major=conn.info.server_version//10000
        if major!=details.get('postgres_major'):raise ValueError('O destino de teste deve ter a mesma versão principal do backup.')
        check_client('pg_restore',major)
        populated=conn.execute("SELECT count(*) FROM pg_tables WHERE schemaname NOT IN ('pg_catalog','information_schema')").fetchone()[0]
        if populated:raise ValueError('O destino precisa ser um banco isolado e vazio. Nenhuma tabela será apagada.')
    result=subprocess.run([program('pg_restore'),'--dbname='+env['PGDATABASE'],'--exit-on-error','--single-transaction','--no-owner','--no-privileges',str(archive)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=600)
    if result.returncode:raise RuntimeError('A restauração falhou; o banco de origem não foi alterado.')
    with psycopg.connect(**target)as conn:actual=counts(conn)
    if actual!=details['tables']:raise ValueError('A restauração não confere com as contagens do manifesto.')
    return {'verified':True,'tables':len(actual),'rows':sum(actual.values())}


def main():
    parser=argparse.ArgumentParser(description='Backup operacional privado do Tibia Tracker')
    sub=parser.add_subparsers(dest='action',required=True)
    create=sub.add_parser('create');create.add_argument('--output-dir',required=True);create.add_argument('--source-env',default='BESTIARY_DATABASE_URL')
    restore=sub.add_parser('verify-restore');restore.add_argument('--archive',required=True);restore.add_argument('--manifest',required=True);restore.add_argument('--target-env',default='BESTIARY_RESTORE_DATABASE_URL');restore.add_argument('--source-env',default='BESTIARY_DATABASE_URL')
    args=parser.parse_args()
    try:
        if args.action=='create':
            archive,manifest=create_backup(args.output_dir,args.source_env);print(json.dumps({'archive':str(archive),'manifest':str(manifest),'status':'created'}))
        else:print(json.dumps(verify_restore(args.archive,args.manifest,args.target_env,args.source_env)))
        return 0
    except Exception:
        # Driver exceptions can contain connection details. Keep CLI output sanitized.
        print('Não foi possível concluir. Confira o ambiente privado, o destino vazio e os clientes PostgreSQL. Nenhuma credencial foi exibida.',file=sys.stderr)
        return 1

if __name__=='__main__':raise SystemExit(main())
