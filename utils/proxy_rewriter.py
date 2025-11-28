# utils/proxy_rewriter.py (Advance Version)
# Proxy rewriter: fetches remote pages and rewrites asset URLs to be proxied through our server.

import requests, logging, urllib.parse, re
from bs4 import BeautifulSoup
from typing import Tuple

logger = logging.getLogger("proxy_rewriter")

class ProxyRewriter:
    
    def __init__(self, proxy_base: str = "http://127.0.0.1:5000"):
        self.proxy_base = proxy_base.rstrip("/")

    def fetch_raw(self, url: str, timeout=10) -> Tuple[bytes, str, bytes]:
        """Fetches content and returns raw bytes, content-type, and full content."""
        headers = {"User-Agent": "MyProject-Proxy/1.0 (Python)"}
        # Disable SSL verification for common issues with complex sites (optional, but helps with Google/Amazon)
        # Verify=False should be avoided in production unless the target is known.
        r = requests.get(url, headers=headers, timeout=timeout, verify=False, allow_redirects=True)
        r.raise_for_status()
        
        # Return content decoded as text (if applicable) and raw bytes
        ctype = r.headers.get("Content-Type", "").lower()
        if 'text/' in ctype or 'application/javascript' in ctype:
            # Try to decode text content
            try:
                # Use response encoding if available, otherwise UTF-8
                text_content = r.content.decode(r.encoding or 'utf-8') 
            except:
                text_content = r.content.decode('latin-1', errors='ignore') # Fallback
            return text_content.encode('utf-8'), ctype, r.content
        
        # For binary content (images, fonts)
        return r.content, ctype, r.content

    def absolute_url(self, base: str, link: str) -> str:
        # Use try/except block for better robustness on malformed URLs
        try:
            return urllib.parse.urljoin(base, link)
        except:
            return link

    def rewrite(self, base_url: str, html_text: str) -> str:
        """P17: Rewrites all resource links to point back to our /proxy_fetch endpoint."""
        soup = BeautifulSoup(html_text, "html.parser")
        
        # IMPORTANT: Add <base> tag to help browser resolve relative paths within the page.
        # This is CRITICAL for complex sites like Google/YouTube/Amazon to work well.
        if not soup.find('base'):
            # The base should point to the original URL's directory/root
            base_tag = soup.new_tag('base', href=urllib.parse.urlparse(base_url)._replace(path='/').geturl())
            if soup.head:
                soup.head.insert(0, base_tag)
            elif soup.body:
                 soup.body.insert(0, base_tag)
        
        # Rewrite all relevant attributes
        for tag in soup.find_all(["img","script","link","a","form","source"]):
            attr_list = []
            if tag.name in ("img", "script", "source") or (tag.name == "link" and tag.get("rel") == "stylesheet"):
                attr_list.append("src")
            if tag.name in ("link", "a"):
                attr_list.append("href")
            if tag.name == "form":
                attr_list.append("action")

            for attr in attr_list:
                orig = tag.get(attr)
                if orig and not orig.startswith(("data:", "javascript:")):
                    # 1. Convert to Absolute URL
                    absu = self.absolute_url(base_url, orig)
                    # 2. Check if it's external (must start with http/https)
                    if absu.startswith(('http://', 'https://')):
                         # 3. Rewrite: point to /proxy_fetch with the full absolute URL as a parameter in the path
                        
                        # Use quote_plus for safety
                        encoded_url = urllib.parse.quote_plus(absu)
                        
                        # CRITICAL FIX for proper proxying: use a path-based approach if possible
                        # The route is now /proxy_fetch/<path:proxy_path> in server.py
                        prox = f"{self.proxy_base}/proxy_fetch/{encoded_url}"
                        tag[attr] = prox
                        
        # NOTE: Using str(soup) is efficient but might lose HTML5 self-closing tags (minor issue).
        return str(soup)