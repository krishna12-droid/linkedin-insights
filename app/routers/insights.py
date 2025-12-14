from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app import database, models, schemas, crud
from app.services import ai_summary, image_storage
# Import scraper dynamically or assume it's available. Based on directory listing, it is in app/scraper/linkedin_scraper.py
from app.scraper import linkedin_scraper as scraper

router = APIRouter(
    tags=["LinkedIn Insights"],
    responses={404: {"description": "Not found"}}
)

@router.get(
    "/page/{page_id:path}", 
    response_model=schemas.Page,
    summary="Get Page Insights",
    description="Fetch details of a LinkedIn Page by its ID (slug) or full URL. Checks DB first, then scrapes if not found.",
    response_description="Detailed Page object including posts and people."
)
async def get_page_insights(
    page_id: str,
    force_update: bool = Query(False, description="Force re-scrape from LinkedIn"),
    db: AsyncSession = Depends(database.get_db)
):
    """
    Get insights for a specific LinkedIn ID (e.g., 'deepsolv') or full URL (e.g., 'https://www.linkedin.com/company/deepsolv').
    """
    # 1. Cleaner: Extract ID if full URL is passed
    import re
    if "linkedin.com/company/" in page_id:
        # Extract the part after /company/ and remove trailing slashes/query params
        match = re.search(r"company/([^/?]+)", page_id)
        if match:
            page_id = match.group(1)
    
    # Remove any trailing slash just in case
    page_id = page_id.strip("/")

    # 1. Check DB
    db_page = await crud.get_page_by_id(db, page_id)
    
    if not force_update and db_page:
        return db_page
    
    # 2. If not found, scrape
    try:
        scraper_instance = scraper.LinkedInScraper()
        try:
             scraped_data = await scraper_instance.scrape_page(page_id)
        finally:
             await scraper_instance.stop()

        page_data = scraped_data["page"]
        posts_data = scraped_data["posts"]
        people_data = scraped_data.get("people", [])
        
        # generate summary
        summary = await ai_summary.generate_summary(page_data)
        page_data["description"] = f"{page_data.get('description', '')}\n\nAI Summary:\n{summary}"

        # Clone Profile Picture
        if page_data.get("profile_picture_url") and page_data["profile_picture_url"].startswith("http"):
            page_data["profile_picture_url"] = await image_storage.clone_image(page_data["profile_picture_url"])

        # 3. Save to DB
        # Check if exists to avoid dupes on force_update (simple logic: delete old or update? For now, we assume new or simple upsert logic is tricky with relations, so we might fail integrity if not careful. 
        # Ideally we update, but simplistic approach: if force_update and exists, delete first? Or just update fields. 
        # For this demo, if found above we returned. If force_update, we might need to handle existing.
        if db_page:
            # Quick delete for demo simplicity to refresh relations
            await db.delete(db_page)
            await db.commit()
            
        new_page = models.Page(**page_data)
        db.add(new_page)
        await db.commit()
        await db.refresh(new_page)
        
        # Create Posts & Comments
        for post_dict in posts_data:
            comments_limit = post_dict.pop("comments", [])
            new_post = models.Post(**post_dict, page_id=new_page.id)
            db.add(new_post)
            await db.flush() # Get ID
            
            for comment in comments_limit:
                new_comment = models.Comment(**comment, post_id=new_post.id)
                db.add(new_comment)

        # Create People
        for person in people_data:
            new_person = models.Person(**person, page_id=new_page.id)
            db.add(new_person)
            
        await db.commit()
        
        # Reload with relations
        final_page = await crud.get_page_by_id(db, page_id)
        return final_page

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to scrape page: {str(e)}")

@router.get(
    "/pages", 
    response_model=List[schemas.Page],
    summary="List Pages",
    description="Get a list of stored pages with filtering options."
)
async def list_pages(
    min_followers: Optional[int] = Query(0, description="Minimum follower count"),
    max_followers: Optional[int] = Query(None, description="Maximum follower count"),
    industry: Optional[str] = Query(None, description="Filter by industry (case-insensitive)"),
    name: Optional[str] = Query(None, description="Search by Name (case-insensitive)"),
    skip: int = 0,
    limit: int = 10,
    db: AsyncSession = Depends(database.get_db)
):
    pages = await crud.get_pages(
        db, 
        skip=skip, 
        limit=limit, 
        min_followers=min_followers, 
        max_followers=max_followers, 
        industry=industry,
        name=name
    )
    return pages

