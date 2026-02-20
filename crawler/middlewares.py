"""
Custom middlewares for CareersNG crawler
"""
import logging
from scrapy import signals
from scrapy.downloadermiddlewares.retry import RetryMiddleware
from scrapy.utils.response import response_status_message
from scrapy.exceptions import IgnoreRequest

logger = logging.getLogger(__name__)


class FilterRequestMiddleware:
    """
    Middleware to filter out unwanted URLs
    """
    # URL patterns to skip
    SKIP_PATTERNS = [
        '/login',
        '/register',
        '/search',
        '/user/',
        '/tag/',
    ]

    def process_request(self, request, spider):
        """Filter out requests matching skip patterns"""
        url = request.url.lower()
        
        for pattern in self.SKIP_PATTERNS:
            if pattern in url:
                logger.debug(f"Skipping URL matching pattern '{pattern}': {url}")
                raise IgnoreRequest(f"URL matches skip pattern: {pattern}")
        
        return None


class CustomRetryMiddleware(RetryMiddleware):
    """
    Custom retry middleware with better error handling
    """
    
    def process_response(self, request, response, spider):
        """Handle response and retry if needed"""
        if response.status in self.retry_http_codes:
            reason = response_status_message(response.status)
            logger.warning(f"Retrying {request.url} due to status {response.status}: {reason}")
            return self._retry(request, reason, spider) or response
        
        # Handle 404, 403 gracefully (log but don't retry)
        if response.status == 404:
            logger.debug(f"404 Not Found: {request.url}")
            return response
        
        if response.status == 403:
            logger.warning(f"403 Forbidden: {request.url}")
            return response
        
        return response
    
    def process_exception(self, request, exception, spider):
        """Handle exceptions during request"""
        if isinstance(exception, self.EXCEPTIONS_TO_RETRY) and not isinstance(exception, self.EXCEPTIONS_TO_NOT_RETRY):
            logger.warning(f"Retrying {request.url} due to exception: {exception}")
            return self._retry(request, exception, spider)
        
        return None


class DomainFilterMiddleware:
    """
    Middleware to ensure we only crawl careersng.com domain
    """
    
    ALLOWED_DOMAINS = ['careersng.com', 'www.careersng.com']
    
    def process_request(self, request, spider):
        """Filter requests to only allow careersng.com domain"""
        from urllib.parse import urlparse
        
        parsed = urlparse(request.url)
        domain = parsed.netloc.lower()
        
        # Remove 'www.' prefix for comparison
        domain_clean = domain.replace('www.', '')
        
        if domain_clean not in [d.replace('www.', '') for d in self.ALLOWED_DOMAINS]:
            logger.debug(f"Skipping external domain: {domain}")
            raise IgnoreRequest(f"External domain: {domain}")
        
        return None
