# 02 - Website summarizer

Paste a URL, get a short summary.

**Status:** in progress

## Plan

1. `scraper.py`: fetch a page and return clean text
2. `summarizer.py`: prompt an LLM with that text
3. `app.py`: Gradio UI around the two

Pipeline: URL -> scrape -> prompt -> LLM -> summary

## Run

```bash
python projects/02-website-summarizer/app.py
```

## Ideas to extend

- Summary tone or language selector
- YouTube transcript summarizer
- Compare two sites
