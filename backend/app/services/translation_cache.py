"""Persistent cache for validated translations of public references, never player data."""
import logging
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, select
from app.models import ReferenceTranslation
from app.services.reference_language import TEXT_FIELDS, translation_key

logger=logging.getLogger(__name__)


def cached_translations(session,details,terms):
    keys=[translation_key(details[key],terms) for key in TEXT_FIELDS if details.get(key)]
    if not keys:return {}
    try:
        with Session(session.bind) as cache_session:
            return {row.source_hash:row.translated_text for row in cache_session.exec(
                select(ReferenceTranslation).where(ReferenceTranslation.source_hash.in_(keys))).all()}
    except SQLAlchemyError:
        logger.warning('Public translation cache temporarily unavailable')
        return {}


def save_translations(session,result,terms):
    from sqlalchemy.dialects.sqlite import insert as sqlite_insert
    from sqlalchemy.dialects.postgresql import insert as postgres_insert
    rows=[]
    for field in result['translated_fields']:
        source=result['original_texts'].get(field)
        translated=result.get(field)
        if source and translated and source!=translated:
            rows.append({'source_hash':translation_key(source,terms),'translated_text':translated})
    if not rows:return
    insert=postgres_insert if session.bind.dialect.name=='postgresql' else sqlite_insert
    try:
        # Idempotent even if different requests translate the same boss concurrently.
        with Session(session.bind) as cache_session:
            for row in rows:
                cache_session.execute(insert(ReferenceTranslation).values(**row).on_conflict_do_nothing(index_elements=['source_hash']))
            cache_session.commit()
    except SQLAlchemyError:
        logger.warning('Public translation cache could not be saved')
