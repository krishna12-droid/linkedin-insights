"""
One-Click LinkedIn Scraper
Scrapes a LinkedIn company page and uploads to API automatically
"""

import subprocess
import sys
import os

def run_complete_workflow(page_id: str):
    """Run the complete scraping and upload workflow"""
    
    print("=" * 70)
    print("🚀 LinkedIn Insights - One-Click Scraper")
    print("=" * 70)
    print(f"\n📍 Target: {page_id}")
    print("\nThis will:")
    print("  1. Scrape posts and people using your local browser")
    print("  2. Upload all data to the API")
    print("  3. Generate a complete summary")
    print("\n⏱️  Estimated time: 2-3 minutes")
    print("\n" + "=" * 70)
    
    input("\n Press ENTER to start...")
    
    # Step 1: Run local scraper
    print("\n\n1️⃣  SCRAPING DATA (Browser will open)...")
    print("-" * 70)
    
    try:
        result = subprocess.run(
            ["python", "local_scraper.py", page_id],
            check=True,
            capture_output=False
        )
        print("\n✅ Scraping complete!")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Scraping failed: {e}")
        return False
    
    # Step 2: Upload to API
    print("\n\n2️⃣  UPLOADING TO API...")
    print("-" * 70)
    
    json_file = f"linkedin_{page_id}_data.json"
    
    if not os.path.exists(json_file):
        print(f"❌ Data file not found: {json_file}")
        return False
    
    try:
        result = subprocess.run(
            ["python", "upload_complete.py", json_file],
            check=True,
            capture_output=False
        )
        print("\n✅ Upload complete!")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Upload failed: {e}")
        return False
    
    # Step 3: Show summary
    print("\n\n3️⃣  SUMMARY")
    print("=" * 70)
    
    summary_file = f"{page_id}_complete_summary.txt"
    if os.path.exists(summary_file):
        with open(summary_file, 'r', encoding='utf-8') as f:
            print(f.read())
    
    print("\n" + "=" * 70)
    print("✨ ALL DONE!")
    print("=" * 70)
    print(f"\n📁 Files created:")
    print(f"   • {json_file} - Raw scraped data")
    print(f"   • {summary_file} - Human-readable summary")
    print(f"\n🌐 View online:")
    print(f"   • API: http://localhost:8000/api/v1/page/{page_id}")
    print(f"   • Swagger: http://localhost:8000/docs/elements")
    print("\n")
    
    return True

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scrape_and_upload.py <page_id>")
        print("Example: python scrape_and_upload.py google")
        sys.exit(1)
    
    page_id = sys.argv[1]
    success = run_complete_workflow(page_id)
    
    sys.exit(0 if success else 1)
