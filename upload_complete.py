"""
Complete workflow: Upload locally scraped data to the LinkedIn Insights API
"""

import requests
import json
import sys

def upload_complete_data(json_file: str, api_url: str = "http://localhost:8000"):
    """Upload scraped data including posts and people to the API"""
    
    # Load the scraped data
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    page_id = data['page_id']
    
    print("=" * 70)
    print("🚀 LinkedIn Complete Data Uploader")
    print("=" * 70)
    print(f"\n📦 Data to upload:")
    print(f"   Page ID: {page_id}")
    print(f"   Posts: {len(data['posts'])}")
    print(f"   People: {len(data['people'])}")
    print(f"   Total Comments: {data['summary']['total_comments']}")
    
    # Step 1: Update/Create the page
    print(f"\n1️⃣  Creating/Updating page info...")
    try:
        response = requests.post(
            f"{api_url}/api/v1/update",
            json={"page_id": page_id},
            headers={"Content-Type": "application/json"},
            timeout=120
        )
        
        if response.status_code == 200:
            page_data = response.json()
            print(f"   ✅ Page updated: {page_data['name']}")
            print(f"   📊 Followers: {page_data['follower_count']:,}")
            print(f"   🏢 Industry: {page_data['industry']}")
        else:
            print(f"   ⚠️  Warning: {response.status_code} - {response.text[:200]}")
            print(f"   Continuing with posts/people upload...")
    except Exception as e:
        print(f"   ⚠️  Error updating page: {e}")
        print(f"   Continuing with posts/people upload...")
    
    # Step 2: Upload posts
    if data['posts']:
        print(f"\n2️⃣  Uploading {len(data['posts'])} posts...")
        try:
            # Convert posts to the format expected by API
            posts_payload = []
            for post in data['posts']:
                posts_payload.append({
                    "content": post['content'],
                    "likes_count": post['likes_count'],
                    "comments_count": post['comments_count'],
                    "post_url": post.get('post_url', ''),
                    "published_date": post.get('published_date', '')
                })
            
            response = requests.post(
                f"{api_url}/api/v1/page/{page_id}/posts/bulk",
                json=posts_payload,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"   ✅ {result['message']}")
            else:
                print(f"   ❌ Error: {response.status_code}")
                print(f"   {response.text[:500]}")
        except Exception as e:
            print(f"   ❌ Error uploading posts: {e}")
    else:
        print(f"\n2️⃣  No posts to upload")
    
    # Step 3: Upload people
    if data['people']:
        print(f"\n3️⃣  Uploading {len(data['people'])} people...")
        try:
            # Convert people to the format expected by API
            people_payload = []
            for person in data['people']:
                if person['name'] and len(person['name'].strip()) > 2:  # Skip empty names
                    people_payload.append({
                        "name": person['name'],
                        "designation": person.get('designation', ''),
                        "profile_url": person.get('profile_url', '')
                    })
            
            response = requests.post(
                f"{api_url}/api/v1/page/{page_id}/people/bulk",
                json=people_payload,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"   ✅ {result['message']}")
            else:
                print(f"   ❌ Error: {response.status_code}")
                print(f"   {response.text[:500]}")
        except Exception as e:
            print(f"   ❌ Error uploading people: {e}")
    else:
        print(f"\n3️⃣  No people to upload")
    
    # Step 4: Verify the data
    print(f"\n4️⃣  Verifying uploaded data...")
    try:
        response = requests.get(
            f"{api_url}/api/v1/page/{page_id}",
            timeout=30
        )
        
        if response.status_code == 200:
            final_data = response.json()
            print(f"   ✅ Verification successful!")
            print(f"   📄 Posts in DB: {len(final_data.get('posts', []))}")
            print(f"   👥 People in DB: {len(final_data.get('people', []))}")
            
            # Save final summary
            summary_file = f"{page_id}_complete_summary.txt"
            with open(summary_file, 'w', encoding='utf-8') as f:
                f.write(f"LinkedIn Insights - Complete Summary for {final_data['name']}\n")
                f.write("=" * 70 + "\n\n")
                f.write(f"Company Information:\n")
                f.write(f"  Name: {final_data['name']}\n")
                f.write(f"  Industry: {final_data['industry']}\n")
                f.write(f"  Followers: {final_data['follower_count']:,}\n")
                f.write(f"  URL: {final_data['url']}\n\n")
                f.write(f"Database Status:\n")
                f.write(f"  Posts: {len(final_data.get('posts', []))}\n")
                f.write(f"  People: {len(final_data.get('people', []))}\n\n")
                
                if final_data.get('posts'):
                    f.write(f"Recent Posts:\n")
                    for i, post in enumerate(final_data['posts'][:5], 1):
                        f.write(f"\n  {i}. {post['content'][:150]}...\n")
                        f.write(f"     👍 {post['likes_count']} likes | 💬 {post['comments_count']} comments\n")
                        if post.get('post_url'):
                            f.write(f"     🔗 {post['post_url']}\n")
                
                if final_data.get('people'):
                    f.write(f"\nTeam Members:\n")
                    for i, person in enumerate(final_data['people'][:15], 1):
                        f.write(f"  {i}. {person['name']}")
                        if person.get('designation'):
                            f.write(f" - {person['designation'][:80]}")
                        f.write("\n")
                        if person.get('profile_url'):
                            f.write(f"     🔗 {person['profile_url']}\n")
            
            print(f"\n📄 Complete summary saved to: {summary_file}")
        else:
            print(f"   ⚠️  Could not verify: {response.status_code}")
    except Exception as e:
        print(f"   ⚠️  Verification error: {e}")
    
    print("\n" + "=" * 70)
    print("✨ Upload Complete!")
    print("=" * 70)
    print(f"\n🌐 View your data at: http://localhost:8000/docs/elements")
    print(f"📊 API endpoint: GET http://localhost:8000/api/v1/page/{page_id}")

if __name__ == "__main__":
    json_file = sys.argv[1] if len(sys.argv) > 1 else "linkedin_google_data.json"
    
    upload_complete_data(json_file)
