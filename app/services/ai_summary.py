import os
import requests
import asyncio 
import logging

logger = logging.getLogger(__name__)

# User provided or default token
HF_API_TOKEN = os.getenv("HF_API_TOKEN")
HF_API_URL = "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.2"

async def generate_summary(page_data: dict):
    """
    Generates a summary. Tries HF API first, falls back to local templated summary on failure.
    """
    prompt = f"""[INST] You are a professional business analyst. Analyze the following LinkedIn Page details and write a concise 3-sentence professional summary.
    
    Company: {page_data.get('name')}
    Description: {page_data.get('description')}
    Industry: {page_data.get('industry')}
    Followers: {page_data.get('follower_count')}
    [/INST]
    """

    if HF_API_TOKEN:
        try:
            headers = {"Authorization": f"Bearer {HF_API_TOKEN}"}
            payload = {"inputs": prompt, "parameters": {"max_new_tokens": 200, "return_full_text": False}}
            
            response = await asyncio.to_thread(requests.post, HF_API_URL, headers=headers, json=payload, timeout=5)
            
            if response.status_code == 200:
                result = response.json()
                if isinstance(result, list) and len(result) > 0:
                    return result[0].get("generated_text", "").strip()
            else:
                logger.warning(f"HF API returned {response.status_code}, falling back to local summary.")
        except Exception as e:
            logger.warning(f"AI API failed ({e}), falling back to local summary.")

    # FALLBACK: Robust local templating
    name = page_data.get('name', 'The company')
    industry = page_data.get('industry') or "its sector"
    followers = page_data.get('follower_count', 0)
    desc = page_data.get('description', '')[:100] + "..." if page_data.get('description') else "innovative solutions."
    
    scale = "niche"
    if followers > 100000: scale = "globally recognized"
    elif followers > 10000: scale = "well-established"
    elif followers > 1000: scale = "growing"
    
    return (
        f"Generated Summary (Offline Mode): {name} is a {scale} player in the {industry} industry. "
        f"With a dedicated following of {followers:,} users, they focus on providing {desc} "
        "Their digital presence reflects a commitment to professional engagement and market leadership."
    )
