import os
import pandas as pd
import json
from google import genai
from dotenv import load_dotenv
import time

# Load environment variables
load_dotenv()

# Configure Gemini API
api_key = os.getenv("GEMINI_API_KEY")

# Load configuration for model and defaults
def load_config():
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except:
        return {"gemini_model": "gemini-2.0-flash", "region": "Global"}

config_data = load_config()
gemini_model = config_data.get("gemini_model", "gemini-2.0-flash")
region = config_data.get("region", "Global")

client = genai.Client(api_key=api_key) if api_key and api_key != "YOUR_API_KEY_HERE" else None

def generate_ai_assets(business_name, rating, address):
    if not client:
        return "GEMINI_API_KEY not set in .env", "GEMINI_API_KEY not set in .env"
    
    model_id = gemini_model

    # 1. Generate Cold Email (3 sentences)
    email_prompt = f"""
    Generate a highly personalized, 3-sentence cold outreach email pitching our marketing and lead generation services to a business named '{business_name}' located at {address}. 
    They have a high rating of {rating} on Google Maps but currently have no website. 
    Keep it professional, concise, and focused on how we can help them scale their online presence.
    """
    
    # 2. Generate Nano Banana 2 Prompt
    # Guidelines: Subject, Environment, Typography, Lighting, Camera
    nano_format = """
    Format: Use bullet points for Subject, Environment, Typography, Lighting, and Camera.
    - Subject: [Description of the retail store or professional setting]
    - Environment: Premium, modern setting suitable for {business_name} in {region}.
    - Typography: Clean, glowing neon sans-serif text reading "{business_name}" and the address "{address}".
    - Lighting: Cinematic lighting.
    - Camera: High-quality professional lens settings.
    """
    
    nano_prompt_task = f"""
    Generate an optimized image generation prompt for 'Nano Banana 2' to create a custom social media ad for '{business_name}'.
    The business has a rating of {rating}.
    Use this exact format:
    {nano_format}
    """

    try:
        # Email Generation
        email_response = client.models.generate_content(model=model_id, contents=email_prompt)
        email_draft = email_response.text.strip()
        email_draft = email_draft.replace("â€™","'")
        
        # Nano Banana Prompt Generation
        nano_response = client.models.generate_content(model=model_id, contents=nano_prompt_task)
        nano_prompt = nano_response.text.strip()
        nano_prompt = nano_prompt.replace("â€™","'")
        
        return email_draft, nano_prompt
    except Exception as e:
        print(f"Error generating AI assets for {business_name}: {e}")
        return "Error generating content", "Error generating content"

def main():
    # Setup working directory to project root
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    input_file = "leads.csv"
    output_file = "enriched_leads.csv"
    
    if not os.path.exists(input_file):
        print(f"Error: {input_file} not found. Run the scraper first.")
        return

    print(f"Reading leads from {input_file}...")
    df = pd.read_csv(input_file)
    
    if df.empty:
        print("leads.csv is empty. Nothing to enrich.")
        return

    email_drafts = []
    nano_prompts = []
    
    if not client:
        print("Warning: GEMINI_API_KEY not set in .env file. AI enrichment labels will be placeholders.")

    print(f"Enriching {len(df)} leads with AI...")
    for index, row in df.iterrows():
        print(f"  Processing: {row['Name']}")
        email, nano = generate_ai_assets(row['Name'], row['Rating'], row['Address'])
        email_drafts.append(email)
        nano_prompts.append(nano)
        # Avoid rate limits
        if api_key and api_key != "YOUR_API_KEY_HERE":
            time.sleep(1)

    df['Email_Draft'] = email_drafts
    df['Nano_Banana_Prompt'] = nano_prompts
    
    # Try to save with retry for PermissionError
    for attempt in range(3):
        try:
            df.to_csv(output_file, index=False)
            print(f"Successfully saved enriched leads to {output_file}")
            break
        except PermissionError:
            print(f"Error: Permission denied when saving to {output_file}.")
            print(f"Please close {output_file} if it is open in another program (like Excel).")
            if attempt < 2:
                print("Retrying in 5 seconds...")
                time.sleep(5)
            else:
                fallback_file = f"enriched_leads_{int(time.time())}.csv"
                df.to_csv(fallback_file, index=False)
                print(f"Could not save to {output_file}. Saved to fallback: {fallback_file}")
        except Exception as e:
            print(f"Error saving results: {e}")
            break

if __name__ == "__main__":
    main()