@router.delete(
    "/page/{page_id}",
    summary="Delete Page",
    description="Remove a page and its associated data from the database.",
    status_code=204
)
async def delete_page(
    page_id: str,
    db: AsyncSession = Depends(database.get_db)
):
    db_page = await crud.get_page_by_id(db, page_id)
    if not db_page:
        raise HTTPException(status_code=404, detail="Page not found")
    
    await db.delete(db_page)
    await db.commit()
    return None

@router.put(
    "/page/{page_id}",
    response_model=schemas.Page,
    summary="Update Page Details",
    description="Manually update page details. Fields not provided will remain unchanged."
)
async def update_page(
    page_id: str,
    page_update: schemas.PageCreate,
    db: AsyncSession = Depends(database.get_db)
):
    db_page = await crud.get_page_by_id(db, page_id)
    if not db_page:
        raise HTTPException(status_code=404, detail="Page not found")
    
    update_data = page_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_page, key, value)
        
    await db.commit()
    await db.refresh(db_page)
    return final_page

# --- Simplified "Action" Endpoints ---

def _extract_page_id(raw_id: str) -> str:
    import re
    if "linkedin.com/company/" in raw_id:
        match = re.search(r"company/([^/?]+)", raw_id)
        if match:
            return match.group(1).strip("/")
    return raw_id.strip().strip("/")

@router.post(
    "/update",
    response_model=schemas.Page,
    summary="Update/Scrape Page (Simple)",
    description="Trigger a fresh scrape for a page by providing just its ID or URL in the body."
)
async def update_page_simple(
    request: schemas.PageIdRequest,
    db: AsyncSession = Depends(database.get_db)
):
    page_id = _extract_page_id(request.page_id)
    # Reuse the logic from get_page_insights (force_update=True)
    return await get_page_insights(page_id=page_id, force_update=True, db=db)

@router.post(
    "/pages/list",
    response_model=List[schemas.Page],
    summary="List Specific Pages",
    description="Get details for a specific list of Page IDs from the database."
)
async def list_pages_simple(
    request: schemas.PageListRequest,
    db: AsyncSession = Depends(database.get_db)
):
    cleaned_ids = [_extract_page_id(pid) for pid in request.page_ids]
    return await crud.get_pages_by_ids(db, cleaned_ids)

@router.post(
    "/page/{page_id}/posts/bulk",
    summary="Upload Posts for a Page",
    description="Bulk upload posts scraped locally for a specific page"
)
async def upload_posts(
    page_id: str,
    posts: List[schemas.PostCreate],
    db: AsyncSession = Depends(database.get_db)
):
    """Upload multiple posts for a page"""
    page_id = _extract_page_id(page_id)
    
    # Get or create the page
    db_page = await crud.get_page_by_id(db, page_id)
    if not db_page:
        raise HTTPException(status_code=404, detail=f"Page {page_id} not found. Please create it first using POST /update")
    
    # Delete existing posts for this page
    from sqlalchemy import delete
    await db.execute(delete(models.Post).where(models.Post.page_id == db_page.id))
    
    # Add new posts
    created_posts = []
    for post_data in posts:
        db_post = models.Post(
            page_id=db_page.id,
            content=post_data.content,
            likes_count=post_data.likes_count,
            comments_count=post_data.comments_count,
            post_url=post_data.post_url,
            published_date=post_data.published_date
        )
        db.add(db_post)
        created_posts.append(db_post)
    
    await db.commit()
    
    return {
        "message": f"Successfully uploaded {len(created_posts)} posts for {page_id}",
        "count": len(created_posts)
    }

@router.post(
    "/page/{page_id}/people/bulk",
    summary="Upload People for a Page",
    description="Bulk upload people/employees scraped locally for a specific page"
)
async def upload_people(
    page_id: str,
    people: List[schemas.PersonCreate],
    db: AsyncSession = Depends(database.get_db)
):
    """Upload multiple people for a page"""
    page_id = _extract_page_id(page_id)
    
    # Get or create the page
    db_page = await crud.get_page_by_id(db, page_id)
    if not db_page:
        raise HTTPException(status_code=404, detail=f"Page {page_id} not found. Please create it first using POST /update")
    
    # Delete existing people for this page
    from sqlalchemy import delete
    await db.execute(delete(models.Person).where(models.Person.page_id == db_page.id))
    
    # Add new people
    created_people = []
    for person_data in people:
        db_person = models.Person(
            page_id=db_page.id,
            name=person_data.name,
            designation=person_data.designation,
            profile_url=person_data.profile_url
        )
        db.add(db_person)
        created_people.append(db_person)
    
    await db.commit()
    
    return {
        "message": f"Successfully uploaded {len(created_people)} people for {page_id}",
        "count": len(created_people)
    }

