"""Source-reviewed Rattica supplement. Public references only; never player progress."""
import json
from pathlib import Path

DATA=json.loads((Path(__file__).resolve().parents[1]/'data/rattica_references.json').read_text(encoding='utf-8'))
ITEMS={row['name'].casefold():row for row in DATA['items']}


def apply_catalog(session):
    """Refresh only the reviewed identities, keeping primary keys and all kill records."""
    from sqlmodel import select
    from app.models import Creature,Boss
    for kind,model in (('creatures',Creature),('bosses',Boss)):
        existing={row.name.casefold():row for row in session.exec(select(model)).all()}
        for reference in DATA['catalog'][kind]:
            row=existing.get(reference['name'].casefold())
            if row is None:row=model(**reference)
            else:
                for field,value in reference.items():
                    if field!='external_id' or value is not None:setattr(row,field,value)
            session.add(row)
