#!/usr/bin/env python3
"""Minimal web scraper - extracts content from AMP pages."""

import re
import urllib.request
from html.parser import HTMLParser
import os


class AMPContentParser(HTMLParser):
    """Extract headings and paragraphs from AMP pages."""
    def __init__(self):
        super().__init__()
        self.content = []
        self.current_text = ""
        self.in_h2 = False
        self.in_h3 = False
        self.in_p = False
        self.in_li = False
        self.in_script = False
        self.in_style = False
        self.skip_sections = {
            'Key facts', 'On this page', 'Resources and support',
            'Related Pages', 'Search our site for', 'Need more information?',
            'Disclaimer', 'Healthdirect 24hr 7 days a week hotline'
        }
        self.skipping = False

    def handle_starttag(self, tag, attrs):
        if tag == "h2":
            self.in_h2 = True
            self.current_text = ""
        elif tag == "h3":
            self.in_h3 = True
            self.current_text = ""
        elif tag == "p":
            self.in_p = True
            self.current_text = ""
        elif tag == "li":
            self.in_li = True
            self.current_text = ""
        elif tag == "script":
            self.in_script = True
        elif tag == "style":
            self.in_style = True

    def handle_endtag(self, tag):
        if tag == "h2":
            self.in_h2 = False
            text = self.current_text.strip()
            if text in self.skip_sections:
                self.skipping = True
            else:
                self.skipping = False
                if text:
                    self.content.append(f"\n## {text}\n")
        elif tag == "h3":
            self.in_h3 = False
            text = self.current_text.strip()
            if not self.skipping and text:
                self.content.append(f"\n### {text}\n")
        elif tag == "p":
            self.in_p = False
            text = self.current_text.strip()
            if not self.skipping and text:
                self.content.append(text)
        elif tag == "li":
            self.in_li = False
            text = self.current_text.strip()
            if not self.skipping and text:
                self.content.append(f"• {text}")
        elif tag == "script":
            self.in_script = False
        elif tag == "style":
            self.in_style = False

    def handle_data(self, data):
        if self.in_script or self.in_style:
            return
        if self.in_h2 or self.in_h3 or self.in_p or self.in_li:
            self.current_text += data


def fetch(url):
    """Fetch URL content."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    }
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def clean_filename(name):
    """Make a safe filename."""
    name = re.split(r'\s*[\|–—-]\s*', name)[0]
    name = re.sub(r'[<>:"/\\|?*\n\r\t]', '', name)
    name = " ".join(name.split())
    name = name.strip()[:100]
    return name or "untitled"


def get_amp_url(url):
    """Convert URL to AMP version for healthdirect."""
    if "healthdirect.gov.au" in url:
        match = re.search(r'healthdirect\.gov\.au/([^/?#]+)', url)
        if match:
            slug = match.group(1)
            if slug != "amp":
                return f"https://www.healthdirect.gov.au/amp/article/{slug}"
    return None


def extract_from_amp(html):
    """Extract content from AMP page."""
    title = ""
    title_match = re.search(r'<title>([^<]+)</title>', html)
    if title_match:
        title = title_match.group(1).strip()

    # Find where the main content starts (first h2 tag)
    # This avoids issues with unclosed style/script tags in the header
    h2_pos = html.find('<h2')
    if h2_pos > 0:
        html = html[h2_pos:]

    parser = AMPContentParser()
    parser.feed(html)

    content = "\n\n".join(parser.content)
    return title, content


def scrape(url, output_dir):
    """Scrape a URL and save as plain text."""
    try:
        # Get AMP URL
        amp_url = get_amp_url(url)
        if not amp_url:
            print(f"  No AMP URL available for: {url}")
            return False

        html = fetch(amp_url)
        title, content = extract_from_amp(html)

        if not title:
            title = url.split("/")[-1]

        filename = clean_filename(title) + ".txt"
        filepath = os.path.join(output_dir, filename)

        # Handle duplicates
        counter = 1
        base = clean_filename(title)
        while os.path.exists(filepath):
            filename = f"{base}_{counter}.txt"
            filepath = os.path.join(output_dir, filename)
            counter += 1

        if not content.strip():
            print(f"  No content found: {url}")
            return False

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"# {clean_filename(title)}\n\nSource: {url}\n\n{content}")

        print(f"  Saved: {filename}")
        return True

    except Exception as e:
        print(f"  Error: {e}")
        return False


def main():
    print("=== Simple Web Scraper ===\n")
    print("Enter URLs to scrape (one per line, empty line to finish):")

    urls = []
    while True:
        url = input("  > ").strip()
        if not url:
            break
        if not url.startswith("http"):
            url = "https://" + url
        urls.append(url)

    if not urls:
        print("No URLs entered.")
        return

    os.makedirs("output", exist_ok=True)

    print(f"\nScraping {len(urls)} pages...\n")
    saved = 0
    for url in urls:
        print(f"  {url}")
        if scrape(url, "output"):
            saved += 1

    print(f"\n=== Done! Saved {saved} files to ./output/ ===")


if __name__ == "__main__":
    main()
