import asyncio
from playwright.async_api import async_playwright, Page as PlaywrightPage
from typing import Dict, Any, List
import logging
import os
import re
import json

logger = logging.getLogger(__name__)

class LinkedInScraper:
    def __init__(self):
        self.browser = None
        self.context = None

    async def start(self):
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=True)
        
        proxy_url = os.getenv("PROXY_URL")
        proxy_config = {"server": proxy_url} if proxy_url else None
        
        self.context = await self.browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
            proxy=proxy_config
        )
        
        li_at = os.getenv("LI_AT_COOKIE")
        if li_at:
            logger.info("Using LI_AT_COOKIE for authentication")
            await self.context.add_cookies([{
                "name": "li_at",
                "value": li_at,
                "domain": ".linkedin.com",
                "path": "/"
            }])
            await asyncio.sleep(1)

    async def stop(self):
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if hasattr(self, 'playwright'):
            await self.playwright.stop()

    async def scrape_page(self, page_id: str) -> Dict[str, Any]:
        if not self.browser:
            await self.start()
        
        page_url = f"https://www.linkedin.com/company/{page_id}"
        page = await self.context.new_page()
        
        try:
            logger.info(f"Navigating to {page_url}")
            await page.goto(page_url, timeout=40000, wait_until="domcontentloaded")
            await asyncio.sleep(5)
            
        except Exception as e:
            error_msg = str(e)
            if "ERR_TOO_MANY_REDIRECTS" in error_msg or "Timeout" in error_msg:
                logger.warning(f"Falling back to Guest Mode due to: {error_msg}")
                try:
                    await page.close()
                    await self.context.close()
                    self.context = await self.browser.new_context(
                        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
                        viewport={"width": 390, "height": 844}
                    )
                    page = await self.context.new_page()
                    await page.goto(page_url, timeout=40000, wait_until="domcontentloaded")
                    await asyncio.sleep(3)
                except Exception as retry_e:
                    logger.error(f"Guest Mode failed: {retry_e}")
                    raise retry_e
            else:
                raise e

        try:
            data = {
                "linkedin_id": page_id,
                "url": page_url,
                "name": page_id.replace('-', ' ').title(),
                "description": "",
                "follower_count": 0,
                "head_count": 0,
                "industry": "Unknown",
                "website": "",
                "specialities": [],
                "profile_picture_url": ""
            }

            # Extract from JSON-LD
            try:
                scripts = await page.query_selector_all('script[type="application/ld+json"]')
                for script in scripts:
                    content = await script.inner_text()
                    try:
                        json_ld = json.loads(content)
                        items = json_ld.get("@graph", [json_ld])
                        for item in items:
                            if item.get("@type") == "Organization":
                                data["name"] = item.get("name", data["name"])
                                data["description"] = item.get("description", data["description"])
                                data["website"] = item.get("url", data["website"])
                                logo = item.get("logo")
                                if isinstance(logo, dict):
                                    data["profile_picture_url"] = logo.get("contentUrl", "")
                                elif isinstance(logo, str):
                                    data["profile_picture_url"] = logo
                    except:
                        continue
            except:
                pass

            # Extract followers and industry from page text
            try:
                page_text = await page.inner_text('body')
                
                # Followers
                follower_patterns = [
                    r'([\d,]+(?:\.\d+)?)\s*[MK]?\s*followers',
                    r'([\d,]+)\s*followers'
                ]
                for pattern in follower_patterns:
                    match = re.search(pattern, page_text, re.IGNORECASE)
                    if match:
                        num_str = match.group(1).replace(',', '')
                        if 'M' in match.group(0):
                            data["follower_count"] = int(float(num_str) * 1000000)
                        elif 'K' in match.group(0):
                            data["follower_count"] = int(float(num_str) * 1000)
                        else:
                            data["follower_count"] = int(float(num_str))
                        break
                
                # Industry - look for common patterns
                industry_match = re.search(r'(Technology|Software|Internet|Finance|Healthcare|Education|Manufacturing|Retail|Consulting|Media|Entertainment|Real Estate|Telecommunications|Transportation|Energy|Construction|Agriculture|Hospitality|Insurance|Legal|Marketing|Advertising|Pharmaceuticals|Biotechnology|Automotive|Aerospace|Defense|Government|Non-profit|E-commerce|Gaming|Fashion|Food|Beverage|Sports|Travel|Logistics|Security|Human Resources|Customer Service|Sales|Operations|Research|Design|Engineering|Architecture|Publishing|Broadcasting|Music|Film|Television|Radio|Journalism|Public Relations|Event Planning|Catering|Cleaning|Maintenance|Repair|Installation|Delivery|Courier|Postal|Warehousing|Distribution|Supply Chain|Procurement|Quality Assurance|Testing|Training|Development|Analytics|Data Science|Artificial Intelligence|Machine Learning|Cloud Computing|Cybersecurity|Networking|Database|Mobile|Web|Desktop|Embedded|IoT|Blockchain|Cryptocurrency|Virtual Reality|Augmented Reality|Mixed Reality|3D Printing|Robotics|Drones|Autonomous Vehicles|Electric Vehicles|Renewable Energy|Sustainability|Environmental|Social Impact|Community|Charity|Fundraising|Volunteering|Advocacy|Policy|Regulation|Compliance|Audit|Tax|Accounting|Bookkeeping|Payroll|Benefits|Compensation|Recruitment|Staffing|Talent Acquisition|Onboarding|Performance Management|Learning|Career Development|Succession Planning|Organizational Development|Change Management|Project Management|Program Management|Portfolio Management|Agile|Scrum|Kanban|Lean|Six Sigma|ITIL|PMP|PRINCE2|SAFe|DevOps|SRE|Platform Engineering|Infrastructure|Cloud|On-Premise|Hybrid|Multi-Cloud|Containerization|Orchestration|Microservices|Serverless|API|Integration|Middleware|ETL|Data Warehouse|Data Lake|Business Intelligence|Reporting|Dashboards|Visualization|Predictive Analytics|Prescriptive Analytics|Descriptive Analytics|Diagnostic Analytics)[^.]*', page_text, re.IGNORECASE)
                if industry_match:
                    data["industry"] = industry_match.group(1)
            except:
                pass

            # Scrape posts - Navigate to Posts tab directly (works better than homepage)
            posts = await self._scrape_posts_from_tab(page_id)
            
            # Scrape people - Navigate to People tab
            people = await self._scrape_people_from_tab(page_id)

            await page.close()

            return {
                "page": data,
                "posts": posts,
                "people": people
            }

        except Exception as e:
            logger.error(f"Scraping failed: {e}")
            try:
                await page.close()
            except:
                pass
            raise e

    async def _scrape_posts_from_tab(self, page_id: str) -> List[Dict[str, Any]]:
        """Navigate to /posts/ tab to scrape posts - this works even without full auth"""
        posts = []
        page = None
        try:
            posts_url = f"https://www.linkedin.com/company/{page_id}/posts/"
            logger.info(f"Navigating to posts tab: {posts_url}")
            
            page = await self.context.new_page()
            
            try:
                await page.goto(posts_url, timeout=30000, wait_until="domcontentloaded")
                await asyncio.sleep(4)
                
                # Debug: Save screenshot
                try:
                    await page.screenshot(path="debug_posts_tab.png")
                    logger.info("Saved debug_posts_tab.png")
                except:
                    pass
                    
            except Exception as nav_error:
                logger.warning(f"Failed to navigate to posts tab: {nav_error}")
                return posts
            
            # Scroll to load posts
            for i in range(4):
                await page.evaluate(f"window.scrollBy(0, {600 * (i + 1)})")
                await asyncio.sleep(1.5)
            
            # Wait for content
            try:
                await page.wait_for_selector('.scaffold-finite-scroll__content, .feed-shared-update-v2', timeout=8000)
            except:
                pass
            
            # Multiple selector strategies for posts
            post_selectors = [
                '.scaffold-finite-scroll__content > div',
                '.feed-shared-update-v2',
                'li.profile-creator-shared-feed-update__container',
                '[data-urn*="activity"]',
                'article',
                '.occludable-update'
            ]
            
            post_elements = []
            for selector in post_selectors:
                elements = await page.query_selector_all(selector)
                if elements and len(elements) > 0:
                    post_elements = elements
                    logger.info(f"Found {len(elements)} post elements using: {selector}")
                    break
            
            for el in post_elements[:20]:
                try:
                    # Extract text content with multiple fallbacks
                    content = ""
                    text_selectors = [
                        '.feed-shared-update-v2__description',
                        '.feed-shared-text',
                        '.update-components-text',
                        '.break-words',
                        '[dir="ltr"]',
                        '.feed-shared-inline-show-more-text',
                        '.attributed-text-segment-list__content'
                    ]
                    
                    for selector in text_selectors:
                        text_el = await el.query_selector(selector)
                        if text_el:
                            temp_content = await text_el.inner_text()
                            if temp_content and len(temp_content.strip()) > 15:
                                content = temp_content.strip()
                                break
                    
                    # If still no content, try getting all text from the element
                    if not content:
                        all_text = await el.inner_text()
                        # Filter out navigation text
                        if all_text and len(all_text) > 50 and 'Sign in' not in all_text[:100]:
                            lines = [l.strip() for l in all_text.split('\n') if len(l.strip()) > 20]
                            if lines:
                                content = lines[0]
                    
                    if not content or len(content) < 15:
                        continue
                    
                    # Clean content
                    content = content.replace("...see more", "").replace("…see more", "")
                    content = content.replace("see more", "").strip()
                    
                    # Extract engagement metrics
                    likes_count = 0
                    comments_count = 0
                    
                    # Get all text for pattern matching
                    element_text = await el.inner_text()
                    
                    # Likes - multiple patterns
                    likes_patterns = [
                        r'(\d+(?:,\d+)*)\s*(?:reactions?|likes?)',
                        r'(\d+(?:,\d+)*)\s*people reacted',
                        r'(\d+).*?reactions?'
                    ]
                    for pattern in likes_patterns:
                        match = re.search(pattern, element_text, re.IGNORECASE)
                        if match:
                            likes_count = int(match.group(1).replace(',', ''))
                            break
                    
                    # Comments - multiple patterns  
                    comments_patterns = [
                        r'(\d+(?:,\d+)*)\s*comments?',
                        r'(\d+)\s*comment',
                    ]
                    for pattern in comments_patterns:
                        match = re.search(pattern, element_text, re.IGNORECASE)
                        if match:
                            comments_count = int(match.group(1).replace(',', ''))
                            break
                    
                    # Post URL
                    post_url = ""
                    link_selectors = [
                        'a[href*="activity:"]',
                        'a[href*="/posts/"]',
                        'a.app-aware-link[href*="feed"]',
                        '.feed-shared-actor__meta a',
                        'a[href*="update"]'
                    ]
                    
                    for selector in link_selectors:
                        link_el = await el.query_selector(selector)
                        if link_el:
                            href = await link_el.get_attribute('href')
                            if href and ('activity' in href or 'posts' in href or 'update' in href):
                                post_url = href if href.startswith('http') else f"https://www.linkedin.com{href}"
                                post_url = post_url.split('?')[0]
                                break
                    
                    # Only add if we have meaningful content
                    if len(content) > 20:
                        posts.append({
                            "content": content[:500],  # Limit content length
                            "likes_count": likes_count,
                            "comments_count": comments_count,
                            "post_url": post_url,
                            "published_date": "",
                            "comments": []
                        })
                        
                except Exception as ex:
                    logger.debug(f"Error parsing post: {ex}")
                    continue
            
            logger.info(f"Successfully scraped {len(posts)} posts from posts tab")
            
            # Fallback: If no posts found, try extracting from HTML source
            if len(posts) == 0:
                logger.info("No posts found with selectors, trying HTML source extraction...")
                try:
                    html_content = await page.content()
                    # Look for post-like content in the HTML
                    post_pattern = r'<span[^>]*dir="ltr"[^>]*>([^<]{50,500})</span>'
                    matches = re.findall(post_pattern, html_content)
                    for match in matches[:10]:
                        if len(match.strip()) > 30 and 'Sign in' not in match:
                            posts.append({
                                "content": match.strip()[:500],
                                "likes_count": 0,
                                "comments_count": 0,
                                "post_url": "",
                                "published_date": "",
                                "comments": []
                            })
                    logger.info(f"Extracted {len(posts)} posts from HTML source")
                except Exception as html_ex:
                    logger.error(f"HTML extraction failed: {html_ex}")
            
        except Exception as e:
            logger.error(f"Error in _scrape_posts_from_tab: {e}")
        finally:
            if page:
                try:
                    await page.close()
                except:
                    pass
        
        return posts

    async def _scrape_people_from_tab(self, page_id: str) -> List[Dict[str, Any]]:
        """Navigate to /people/ tab to scrape employees"""
        people = []
        page = None
        try:
            people_url = f"https://www.linkedin.com/company/{page_id}/people/"
            logger.info(f"Navigating to people tab: {people_url}")
            
            page = await self.context.new_page()
            
            try:
                await page.goto(people_url, timeout=30000, wait_until="domcontentloaded")
                await asyncio.sleep(4)
            except:
                logger.warning("Failed to navigate to people tab")
                return people
            
            # Scroll to load more people
            for i in range(3):
                await page.evaluate(f"window.scrollBy(0, {500 * (i + 1)})")
                await asyncio.sleep(1)
            
            # Wait for people cards
            try:
                await page.wait_for_selector('.org-people-profile-card, .artdeco-entity-lockup, .scaffold-finite-scroll__content', timeout=5000)
            except:
                pass
            
            # Multiple selector strategies
            people_selectors = [
                '.org-people-profile-card',
                '.artdeco-entity-lockup',
                '.scaffold-finite-scroll__content > div',
                '[data-test-id*="people"]'
            ]
            
            people_elements = []
            for selector in people_selectors:
                elements = await page.query_selector_all(selector)
                if elements and len(elements) > 0:
                    people_elements = elements
                    logger.info(f"Found {len(elements)} people using: {selector}")
                    break
            
            for card in people_elements[:15]:
                try:
                    # Name
                    name = ""
                    name_selectors = [
                        '.artdeco-entity-lockup__title',
                        '.org-people-profile-card__profile-title',
                        '.t-16',
                        '.t-bold'
                    ]
                    for selector in name_selectors:
                        name_el = await card.query_selector(selector)
                        if name_el:
                            name = (await name_el.inner_text()).strip()
                            if name and len(name) > 2:
                                break
                    
                    # Title/Position
                    title = ""
                    title_selectors = [
                        '.artdeco-entity-lockup__subtitle',
                        '.org-people-profile-card__profile-position',
                        '.t-14',
                        '.t-normal'
                    ]
                    for selector in title_selectors:
                        title_el = await card.query_selector(selector)
                        if title_el:
                            title = (await title_el.inner_text()).strip()
                            if title and len(title) > 2:
                                break
                    
                    # Profile URL
                    profile_url = ""
                    link_el = await card.query_selector('a[href*="/in/"]')
                    if link_el:
                        href = await link_el.get_attribute('href')
                        if href:
                            profile_url = href if href.startswith('http') else f"https://www.linkedin.com{href}"
                            profile_url = profile_url.split('?')[0]
                    
                    if name and len(name) > 2:
                        people.append({
                            "name": name,
                            "designation": title,
                            "profile_url": profile_url
                        })
                        
                except Exception as ex:
                    logger.debug(f"Error parsing person: {ex}")
                    continue
            
            logger.info(f"Successfully scraped {len(people)} people from people tab")
            
        except Exception as e:
            logger.error(f"Error in _scrape_people_from_tab: {e}")
        finally:
            if page:
                try:
                    await page.close()
                except:
                    pass
        
        return people

    async def _scrape_posts(self, page: PlaywrightPage) -> List[Dict[str, Any]]:
        posts = []
        try:
            # Scroll multiple times to trigger lazy loading
            for i in range(3):
                await page.evaluate(f"window.scrollBy(0, {800 * (i + 1)})")
                await asyncio.sleep(1.5)
            
            # Wait for posts to potentially load
            try:
                await page.wait_for_selector('.feed-shared-update-v2, .occludable-update, article', timeout=5000)
            except:
                pass
            
            # Try multiple selector strategies
            post_selectors = [
                '.feed-shared-update-v2',
                'li.feed-shared-update-v2',
                'div.feed-shared-update-v2',
                '.occludable-update',
                'article.feed-shared-update-v2',
                '[data-urn*="activity"]'
            ]
            
            post_elements = []
            for selector in post_selectors:
                elements = await page.query_selector_all(selector)
                if elements:
                    post_elements = elements
                    logger.info(f"Found {len(elements)} posts using selector: {selector}")
                    break
            
            for el in post_elements[:15]:
                try:
                    # Try multiple text content selectors
                    text_selectors = [
                        '.feed-shared-update-v2__description-wrapper',
                        '.update-components-text',
                        '.feed-shared-text',
                        '.break-words',
                        '[dir="ltr"]',
                        '.feed-shared-inline-show-more-text'
                    ]
                    
                    content = ""
                    for selector in text_selectors:
                        text_el = await el.query_selector(selector)
                        if text_el:
                            content = (await text_el.inner_text()).strip()
                            if content and len(content) > 10:
                                break
                    
                    if not content or len(content) < 10:
                        continue
                    
                    content = content.replace("...see more", "").replace("…see more", "").strip()
                    
                    # Likes
                    likes_count = 0
                    likes_selectors = [
                        '.social-details-social-counts__reactions-count',
                        'button[aria-label*="reaction"]',
                        '.social-details-social-counts__count-value',
                        '[data-test-id="social-actions__reaction-count"]'
                    ]
                    for selector in likes_selectors:
                        likes_el = await el.query_selector(selector)
                        if likes_el:
                            likes_text = await likes_el.inner_text()
                            match = re.search(r'([\d,]+)', likes_text)
                            if match:
                                likes_count = int(match.group(1).replace(',', ''))
                                break
                    
                    # Comments
                    comments_count = 0
                    comments_selectors = [
                        '.social-details-social-counts__comments',
                        'button[aria-label*="comment"]',
                        '[data-test-id="social-actions__comment-count"]'
                    ]
                    for selector in comments_selectors:
                        comments_el = await el.query_selector(selector)
                        if comments_el:
                            comments_text = await comments_el.inner_text()
                            match = re.search(r'([\d,]+)', comments_text)
                            if match:
                                comments_count = int(match.group(1).replace(',', ''))
                                break
                    
                    # Post URL
                    post_url = ""
                    link_selectors = [
                        'a.app-aware-link[href*="activity"]',
                        'a.app-aware-link[href*="/posts/"]',
                        'a[href*="feed/update"]',
                        'a[href*="activity:"]',
                        '.feed-shared-actor__meta a'
                    ]
                    for selector in link_selectors:
                        link_el = await el.query_selector(selector)
                        if link_el:
                            post_url = await link_el.get_attribute('href')
                            if post_url:
                                if not post_url.startswith('http'):
                                    post_url = f"https://www.linkedin.com{post_url}"
                                post_url = post_url.split('?')[0]
                                break
                    
                    posts.append({
                        "content": content,
                        "likes_count": likes_count,
                        "comments_count": comments_count,
                        "post_url": post_url,
                        "published_date": "",
                        "comments": []
                    })
                except Exception as ex:
                    logger.debug(f"Error parsing post element: {ex}")
                    continue
        except Exception as e:
            logger.error(f"Error scraping posts: {e}")
        
        logger.info(f"Successfully scraped {len(posts)} posts")
        return posts

