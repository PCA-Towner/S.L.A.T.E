#!/usr/bin/env python3
"""
SLATE Arxiv Integration
=======================

Provides a public, no-signup interface to Arxiv for research ingestion.
Uses standard library `urllib` and `xml.etree.ElementTree` to avoid
external dependencies.

Includes local AI summarization functionality via Ollama to leverage
dual-GPU inference capabilities.

Features:
- Search Arxiv by query (title, author, abstract)
- Retrieve paper metadata (title, summary, authors, published date)
- Download PDF (optional)
- Summarize papers using local AI models (slate-fast/slate-planner)
"""

import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import time
import logging
import json
import os
from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from pathlib import Path

logger = logging.getLogger("slate.arxiv")

# Arxiv API Endpoint (Public)
ARXIV_API_URL = "http://export.arxiv.org/api/query"

# Ollama Endpoint
OLLAMA_BASE = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
if not OLLAMA_BASE.startswith("http"):
    OLLAMA_BASE = f"http://{OLLAMA_BASE}"

@dataclass
class ArxivPaper:
    """Represents a research paper from Arxiv."""
    id: str  # Arxiv ID (e.g. 1706.03762)
    title: str
    summary: str
    authors: List[str]
    published: str
    pdf_url: str
    category: str = "cs.AI"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "summary": self.summary,
            "authors": self.authors,
            "published": self.published,
            "pdf_url": self.pdf_url,
            "category": self.category
        }

