"""Disposable local UI fixture. Never connects to a configured/user database."""
import argparse,json,os,sys,tempfile
from contextlib import nullcontext
from pathlib import Path
from datetime import datetime,timezone,timedelta
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,required=True);parser.add_argument('--data-dir');args=parser.parse_args()
if args.data_dir:
    directory=Path(args.data_dir).resolve()
    if directory.parent!=Path(tempfile.gettempdir()).resolve()or not directory.name.startswith('tracker-ui-review-')or(directory/'fixture.db').exists():parser.error('Use um diretório temporário de revisão novo.')
with(nullcontext(args.data_dir)if args.data_dir else tempfile.TemporaryDirectory(prefix='tracker-ui-review-'))as temporary:
    os.environ.update(BESTIARY_DATABASE_URL='sqlite:///'+str(Path(temporary)/'fixture.db'),BESTIARY_ONLINE='1',SUPABASE_URL='https://ui-review.supabase.co',SUPABASE_ANON_KEY='synthetic-public-key',SUPABASE_SERVICE_ROLE_KEY='synthetic-private-key',BESTIARY_ADMIN_EMAILS='admin@example.invalid',BESTIARY_MARKET_SHARED='1')
    os.environ.pop('BESTIARY_FRONTEND_DIR',None);os.environ.pop('RENDER',None)
    from fastapi import HTTPException
    from fastapi.responses import JSONResponse,Response
    from sqlmodel import Session,select
    from app.main import app
    from fastapi.middleware.cors import CORSMiddleware
    from app.database import engine,init_db,get_session
    from app.models import Character,Creature,Boss,BestiaryProgress,HuntObjective,CharacterGoal,GuildMember,MarketObservation,SharedMarketQuote
    from app.services import online_auth
    def provider(method,path,*,token=None,**kwargs):
        if token=='ui-new-session':return {'id':'ui-new-owner','email':'new@example.invalid','email_confirmed_at':'2026-01-01'}
        if token=='ui-admin-session':return {'id':'ui-admin-owner','email':'admin@example.invalid','email_confirmed_at':'2026-01-01'}
        if token!='ui-review-session':raise HTTPException(401,'Sessão sintética inválida')
        return {'id':'ui-review-owner','email':'review@example.invalid','email_confirmed_at':'2026-01-01'}
    online_auth.provider_request=provider
    # No real Tibia queries or writes outside this disposable fixture.
    from app.services import character_level
    character_level.lookup_level=lambda name: {'Knight de Exemplo':140,'Druid de Exemplo':470}[name]
    def sessions():
        with Session(engine)as session:yield session
    app.dependency_overrides[get_session]=sessions
    init_db()
    catalog=json.loads((root/'backend/catalog.json').read_text())
    with Session(engine)as session:
        session.add_all([Creature(**r)for r in catalog['creatures']]);session.add_all([Boss(**r)for r in catalog['bosses']]);session.flush()
        session.add_all([GuildMember(email='review@example.invalid'),GuildMember(email='new@example.invalid'),Character(id=1,owner_id='ui-review-owner',name='Knight de Exemplo',world='Antica',level=140,vocation='Elite Knight',gender='male',is_main=True,guild_public=True),Character(id=2,owner_id='ui-review-owner',name='Druid de Exemplo',world='Antica',level=470,vocation='Elder Druid',gender='female',guild_public=True),Character(id=3,owner_id='ui-community-owner',name='Paladin da Comunidade',world='Antica',level=250,vocation='Royal Paladin',guild_public=True)])
        session.flush()
        for index,name in enumerate(['Cave Rat','Dragon','Giant Spider','Cyclops','Hydra','Dragon Lord','Werewolf','Werebear','Wereboar']):
            creature=session.exec(select(Creature).where(Creature.name==name)).first()
            if creature:
                session.add(BestiaryProgress(character_id=1,creature_id=creature.id,kills=min(50+index*55,creature.kills_required),echo_warden_completed=index==0));session.add(HuntObjective(character_id=1,creature_id=creature.id))
        session.add(CharacterGoal(character_id=1,daily_valid_kills=500))
        for index,name in enumerate(['Tibia Coin','Gold Token','Silver Token']):
            row=MarketObservation(character_id=1,item_name=name.lower(),display_name=name,world='Antica',buy_offer=40000+index*5000,sell_offer=42000+index*5000);session.add(row);session.flush();session.add(SharedMarketQuote(observation_id=row.id,character_id=1,owner_id='ui-review-owner',author_name='Knight de Exemplo'))
        session.commit()
    @app.middleware('http')
    async def external_fixtures(request,call_next):
        path=request.url.path
        if path=='/online/weekly-reminder':return JSONResponse({'cycle_start':'2026-01-01','reset_at':'2026-01-01T06:00:00-03:00','due':False})
        if path=='/daily-boosts':return JSONResponse({k:{'name':name,'status':'available','checked_at':datetime.now(timezone.utc).isoformat()}for k,name in [('creature','Dragon'),('boss','Scarlett Etzel')]})
        if path=='/worlds':return JSONResponse({'names':['Antica','Deslumbra','Yubra']})
        if '/sprites/'in path or '/sprite/'in path or '/item-sprites/'in path or path.endswith('/sprite'):return Response(status_code=404)
        return await call_next(request)
    app.add_middleware(CORSMiddleware,allow_origins=['http://127.0.0.1:5197'],allow_headers=['*'],allow_methods=['*'])
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=args.port,log_level='warning',access_log=False)
