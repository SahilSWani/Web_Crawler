import asyncio
import os
import re
import xml.etree.ElementTree as ET
from urllib.parse import urljoin, urlparse
from playwright.async_api import async_playwright

# Global visited URLs to prevent duplicates
visited = set()
found_urls = set()

# Function to normalize URLs
def normalize_url(base, link):
    if link.startswith("mailto:") or link.startswith("javascript:"):
        return None
    return urljoin(base, link)

# Detect filter elements (dropdowns, checkboxes, search bars)
async def detect_filters(page):
    filters = []
    dropdowns = await page.query_selector_all("select")
    checkboxes = await page.query_selector_all("input[type=checkbox]")
    search_bars = await page.query_selector_all("input[type=search], input[name*=search i], input[placeholder*=search i]")

    if dropdowns:
        filters.append(f"Dropdowns: {len(dropdowns)}")
    if checkboxes:
        filters.append(f"Checkboxes: {len(checkboxes)}")
    if search_bars:
        filters.append(f"Search bars: {len(search_bars)}")

    if filters:
        print(f"[+] Filters detected: {', '.join(filters)}")

# Crawl function
async def crawl(url, browser, depth=1, max_depth=2):
    if depth > max_depth or url in visited:
        return
    visited.add(url)

    try:
        print(f"[+] Crawling: {url}")
        page = await browser.new_page()
        await page.goto(url, timeout=60000)

        await detect_filters(page)

        # Extract links
        links = await page.query_selector_all("a")
        for link in links:
            href = await link.get_attribute("href")
            normalized = normalize_url(url, href) if href else None
            if normalized and urlparse(normalized).netloc == urlparse(url).netloc:
                found_urls.add(normalized)
                await crawl(normalized, browser, depth + 1, max_depth)

        await page.close()

    except Exception as e:
        print(f"[!] Error on {url}: {e}")

# Generate sitemap.xml
def generate_sitemap(urls):
    urlset = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for url in sorted(urls):
        url_elem = ET.SubElement(urlset, "url")
        loc = ET.SubElement(url_elem, "loc")
        loc.text = url
    tree = ET.ElementTree(urlset)
    tree.write("sitemap.xml", encoding="utf-8", xml_declaration=True)
    print(f"[✔] sitemap.xml generated with {len(urls)} URLs.")

# Main function
async def main():
    start_url = "https://www.finploy.com"  # Change this to your target site
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        await crawl(start_url, browser, depth=1, max_depth=2)
        await browser.close()

    generate_sitemap(found_urls)

if __name__ == "__main__":
    asyncio.run(main())
