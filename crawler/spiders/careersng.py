"""
Scrapy spider for crawling CareersNG.com phpBB forum
"""
import scrapy
import re
from datetime import datetime
from urllib.parse import urljoin, urlparse, parse_qs
from crawler.items import CareersNGItem


class CareersNGSpider(scrapy.Spider):
    """
    Spider to crawl CareersNG.com forum content
    Uses Playwright for JavaScript-rendered content
    """
    name = 'careersng'
    allowed_domains = ['careersng.com', 'www.careersng.com']
    start_urls = ['https://careersng.com/forum/index.php']
    
    # URL patterns to skip
    skip_patterns = [
        '/login',
        '/register',
        '/ucp.php',
        '/memberlist.php',
        '/search.php',
        '/posting.php',
        '/faq.php',
        '/mcp.php',
        '/adm/',
    ]
    
    def __init__(self, *args, **kwargs):
        super(CareersNGSpider, self).__init__(*args, **kwargs)
        self.visited_urls = set()
    
    def parse(self, response):
        """
        Main parsing method - extracts content and follows links
        """
        # Skip if already visited
        if response.url in self.visited_urls:
            return
        
        self.visited_urls.add(response.url)
        
        # Skip if URL matches skip patterns
        if self._should_skip_url(response.url):
            self.logger.debug(f"Skipping URL: {response.url}")
            return
        
        # Determine page type and parse accordingly
        if 'viewtopic.php' in response.url:
            # This is a topic/post page
            yield from self._parse_topic_page(response)
        elif 'viewforum.php' in response.url:
            # This is a forum listing page
            yield from self._parse_forum_page(response)
        elif 'index.php' in response.url or response.url.endswith('/'):
            # This is the main index page
            yield from self._parse_index_page(response)
        else:
            # Generic page - try to extract content
            item = self._extract_generic_page(response)
            if item:
                yield item
        
        # Follow links to forum topics and forums
        for link in response.css('a::attr(href)').getall():
            if not link or link.startswith('#') or link.startswith('mailto:') or link.startswith('javascript:'):
                continue
            
            absolute_url = urljoin(response.url, link)
            
            # Only follow HTTP/HTTPS internal links
            if absolute_url.startswith(('http://', 'https://')):
                if self._is_internal_link(absolute_url):
                    if not self._should_skip_url(absolute_url):
                        # Use Playwright for JavaScript content
                        yield scrapy.Request(
                            url=absolute_url,
                            callback=self.parse,
                            meta={
                                "playwright": True,
                                "playwright_include_page": False,
                            },
                            dont_filter=False
                        )
    
    def _parse_index_page(self, response):
        """Parse the main index page"""
        # Extract forum categories and links
        for forum_link in response.css('a[href*="viewforum.php"]::attr(href)').getall():
            absolute_url = urljoin(response.url, forum_link)
            if self._is_internal_link(absolute_url):
                yield scrapy.Request(
                    url=absolute_url,
                    callback=self.parse,
                    meta={"playwright": True},
                    dont_filter=False
                )
    
    def _parse_forum_page(self, response):
        """Parse a forum listing page (shows topics in a forum)"""
        # Extract category from URL or page
        category = self._extract_category(response)
        
        # Extract links to topics
        for topic_link in response.css('a[href*="viewtopic.php"]::attr(href)').getall():
            absolute_url = urljoin(response.url, topic_link)
            if self._is_internal_link(absolute_url):
                yield scrapy.Request(
                    url=absolute_url,
                    callback=self.parse,
                    meta={"playwright": True},
                    dont_filter=False
                )
        
        # Follow pagination links
        for page_link in response.css('a[href*="viewforum.php"]::attr(href)').getall():
            absolute_url = urljoin(response.url, page_link)
            if self._is_internal_link(absolute_url) and absolute_url not in self.visited_urls:
                yield scrapy.Request(
                    url=absolute_url,
                    callback=self.parse,
                    meta={"playwright": True},
                    dont_filter=False
                )
    
    def _parse_topic_page(self, response):
        """Parse a topic/post page"""
        # Extract all posts in the topic
        posts = response.css('.post, .postbody, [class*="post"]')
        
        if not posts:
            # Try alternative selectors for phpBB
            posts = response.css('div[class*="post"]')
        
        if posts:
            for post in posts:
                item = self._extract_post(response, post)
                if item:
                    yield item
        else:
            # Fallback: extract as single post
            item = self._extract_post(response, response)
            if item:
                yield item
        
        # Follow pagination links for multi-page topics
        for page_link in response.css('a[href*="viewtopic.php"]::attr(href)').getall():
            absolute_url = urljoin(response.url, page_link)
            if self._is_internal_link(absolute_url) and absolute_url not in self.visited_urls:
                yield scrapy.Request(
                    url=absolute_url,
                    callback=self.parse,
                    meta={"playwright": True},
                    dont_filter=False
                )
    
    def _extract_post(self, response, post_element):
        """Extract a single post from a post element"""
        item = CareersNGItem()
        item['url'] = response.url
        
        # Extract title
        item['title'] = self._extract_title(response)
        
        # Extract thread title (from topic page)
        item['thread_title'] = self._extract_thread_title(response)
        
        # Extract category
        item['category'] = self._extract_category(response)
        
        # Extract author
        item['post_author'] = self._extract_author_from_post(post_element, response)
        
        # Extract date
        item['post_date'] = self._extract_date_from_post(post_element, response)
        
        # Extract content HTML
        item['content'] = self._extract_content_from_post(post_element, response)
        
        # Extract reply count
        item['reply_count'] = self._extract_reply_count(response)
        
        # Only yield if we have content
        if item['content']:
            return item
        return None
    
    def _extract_generic_page(self, response):
        """Extract content from a generic page"""
        item = CareersNGItem()
        item['url'] = response.url
        item['title'] = self._extract_title(response)
        item['category'] = self._extract_category(response)
        item['post_author'] = None
        item['post_date'] = None
        item['thread_title'] = None
        item['content'] = self._extract_content_html(response)
        item['reply_count'] = None
        
        if item['content']:
            return item
        return None
    
    def _should_skip_url(self, url):
        """Check if URL should be skipped"""
        url_lower = url.lower()
        return any(pattern in url_lower for pattern in self.skip_patterns)
    
    def _is_internal_link(self, url):
        """Check if URL is internal to careersng.com"""
        parsed = urlparse(url)
        domain = parsed.netloc.lower().replace('www.', '')
        return domain in ['careersng.com', '']  # Empty means relative URL
    
    def _extract_title(self, response):
        """Extract page title"""
        title = response.css('title::text').get()
        if title:
            return title.strip()
        
        # Try h1
        h1 = response.css('h1::text, h2::text').get()
        if h1:
            return h1.strip()
        
        return response.url
    
    def _extract_category(self, response):
        """Extract forum category/section"""
        # Try to extract from URL (viewforum.php?f=XX)
        parsed = urlparse(response.url)
        query_params = parse_qs(parsed.query)
        
        # Try phpBB breadcrumb
        breadcrumb = response.css('.breadcrumbs a::text, .nav a::text').getall()
        if breadcrumb and len(breadcrumb) > 1:
            return breadcrumb[-1].strip()
        
        # Try forum name from page
        forum_name = response.css('.forumtitle::text, h2 a::text').get()
        if forum_name:
            return forum_name.strip()
        
        # Try to extract from URL path
        path = parsed.path
        if 'viewforum.php' in path:
            # Could extract forum ID and map it, but for now return None
            return None
        
        return None
    
    def _extract_author_from_post(self, post_element, response):
        """Extract author from a post element"""
        # phpBB author selectors
        author_selectors = [
            '.author::text',
            '.postauthor::text',
            '.username::text',
            'a.username::text',
            '[class*="author"] a::text',
            '.postprofile dt a::text',
        ]
        
        for selector in author_selectors:
            author = post_element.css(selector).get()
            if author:
                return author.strip()
        
        # Try from response if not found in post element
        for selector in author_selectors:
            author = response.css(selector).get()
            if author:
                return author.strip()
        
        return None
    
    def _extract_date_from_post(self, post_element, response):
        """Extract date from a post element"""
        # phpBB date selectors
        date_selectors = [
            '.postdate::text',
            '.date::text',
            'time::attr(datetime)',
            'time::text',
            '[class*="date"]::text',
        ]
        
        for selector in date_selectors:
            date_text = post_element.css(selector).get()
            if date_text:
                date_text = date_text.strip()
                parsed_date = self._parse_date(date_text)
                if parsed_date:
                    return parsed_date.isoformat()
        
        # Try from response
        for selector in date_selectors:
            date_text = response.css(selector).get()
            if date_text:
                date_text = date_text.strip()
                parsed_date = self._parse_date(date_text)
                if parsed_date:
                    return parsed_date.isoformat()
        
        return None
    
    def _parse_date(self, date_str):
        """Parse various date formats to datetime object"""
        # phpBB common formats: "Fri Feb 20, 2026 12:21 pm"
        date_formats = [
            '%a %b %d, %Y %I:%M %p',  # phpBB format
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d',
            '%d/%m/%Y',
            '%m/%d/%Y',
            '%B %d, %Y',
            '%d %B %Y',
        ]
        
        for fmt in date_formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue
        
        return None
    
    def _extract_thread_title(self, response):
        """Extract thread title if applicable"""
        # phpBB thread title selectors
        thread_selectors = [
            'h2 a::text',
            '.topictitle::text',
            'h1::text',
            '.topic-title::text',
        ]
        
        for selector in thread_selectors:
            title = response.css(selector).get()
            if title:
                title = title.strip()
                # Don't return if it's the same as page title
                page_title = self._extract_title(response)
                if title != page_title:
                    return title
        
        return None
    
    def _extract_content_from_post(self, post_element, response):
        """Extract content HTML from a post element"""
        # phpBB content selectors
        content_selectors = [
            '.postbody',
            '.content',
            '.postcontent',
            '[class*="content"]',
        ]
        
        for selector in content_selectors:
            content_elem = post_element.css(selector)
            if content_elem:
                html_content = content_elem.get()
                if html_content:
                    return html_content
        
        # Fallback: try to get text content from post element
        text_content = post_element.css('::text').getall()
        if text_content:
            content = ' '.join(text.strip() for text in text_content if text.strip())
            if len(content) > 50:
                return f'<div>{content}</div>'
        
        return None
    
    def _extract_content_html(self, response):
        """Extract main content body as HTML (will be cleaned in pipeline)"""
        # Try phpBB specific selectors
        content_selectors = [
            '.postbody',
            '.content',
            '.postcontent',
            'article',
            'main',
            '#page-body',
        ]
        
        for selector in content_selectors:
            content_elements = response.css(selector)
            if content_elements:
                html_content = content_elements.get()
                if html_content:
                    return html_content
        
        # Fallback: get body HTML
        body_html = response.css('body').get()
        return body_html if body_html else None
    
    def _extract_reply_count(self, response):
        """Extract reply count if applicable"""
        # phpBB reply count selectors
        reply_selectors = [
            '.replies::text',
            '[class*="replies"]::text',
            '[class*="reply"]::text',
        ]
        
        for selector in reply_selectors:
            reply_text = response.css(selector).get()
            if reply_text:
                numbers = re.findall(r'\d+', reply_text)
                if numbers:
                    try:
                        return int(numbers[0])
                    except ValueError:
                        continue
        
        return None
