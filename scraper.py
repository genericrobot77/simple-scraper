#!/usr/bin/env python3
"""Minimal web scraper - extracts content from AMP pages."""

import re
import urllib.request
from html.parser import HTMLParser
import os


class AMPContentParser(HTMLParser):
    """Extract headings and paragraphs from AMP pages.

    Tracks state for which HTML element is currently being parsed and
    collects text content while filtering out unwanted sections.
    """
    def __init__(self):
        super().__init__()
        self.content = []          # Collected content pieces
        self.current_text = ""     # Text buffer for current element
        self.in_h2 = False         # State flags for element tracking
        self.in_h3 = False
        self.in_p = False
        self.in_li = False
        self.in_script = False     # Skip script content
        self.in_style = False      # Skip style content
        # Section headings to filter out (navigation, footer content)
        self.skip_sections = {
            'Key facts', 'On this page', 'Resources and support',
            'Related Pages', 'Search our site for', 'Need more information?',
            'Disclaimer', 'Healthdirect 24hr 7 days a week hotline'
        }
        self.skipping = False      # True when inside a skip section

    def handle_starttag(self, tag, attrs):
        """Set state flag when entering a tag we care about."""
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
        """Process collected text when exiting a tag and add to content."""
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
        """Accumulate text data when inside a tracked element."""
        if self.in_script or self.in_style:
            return  # Ignore script/style content
        if self.in_h2 or self.in_h3 or self.in_p or self.in_li:
            self.current_text += data


def fetch(url):
    """Fetch URL content with a browser-like User-Agent header.

    Returns the page HTML as a decoded string.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    }
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def clean_filename(name):
    """Make a safe filename from a page title.

    Removes invalid filesystem characters, splits on common separators
    (like " | " or " - "), and truncates to 100 characters.
    """
    name = re.split(r'\s*[\|–—-]\s*', name)[0]  # Take first part before separator
    name = re.sub(r'[<>:"/\\|?*\n\r\t]', '', name)  # Remove invalid chars
    name = " ".join(name.split())  # Normalize whitespace
    name = name.strip()[:100]  # Truncate to 100 chars
    return name or "untitled"


def get_amp_url(url):
    """Convert a healthdirect.gov.au URL to its AMP version.

    AMP pages have cleaner HTML that's easier to parse.
    Returns None if URL is not from healthdirect.
    """
    if "healthdirect.gov.au" in url:
        match = re.search(r'healthdirect\.gov\.au/([^/?#]+)', url)
        if match:
            slug = match.group(1)  # Extract the article slug
            if slug != "amp":  # Don't double-convert AMP URLs
                return f"https://www.healthdirect.gov.au/amp/article/{slug}"
    return None


def extract_from_amp(html):
    """Extract title and main content from an AMP page.

    Skips the page header by starting from the first h2 tag,
    which avoids issues with unclosed style/script tags.
    Returns (title, content) tuple.
    """
    # Extract title from <title> tag
    title = ""
    title_match = re.search(r'<title>([^<]+)</title>', html)
    if title_match:
        title = title_match.group(1).strip()

    # Find where the main content starts (first h2 tag)
    # This avoids issues with unclosed style/script tags in the header
    h2_pos = html.find('<h2')
    if h2_pos > 0:
        html = html[h2_pos:]

    # Parse the content using our custom parser
    parser = AMPContentParser()
    parser.feed(html)

    content = "\n\n".join(parser.content)
    return title, content


def scrape(url, output_dir):
    """Scrape a URL and save the extracted content as plain text.

    Converts URL to AMP format, fetches and parses the page,
    generates a safe filename, and saves to output directory.
    Returns True on success, False on failure.
    """
    try:
        # Convert to AMP URL for cleaner parsing
        amp_url = get_amp_url(url)
        if not amp_url:
            print(f"  No AMP URL available for: {url}")
            return False

        # Fetch and extract content
        html = fetch(amp_url)
        title, content = extract_from_amp(html)

        # Fallback title from URL slug if no title found
        if not title:
            title = url.split("/")[-1]

        filename = clean_filename(title) + ".txt"
        filepath = os.path.join(output_dir, filename)

        # Handle duplicate filenames by appending counter
        counter = 1
        base = clean_filename(title)
        while os.path.exists(filepath):
            filename = f"{base}_{counter}.txt"
            filepath = os.path.join(output_dir, filename)
            counter += 1

        if not content.strip():
            print(f"  No content found: {url}")
            return False

        # Write content with title and source reference
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"# {clean_filename(title)}\n\nSource: {url}\n\n{content}")

        print(f"  Saved: {filename}")
        return True

    except Exception as e:
        print(f"  Error: {e}")
        return False


def main():
    """Entry point: prompt for URLs and scrape each one.

    Collects URLs from user input, creates output directory,
    and processes each URL through the scraper.
    """
    print("=== Simple Web Scraper ===\n")
    print("Enter URLs to scrape (one per line, empty line to finish):")

    # Collect URLs from user input
    urls = []
    while True:
        url = input("  > ").strip()
        if not url:
            break
        # Auto-add https:// if no protocol specified
        if not url.startswith("http"):
            url = "https://" + url
        urls.append(url)

    if not urls:
        print("No URLs entered.")
        return

    # Ensure output directory exists
    os.makedirs("output", exist_ok=True)

    # Process each URL
    print(f"\nScraping {len(urls)} pages...\n")
    saved = 0
    for url in urls:
        print(f"  {url}")
        if scrape(url, "output"):
            saved += 1

    print(f"\n=== Done! Saved {saved} files to ./output/ ===")


if __name__ == "__main__":
    main()
