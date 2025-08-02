import asyncio
import csv
import random
import urllib.parse
from playwright.async_api import async_playwright

class AmazonScraper:
    def __init__(self):
        self.proxy_endpoint = None  # Set to your Astra UV proxy URL when available
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ]
        self.products = []

    async def scrape_products(self):
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            context = await browser.new_context(
                user_agent=random.choice(self.user_agents),
                proxy={"server": self.proxy_endpoint} if self.proxy_endpoint else None,
                locale='en-US',
                timezone_id='America/New_York',
                geolocation={'latitude': 40.7128, 'longitude': -74.0060},
                permissions=['geolocation']
            )
            page = await context.new_page()
            
            # CHANGE CATEGORY: Replace 'laptop' with your desired search term (e.g., 'electronics', 'books', 'headphones')
            await page.goto("https://www.amazon.sg/s?k=laptop", wait_until='domcontentloaded')
            await self.random_delay(2, 4)
            
            page_num = 1
            # CHANGE PRODUCT LIMIT: Replace '50' with desired number of products to scrape
            while len(self.products) < 50 and page_num <= 10:
                print(f"Scraping page {page_num}...")
                
                try:
                    await page.wait_for_selector('[data-component-type="s-search-result"]', timeout=10000)
                    await self.extract_products(page)
                    
                    # CHANGE PRODUCT LIMIT: Replace '50' with same number as above
                    if len(self.products) >= 50:
                        break
                        
                    # Try to navigate to next page
                    if not await self.go_to_next_page(page):
                        break
                        
                    page_num += 1
                    await self.random_delay()
                    
                except Exception as e:
                    print(f"Error on page {page_num}: {e}")
                    await self.handle_error(page)
                    
            await browser.close()

    async def extract_products(self, page):
        products = await page.query_selector_all('[data-component-type="s-search-result"]')
        
        for product in products:
            # CHANGE PRODUCT LIMIT: Replace '50' with same number as above
            if len(self.products) >= 50:
                break
                
            try:
                title_elem = await product.query_selector('h2 span')
                title = await title_elem.inner_text() if title_elem else "N/A"
                
                price_elem = await product.query_selector('.a-price .a-offscreen')
                price = await price_elem.inner_text() if price_elem else "N/A"
                
                rating_elem = await product.query_selector('[aria-label*="stars"]')
                rating = "N/A"
                if rating_elem:
                    rating_text = await rating_elem.get_attribute('aria-label')
                    if rating_text and 'out of' in rating_text:
                        rating = rating_text.split()[0]
                
                # Get the first link which contains the product URL
                url_elem = await product.query_selector('a')
                if url_elem:
                    href = await url_elem.get_attribute('href')
                    if href and '/dp/' in href:
                        # Extract the actual product URL from the redirect URL
                        if 'url=' in href:
                            import urllib.parse
                            url = urllib.parse.unquote(href.split('url=')[1].split('&')[0])
                            url = f"https://www.amazon.sg{url}"
                        else:
                            url = f"https://www.amazon.sg{href}"
                    else:
                        url = "N/A"
                else:
                    url = "N/A"
                
                if title != "N/A" and title.strip():
                    self.products.append({
                        'title': title.strip(),
                        'price': price.strip(),
                        'rating': rating,
                        'url': url
                    })
                    print(f"Extracted: {title[:50]}...")
                    
            except Exception as e:
                continue

    async def go_to_next_page(self, page):
        # Try next button first
        next_btn = await page.query_selector('a[aria-label="Go to next page"]')
        if next_btn:
            await next_btn.click()
            return True
            
        # Try page number links
        page_links = await page.query_selector_all('.s-pagination-item')
        for link in page_links:
            text = await link.inner_text()
            if text.isdigit() and not await link.get_attribute('aria-current'):
                await link.click()
                return True
                
        return False

    async def random_delay(self, min_delay=1, max_delay=3):
        await asyncio.sleep(random.uniform(min_delay, max_delay))

    async def handle_error(self, page):
        # Check for CAPTCHA
        if await page.query_selector('form[action*="captcha"]'):
            print("CAPTCHA detected. Waiting...")
            await asyncio.sleep(30)
            
        # Handle 429 with exponential backoff
        if "429" in await page.content():
            delay = random.uniform(5, 15)
            print(f"Rate limited. Waiting {delay:.1f}s...")
            await asyncio.sleep(delay)

    def save_results(self):
        with open('amazon_products.csv', 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['title', 'price', 'rating', 'url'])
            writer.writeheader()
            writer.writerows(self.products)
            
        print(f"Saved {len(self.products)} products to amazon_products.csv")

async def main():
    scraper = AmazonScraper()
    await scraper.scrape_products()
    scraper.save_results()

if __name__ == "__main__":
    asyncio.run(main())