class ArxivClient:
    """Client for interacting with the public Arxiv API."""

    def __init__(self, delay_seconds: float = 3.0):
        """
        Initialize Arxiv client.
        
        Args:
            delay_seconds: Time to wait between requests to respect API rate limits.
        """
        self.last_request_time = 0.0
        self.delay_seconds = delay_seconds

    def _wait_for_rate_limit(self):
        """Ensure we don't hit the API too fast."""
        now = time.time()
        elapsed = now - self.last_request_time
        if elapsed < self.delay_seconds:
            time.sleep(self.delay_seconds - elapsed)
        self.last_request_time = time.time()

    def search(self, query: str, max_results: int = 10, sort_by: str = "relevance") -> List[ArxivPaper]:
        """
        Search Arxiv for papers.
        
        Args:
            query: Search query (e.g. "electron", "au:del_maestro", "cat:cs.AI")
            max_results: Maximum number of results to return
            sort_by: Sort order ("relevance", "lastUpdatedDate", "submittedDate")
            
        Returns:
            List of ArxivPaper objects
        """
        self._wait_for_rate_limit()

        params = {
            "search_query": query,
            "start": 0,
            "max_results": max_results,
            "sortBy": sort_by,
            "sortOrder": "descending"
        }
        
        query_string = urllib.parse.urlencode(params)
        url = f"{ARXIV_API_URL}?{query_string}"
        
        logger.info("Querying Arxiv: %s", url)
        
        try:
            with urllib.request.urlopen(url) as response:
                xml_data = response.read().decode('utf-8')
                return self._parse_atom_response(xml_data)
        except Exception:
            logger.exception("Arxiv search failed")
            return []

    def _parse_atom_response(self, xml_data: str) -> List[ArxivPaper]:
        """Parse Atom XML response from Arxiv API."""
        # Remove namespace prefixes to make parsing easier or handle them correctly.
        # Atom namespace: http://www.w3.org/2005/Atom
        root = ET.fromstring(xml_data)
        ns = {'atom': 'http://www.w3.org/2005/Atom', 'arxiv': 'http://arxiv.org/schemas/atom'}
        
        papers = []
        
        for entry in root.findall('atom:entry', ns):
            # Extract ID (url like http://arxiv.org/abs/1706.03762v5)
            id_url = entry.find('atom:id', ns).text
            paper_id = id_url.split('/abs/')[-1].split('v')[0] # Get base ID without version
            
            title = entry.find('atom:title', ns).text.strip().replace('\n', ' ')
            summary = entry.find('atom:summary', ns).text.strip().replace('\n', ' ')
            published = entry.find('atom:published', ns).text
            
            authors = []
            for author in entry.findall('atom:author', ns):
                name = author.find('atom:name', ns).text
                authors.append(name)
                
            # Find PDF link
            pdf_url = ""
            for link in entry.findall('atom:link', ns):
                if link.attrib.get('title') == 'pdf':
                    pdf_url = link.attrib.get('href')
                    
            # Primary category
            category = "unknown"
            primary_cat = entry.find('arxiv:primary_category', ns)
            if primary_cat is not None:
                category = primary_cat.attrib.get('term')

            papers.append(ArxivPaper(
                id=paper_id,
                title=title,
                summary=summary,
                authors=authors,
                published=published,
                pdf_url=pdf_url,
                category=category
            ))
            
        return papers

    def download_pdf(self, paper: ArxivPaper, dest_dir: Path) -> Optional[Path]:
        """
        Download PDF for a paper.
        
        Args:
            paper: ArxivPaper object
            dest_dir: Directory to save PDF to
            
        Returns:
            Path to downloaded file or None if failed
        """
        if not paper.pdf_url:
            return None
            
        self._wait_for_rate_limit()
        
        filename = f"{paper.id}_{paper.title[:30].replace(' ', '_').replace(':', '').replace('/', '-')}.pdf"
        dest_path = dest_dir / filename
        
        try:
            # Use custom User-Agent to avoid 403s on PDF download
            req = urllib.request.Request(
                paper.pdf_url, 
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
            )
            with urllib.request.urlopen(req) as response:
                with open(dest_path, 'wb') as f:
                    f.write(response.read())
            logger.info(f"Downloaded PDF: {dest_path}")
            return dest_path
        except Exception as e:
            logger.error(f"Failed to download PDF {paper.pdf_url}: {e}")
            return None

    def summarize_paper(self, paper: ArxivPaper, model: str = "slate-fast") -> Dict[str, Any]:
        """
        Summarize a paper using local AI models (GPU accelerated).
        
        Args:
            paper: ArxivPaper object
            model: Ollama model to use (default: slate-fast)
            
        Returns:
            Dictionary with summary, key insights, and GPU usage metrics
        """
        logger.info(f"Summarizing paper {paper.id} with model {model}...")
        
        prompt = f"""
        Analyze this research paper abstract and extract key insights.
        
        Title: {paper.title}
        Authors: {', '.join(paper.authors)}
        Published: {paper.published}
        
        Abstract:
        {paper.summary}
        
        Task:
        1. Provide a 1-sentence TL;DR.
        2. List 3 key technical contributions.
        3. Identify the primary methodology used.
        
        Output JSON format:
        {{
            "tldr": "...",
            "contributions": ["...", "...", "..."],
            "methodology": "..."
        }}
        """
        
        data = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0.3,
                "num_gpu": 999  # Ensure full GPU offload
            }
        }
        
        start_time = time.time()
        try:
            req = urllib.request.Request(
                f"{OLLAMA_BASE}/api/generate",
                data=json.dumps(data).encode('utf-8'),
                headers={'Content-Type': 'application/json'}
            )
            with urllib.request.urlopen(req, timeout=60) as response:
                result = json.loads(response.read().decode('utf-8'))
                
            elapsed = time.time() - start_time
            ai_response = json.loads(result.get("response", "{}"))
            
            return {
                "success": True,
                "paper_id": paper.id,
                "model": model,
                "inference_time_s": round(elapsed, 2),
                "summary": ai_response,
                "eval_count": result.get("eval_count", 0),
                "eval_duration": result.get("eval_duration", 0)
            }
        except Exception as e:
            logger.error(f"Failed to summarize paper {paper.id}: {e}")
            return {
                "success": False,
                "error": "Internal server error"
            }

# Singleton instance
_client = None

def get_arxiv_client() -> ArxivClient:
    global _client
    if _client is None:
        _client = ArxivClient()
    return _client

if __name__ == "__main__":
    # Test script usage
    client = ArxivClient()
    print("Searching for 'autonomous agents'...")
    results = client.search("autonomous agents", max_results=1)
    
    if results:
        p = results[0]
        print(f"[{p.id}] {p.title} ({p.published[:10]})")
        print(f"  Summary: {p.summary[:100]}...")
        print("Summarizing with local AI (GPU)...")
        summary = client.summarize_paper(p)
        print(json.dumps(summary, indent=2))
    else:
        print("No results found.")
