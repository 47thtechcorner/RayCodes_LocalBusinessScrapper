import asyncio
import pandas as pd
from playwright.async_api import async_playwright
import re
import json
import os

async def scrape_google_maps(query, limit=20):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        print(f"Searching for: {query}")
        await page.goto(f"https://www.google.com/maps/search/{query.replace(' ', '+')}")
        
        # DEBUG: Take a screenshot and save HTML
        await asyncio.sleep(5)
        await page.screenshot(path="debug_maps.png")
        with open("debug_maps.html", "w", encoding="utf-8") as f:
            f.write(await page.content())
        print("Debug assets saved: debug_maps.png, debug_maps.html")
        
        # Wait for results to load
        try:
            await page.wait_for_selector('div[role="feed"]', timeout=10000)
        except:
            print("Timeout waiting for feed. Trying to find results anyway.")

        results = []
        visited = set()

        while len(results) < limit:
            # Scroll the results pane
            feed = page.locator('div[role="feed"]')
            if await feed.count() > 0:
                await feed.evaluate('element => element.scrollBy(0, 1000)')
                await asyncio.sleep(2)
            else:
                await page.mouse.wheel(0, 1000)
                await asyncio.sleep(2)

            # Find all business card containers
            cards = page.locator('a.hfpxzc')
            count = await cards.count()
            print(f"Found {count} business cards so far...")

            for i in range(count):
                if len(results) >= limit:
                    break
                
                card = cards.nth(i)
                # Try to get the name to use as a unique ID
                aria_label = await card.get_attribute("aria-label")
                if not aria_label or aria_label in visited:
                    continue
                
                visited.add(aria_label) 
                
                # Get details from the card or click it for more info
                try:
                    # Basic extraction from the card
                    name = aria_label
                    
                    # Click to get sidebar details for website/phone/email
                    await card.click()
                    await asyncio.sleep(3) # Wait for sidebar
                    
                    # EXTRACT FROM CARD/BODY (More stable than sidebar in limited view)
                    # Rating extraction: span.MW4etd
                    rating_el = page.locator('span.MW4etd').first
                    rating_text = await rating_el.inner_text() if await rating_el.count() > 0 else "0"
                    rating = float(rating_text) if rating_text.replace('.','',1).isdigit() else 0.0
                    
                    # Reviews extraction: span.UY7F9
                    reviews_el = page.locator('span.UY7F9').first
                    reviews_text = await reviews_el.inner_text() if await reviews_el.count() > 0 else "0"
                    reviews = int(re.sub(r'[(), reviews]', '', reviews_text)) if any(c.isdigit() for c in reviews_text) else 0

                    # Sidebar extraction for other details (if sidebar appeared)
                    # Use simpler selectors
                    website_el = page.locator('a[data-item-id="authority"]')
                    has_website = await website_el.count() > 0
                    website_url = await website_el.get_attribute("href") if has_website else None
                    
                    phone_el = page.locator('button[data-item-id^="phone:tel:"]')
                    phone = await phone_el.get_attribute("data-item-id") if await phone_el.count() > 0 else None
                    if phone: phone = phone.replace("phone:tel:", "")
                    
                    address_el = page.locator('button[data-item-id^="address"]')
                    address = await address_el.inner_text() if await address_el.count() > 0 else None
                    
                    results.append({
                        "Name": name,
                        "Rating": rating,
                        "Reviews": reviews,
                        "Has Website": has_website,
                        "Website": website_url,
                        "Phone": phone,
                        "Address": address.replace('\n', ' ').strip() if address else None
                    })
                    print(f"Scraped: {name} | Website: {has_website} | Rating: {rating} | Reviews: {reviews}")
                    
                except Exception as e:
                    print(f"Error scraping {aria_label}: {e}")
            
            # Scroll again to load more
            await feed.evaluate('element => element.scrollBy(0, 2000)')
            await asyncio.sleep(3)
            
            if count == len(visited) and count > 10:
                print("No more new results found.")
                break

        await browser.close()
        return results

async def enrich_leads(leads, region):
    """Search for owner/email on Google"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        enriched = []
        for lead in leads:
            print(f"Enriching: {lead['Name']}")
            query = f"{lead['Name']} {region} owner email decision maker"
            try:
                await page.goto(f"https://www.google.com/search?q={query.replace(' ', '+')}")
                await asyncio.sleep(3)
                
                content = await page.content()
                
                # Simple extraction for Email and Owner
                # This is heuristic based
                email_match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', content)
                lead['Email'] = email_match.group(0) if email_match else "Not Found"
                
                owner_match = re.search(r'(Owner|Founder|Director|Manager|Proprietor):?\s*([A-Z][a-z]+\s+[A-Z][a-z]+)', content)
                lead['Key Decision Maker'] = owner_match.group(2) if owner_match else "Unknown"
                
                print(f"  Result: Email: {lead['Email']} | Owner: {lead['Key Decision Maker']}")
            except Exception as e:
                print(f"  Enrichment error for {lead['Name']}: {e}")
                lead['Email'] = "Error"
                lead['Key Decision Maker'] = "Error"
            
            enriched.append(lead)
            await asyncio.sleep(2)
            
        await browser.close()
        return enriched

async def main():
    # Load configuration
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
    except Exception as e:
        print(f"Error loading config.json: {e}")
        config = {"sector": "General Business", "region": "City Area", "limit": 10}

    sector = config.get("sector", "General Business")
    region = config.get("region", "City Area")
    limit = config.get("limit", 20)
    
    query = f"{sector} stores in {region}"
    leads = await scrape_google_maps(query, limit=limit)
    
    if not leads:
        print("No leads found.")
        return

    # Save ALL leads for debugging
    pd.DataFrame(leads).to_csv('raw_leads.csv', index=False)
    print("Raw leads saved to raw_leads.csv")

    df = pd.DataFrame(leads)
    
    # Filter: No website, Rating > 4.0
    filtered_df = df[(df['Has Website'] == False) & (df['Rating'] >= 4.0)]
    
    print(f"\nFiltered {len(filtered_df)} leads without websites and high engagement.")
    
    if len(filtered_df) > 0:
        # Enrich the filtered leads
        enriched_leads = await enrich_leads(filtered_df.to_dict('records'), region)
        final_df = pd.DataFrame(enriched_leads)
        final_df.to_csv('leads.csv', index=False)
        print("Final filtered leads saved to leads.csv")
    else:
        print("No leads matching the criteria found.")

if __name__ == "__main__":
    asyncio.run(main())
