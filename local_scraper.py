"""
Local LinkedIn Scraper - Runs on Windows using your actual Chrome browser
This bypasses anti-bot detection by using your real browser session
"""

import asyncio
from playwright.async_api import async_playwright
import json
import sys

async def scrape_linkedin_local(page_id: str):
    """Scrape LinkedIn using local Chrome with existing session"""
    
    async with async_playwright() as p:
        # Connect to your existing Chrome browser (not headless)
        # This uses YOUR actual browser session with YOUR cookies
        browser = await p.chromium.launch(
            headless=False,  # Use visible browser
            channel="chrome",  # Use your installed Chrome
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage'
            ]
        )
        
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080}
        )
        
        # Add your cookie
        li_at_cookie = "AQEDAVYQPTABAGm8AAABlblT--kAAAGbHd5itE4AgWPaIqJUI9mu-3sRZJeWc-hjv3yv97vRB13506MjsFcvBUMUiRnJnzSA9VQA7kA3XgL6HLWRP6ocAn7guc51Y0CwRKBAJfQo_FBwsS_EewJu5joh"
        
        await context.add_cookies([{
            "name": "li_at",
            "value": li_at_cookie,
            "domain": ".linkedin.com",
            "path": "/"
        }])
        
        page = await context.new_page()
        
        print(f"🔍 Scraping LinkedIn page: {page_id}")
        
        # Navigate to posts tab
        posts_url = f"https://www.linkedin.com/company/{page_id}/posts/"
        print(f"📄 Navigating to: {posts_url}")
        
        await page.goto(posts_url, wait_until="networkidle", timeout=60000)
        await asyncio.sleep(5)
        
        # Scroll to load posts
        print("📜 Scrolling to load posts...")
        for i in range(5):
            await page.evaluate(f"window.scrollBy(0, {800})")
            await asyncio.sleep(2)
        
        # Extract posts
        posts = []
        print("🎯 Extracting posts...")
        
        post_elements = await page.query_selector_all('.feed-shared-update-v2, li.profile-creator-shared-feed-update__container')
        print(f"Found {len(post_elements)} post elements")
        
        for idx, el in enumerate(post_elements[:15], 1):
            try:
                # Get text content
                text_el = await el.query_selector('.feed-shared-update-v2__description, .feed-shared-text, .break-words')
                content = await text_el.inner_text() if text_el else ""
                
                if not content or len(content) < 20:
                    continue
                
                content = content.replace("...see more", "").replace("…see more", "").strip()
                
                # Get engagement
                element_text = await el.inner_text()
                
                import re
                likes_match = re.search(r'(\d+(?:,\d+)*)\s*(?:reactions?|likes?)', element_text, re.IGNORECASE)
                likes_count = int(likes_match.group(1).replace(',', '')) if likes_match else 0
                
                comments_match = re.search(r'(\d+(?:,\d+)*)\s*comments?', element_text, re.IGNORECASE)
                comments_count = int(comments_match.group(1).replace(',', '')) if comments_match else 0
                
                # Get post URL
                link_el = await el.query_selector('a[href*="activity:"], a[href*="/posts/"]')
                post_url = ""
                if link_el:
                    href = await link_el.get_attribute('href')
                    if href:
                        post_url = href if href.startswith('http') else f"https://www.linkedin.com{href}"
                        post_url = post_url.split('?')[0]
                
                posts.append({
                    "content": content[:500],
                    "likes_count": likes_count,
                    "comments_count": comments_count,
                    "post_url": post_url
                })
                
                print(f"  ✅ Post {idx}: {likes_count} likes, {comments_count} comments")
                
            except Exception as ex:
                print(f"  ⚠️  Error parsing post {idx}: {ex}")
                continue
        
        # Navigate to people tab
        people = []
        people_url = f"https://www.linkedin.com/company/{page_id}/people/"
        print(f"\n👥 Navigating to: {people_url}")
        
        await page.goto(people_url, wait_until="networkidle", timeout=60000)
        await asyncio.sleep(5)
        
        # Scroll to load people
        print("📜 Scrolling to load people...")
        for i in range(3):
            await page.evaluate(f"window.scrollBy(0, {600})")
            await asyncio.sleep(2)
        
        print("🎯 Extracting people...")
        people_elements = await page.query_selector_all('.org-people-profile-card, .artdeco-entity-lockup')
        print(f"Found {len(people_elements)} people elements")
        
        for idx, card in enumerate(people_elements[:15], 1):
            try:
                name_el = await card.query_selector('.artdeco-entity-lockup__title, .org-people-profile-card__profile-title, .t-16')
                name = await name_el.inner_text() if name_el else ""
                
                title_el = await card.query_selector('.artdeco-entity-lockup__subtitle, .org-people-profile-card__profile-position, .t-14')
                title = await title_el.inner_text() if title_el else ""
                
                link_el = await card.query_selector('a[href*="/in/"]')
                profile_url = ""
                if link_el:
                    href = await link_el.get_attribute('href')
                    if href:
                        profile_url = href if href.startswith('http') else f"https://www.linkedin.com{href}"
                        profile_url = profile_url.split('?')[0]
                
                if name and len(name.strip()) > 2:
                    people.append({
                        "name": name.strip(),
                        "designation": title.strip(),
                        "profile_url": profile_url
                    })
                    print(f"  ✅ Person {idx}: {name.strip()} - {title.strip()}")
                    
            except Exception as ex:
                print(f"  ⚠️  Error parsing person {idx}: {ex}")
                continue
        
        await browser.close()
        
        # Return results
        result = {
            "page_id": page_id,
            "posts": posts,
            "people": people,
            "summary": {
                "total_posts": len(posts),
                "total_people": len(people),
                "total_likes": sum(p['likes_count'] for p in posts),
                "total_comments": sum(p['comments_count'] for p in posts)
            }
        }
        
        return result

if __name__ == "__main__":
    page_id = sys.argv[1] if len(sys.argv) > 1 else "google"
    
    print("=" * 60)
    print("🚀 LinkedIn Local Scraper")
    print("=" * 60)
    
    result = asyncio.run(scrape_linkedin_local(page_id))
    
    print("\n" + "=" * 60)
    print("📊 RESULTS")
    print("=" * 60)
    print(f"✅ Posts scraped: {result['summary']['total_posts']}")
    print(f"✅ People scraped: {result['summary']['total_people']}")
    print(f"💬 Total engagement: {result['summary']['total_likes']} likes, {result['summary']['total_comments']} comments")
    
    # Save to file
    output_file = f"linkedin_{page_id}_data.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Data saved to: {output_file}")
    print("\n✨ Done!")
