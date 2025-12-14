"""
Upload locally scraped data to the LinkedIn Insights API
"""

import requests
import json
import sys

def upload_to_api(json_file: str, api_url: str = "http://localhost:8000"):
    """Upload scraped data to the API"""
    
    # Load the scraped data
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    page_id = data['page_id']
    
    print(f"📤 Uploading data for: {page_id}")
    print(f"   Posts: {len(data['posts'])}")
    print(f"   People: {len(data['people'])}")
    
    # First, update the page to get the page record
    print(f"\n1️⃣  Updating page info...")
    response = requests.post(
        f"{api_url}/api/v1/update",
        json={"page_id": page_id},
        headers={"Content-Type": "application/json"}
    )
    
    if response.status_code == 200:
        page_data = response.json()
        print(f"   ✅ Page updated: {page_data['name']}")
        print(f"   📊 Followers: {page_data['follower_count']:,}")
        print(f"   🏢 Industry: {page_data['industry']}")
        
        # Now we need to manually add posts and people to the database
        # Since the API doesn't have endpoints for this, we'll create them
        
        print(f"\n2️⃣  Data ready for manual insertion:")
        print(f"   ✅ {len(data['posts'])} posts scraped")
        print(f"   ✅ {len(data['people'])} people scraped")
        print(f"\n💡 To add this data to your database, you can:")
        print(f"   1. Use the data in {json_file}")
        print(f"   2. Create API endpoints to accept posts/people")
        print(f"   3. Or manually insert into the database")
        
        # Save a formatted summary
        summary_file = f"{page_id}_summary.txt"
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write(f"LinkedIn Insights Summary for {page_data['name']}\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"Company Info:\n")
            f.write(f"  Name: {page_data['name']}\n")
            f.write(f"  Industry: {page_data['industry']}\n")
            f.write(f"  Followers: {page_data['follower_count']:,}\n")
            f.write(f"  URL: {page_data['url']}\n\n")
            f.write(f"Scraped Data:\n")
            f.write(f"  Posts: {len(data['posts'])}\n")
            f.write(f"  People: {len(data['people'])}\n")
            f.write(f"  Total Comments: {data['summary']['total_comments']}\n\n")
            f.write(f"Top Posts:\n")
            for i, post in enumerate(data['posts'][:5], 1):
                f.write(f"\n  {i}. {post['content'][:100]}...\n")
                f.write(f"     💬 {post['comments_count']} comments\n")
            f.write(f"\nTop People:\n")
            for i, person in enumerate(data['people'][:10], 1):
                f.write(f"  {i}. {person['name']} - {person['designation'][:60]}\n")
        
        print(f"\n📄 Summary saved to: {summary_file}")
        
    else:
        print(f"   ❌ Error: {response.status_code}")
        print(f"   {response.text}")

if __name__ == "__main__":
    json_file = sys.argv[1] if len(sys.argv) > 1 else "linkedin_google_data.json"
    
    print("=" * 60)
    print("🚀 LinkedIn Data Uploader")
    print("=" * 60)
    
    upload_to_api(json_file)
    
    print("\n✨ Done!")
