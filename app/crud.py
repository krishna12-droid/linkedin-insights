from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from app import models, schemas
from typing import Optional

async def get_page_by_id(db: AsyncSession, page_id: str):
    # Eager load posts and people to prevent MissingGreenlet errors in async
    query = select(models.Page).where(models.Page.linkedin_id == page_id)\
        .options(selectinload(models.Page.posts).selectinload(models.Post.comments), selectinload(models.Page.people))
    result = await db.execute(query)
    return result.scalars().first()

async def get_page_by_url(db: AsyncSession, url: str):
    query = select(models.Page).where(models.Page.url == url)\
        .options(selectinload(models.Page.posts), selectinload(models.Page.people))
    result = await db.execute(query)
    return result.scalars().first()

async def create_page(db: AsyncSession, page: schemas.PageCreate):
    db_page = models.Page(**page.dict())
    db.add(db_page)
    await db.commit()
    await db.refresh(db_page)
    return db_page

async def get_pages(
    db: AsyncSession, 
    skip: int = 0, 
    limit: int = 10, 
    min_followers: int = 0, 
    max_followers: Optional[int] = None, 
    industry: Optional[str] = None,
    name: Optional[str] = None
):
    query = select(models.Page).offset(skip).limit(limit).options(selectinload(models.Page.posts), selectinload(models.Page.people))
    
    if min_followers:
        query = query.where(models.Page.follower_count >= min_followers)
    if max_followers:
        query = query.where(models.Page.follower_count <= max_followers)
    if industry:
        query = query.where(models.Page.industry.ilike(f"%{industry}%"))
    if name:
        query = query.where(models.Page.name.ilike(f"%{name}%"))
        
    if name:
        query = query.where(models.Page.name.ilike(f"%{name}%"))
        
    result = await db.execute(query)
    return result.scalars().all()

async def get_pages_by_ids(db: AsyncSession, page_ids: list[str]):
    query = select(models.Page).where(models.Page.linkedin_id.in_(page_ids))\
        .options(selectinload(models.Page.posts), selectinload(models.Page.people))
    result = await db.execute(query)
    return result.scalars().all()
