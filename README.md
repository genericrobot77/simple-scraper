# Simple Web Scraper

A minimal Python web scraper designed to extract content from AMP (Accelerated Mobile Pages) versions of web pages, specifically optimized for healthdirect.gov.au articles.

## What It Does

This scraper takes URLs as input, converts them to their AMP versions, extracts the main content (headings, paragraphs, and list items), and saves the cleaned text to `.txt` files in an `output/` directory.

### Key Features

- Converts standard URLs to AMP format for cleaner content extraction
- Extracts headings (h2, h3), paragraphs, and list items
- Filters out unwanted sections (navigation, disclaimers, related pages)
- Saves content as plain text files with markdown-style formatting
- Handles duplicate filenames automatically

## Usage

```bash
python scraper.py
```

Then enter URLs one per line. Press Enter on an empty line to start scraping.

## Functions

### `AMPContentParser` (class)

An HTML parser that extracts structured content from AMP pages. It tracks which HTML tags are currently being parsed and collects text from headings, paragraphs, and list items while ignoring script/style content and specified skip sections.

### `fetch(url)`

Makes an HTTP request to the given URL with a browser-like User-Agent header. Returns the page HTML as a string.

### `clean_filename(name)`

Sanitizes a string to be used as a filename by removing invalid characters, splitting on common title separators, and truncating to 100 characters.

### `get_amp_url(url)`

Converts a healthdirect.gov.au URL to its AMP equivalent. Returns `None` if the URL is not from healthdirect.

### `extract_from_amp(html)`

Parses AMP HTML content and extracts the title and main body content. Skips the page header by starting from the first `<h2>` tag.

### `scrape(url, output_dir)`

The main scraping function. Converts the URL to AMP format, fetches and parses the content, generates a safe filename, and saves the result to a text file.

### `main()`

Entry point that prompts the user for URLs, creates the output directory, and processes each URL through the scraper.

## Output Format

Scraped content is saved as `.txt` files with:
- A markdown-style title heading
- Source URL reference
- Content with `##` for h2 headings, `###` for h3 headings, and `•` for list items

## Requirements

- Python 3.x
- No external dependencies (uses only standard library)
