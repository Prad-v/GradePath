"""
Web Parsing Service
Fetches and parses HTML content from URLs, and extracts text from PDFs.
"""
import logging
import requests
from typing import List, Dict, Optional, Any
from urllib.parse import urlparse
from bs4 import BeautifulSoup
import PyPDF2
import pdfplumber
from io import BytesIO
import time

logger = logging.getLogger(__name__)


class WebParser:
    """
    Service for parsing web content and extracting text from PDFs.
    """

    def __init__(self, timeout: int = 30, max_retries: int = 3):
        """
        Initialize web parser.
        
        Args:
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })

    def _is_pdf_url(self, url: str) -> bool:
        """Check if URL points to a PDF file."""
        parsed = urlparse(url)
        path = parsed.path.lower()
        return path.endswith('.pdf') or 'pdf' in path

    def parse_url(self, url: str) -> Dict[str, Any]:
        """
        Fetch and parse HTML content from a URL.
        
        Args:
            url: URL to parse
            
        Returns:
            Dictionary with 'title', 'text', 'url', 'error' (if any)
        """
        result = {
            "url": url,
            "title": "",
            "text": "",
            "error": None,
        }

        # Check if it's a PDF
        if self._is_pdf_url(url):
            return self.extract_pdf_content(url)

        # Fetch HTML content
        for attempt in range(self.max_retries):
            try:
                response = self.session.get(url, timeout=self.timeout, allow_redirects=True)
                response.raise_for_status()
                
                # Parse HTML
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Remove script and style elements
                for script in soup(["script", "style", "nav", "footer", "header"]):
                    script.decompose()
                
                # Extract title
                title_tag = soup.find('title')
                result["title"] = title_tag.get_text(strip=True) if title_tag else ""
                
                # Extract main content
                # Try to find main content area
                main_content = soup.find('main') or soup.find('article') or soup.find('body')
                if main_content:
                    text = main_content.get_text(separator=' ', strip=True)
                    # Clean up whitespace
                    text = ' '.join(text.split())
                    result["text"] = text[:50000]  # Limit to 50k chars
                else:
                    result["text"] = soup.get_text(separator=' ', strip=True)[:50000]
                
                logger.info(f"Successfully parsed URL: {url} ({len(result['text'])} chars)")
                return result
                
            except requests.exceptions.RequestException as e:
                logger.warning(f"Attempt {attempt + 1} failed for {url}: {str(e)}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    result["error"] = f"Failed to fetch URL after {self.max_retries} attempts: {str(e)}"
                    return result
            except Exception as e:
                logger.error(f"Error parsing URL {url}: {str(e)}")
                result["error"] = f"Error parsing URL: {str(e)}"
                return result

        return result

    def extract_pdf_content(self, url: str) -> Dict[str, Any]:
        """
        Download and extract text content from a PDF URL.
        
        Args:
            url: URL to PDF file
            
        Returns:
            Dictionary with 'title', 'text', 'url', 'error' (if any)
        """
        result = {
            "url": url,
            "title": "",
            "text": "",
            "error": None,
        }

        for attempt in range(self.max_retries):
            try:
                response = self.session.get(url, timeout=self.timeout, stream=True)
                response.raise_for_status()
                
                # Try pdfplumber first (better text extraction)
                try:
                    with pdfplumber.open(BytesIO(response.content)) as pdf:
                        text_parts = []
                        for page in pdf.pages:
                            page_text = page.extract_text()
                            if page_text:
                                text_parts.append(page_text)
                        result["text"] = "\n\n".join(text_parts)[:50000]
                        result["title"] = url.split('/')[-1] or "PDF Document"
                        logger.info(f"Successfully extracted PDF content from {url} using pdfplumber")
                        return result
                except Exception as e:
                    logger.debug(f"pdfplumber failed, trying PyPDF2: {str(e)}")
                
                # Fallback to PyPDF2
                pdf_file = BytesIO(response.content)
                pdf_reader = PyPDF2.PdfReader(pdf_file)
                text_parts = []
                for page in pdf_reader.pages:
                    text_parts.append(page.extract_text())
                result["text"] = "\n\n".join(text_parts)[:50000]
                result["title"] = url.split('/')[-1] or "PDF Document"
                logger.info(f"Successfully extracted PDF content from {url} using PyPDF2")
                return result
                
            except requests.exceptions.RequestException as e:
                logger.warning(f"Attempt {attempt + 1} failed for PDF {url}: {str(e)}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    result["error"] = f"Failed to fetch PDF after {self.max_retries} attempts: {str(e)}"
                    return result
            except Exception as e:
                logger.error(f"Error extracting PDF content from {url}: {str(e)}")
                result["error"] = f"Error extracting PDF: {str(e)}"
                return result

        return result

    def parse_priority_links(
        self, links: List[str], board: str, grade: int, subject: str
    ) -> List[Dict[str, Any]]:
        """
        Parse multiple priority links and return aggregated content.
        
        Args:
            links: List of URLs to parse
            board: Curriculum board (for context)
            grade: Grade level (for context)
            subject: Subject name (for context)
            
        Returns:
            List of parsed content dictionaries
        """
        parsed_results = []
        
        for link in links:
            logger.info(f"Parsing priority link: {link}")
            result = self.parse_url(link)
            if result.get("error"):
                logger.warning(f"Failed to parse {link}: {result['error']}")
            else:
                parsed_results.append(result)
            # Small delay to avoid overwhelming servers
            time.sleep(0.5)
        
        logger.info(f"Parsed {len(parsed_results)}/{len(links)} priority links successfully")
        return parsed_results


# Global instance
web_parser = WebParser()

