import os
import aiohttp
import aiofiles
import logging
from uuid import uuid4

logger = logging.getLogger(__name__)

STATIC_DIR = "static/images"
os.makedirs(STATIC_DIR, exist_ok=True)

async def clone_image(url: str) -> str:
    """
    Downloads an image from the original URL and saves it locally (simulating S3/GCS).
    Returns the local static URL.
    """
    if not url or not url.startswith("http"):
        return url

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=10) as resp:
                if resp.status == 200:
                    ext = "jpg" # Default
                    if "png" in resp.headers.get("Content-Type", ""):
                        ext = "png"
                    
                    filename = f"{uuid4().hex}.{ext}"
                    filepath = os.path.join(STATIC_DIR, filename)
                    
                    f = await aiofiles.open(filepath, mode='wb')
                    await f.write(await resp.read())
                    await f.close()
                    
                    # Return path relative to domain
                    # In a real app with S3, this would be the S3 URL.
                    return f"/static/images/{filename}"
                else:
                    logger.warning(f"Failed to clone image {url}: Status {resp.status}")
                    return url
    except Exception as e:
        logger.error(f"Error cloning image {url}: {e}")
        return url
