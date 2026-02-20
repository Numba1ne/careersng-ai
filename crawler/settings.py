"""
Scrapy settings for CareersNG crawler
"""
import os
from pathlib import Path

# Scrapy project settings
BOT_NAME = 'careersng_crawler'

SPIDER_MODULES = ['crawler.spiders']
NEWSPIDER_MODULE = 'crawler.spiders'

# Obey robots.txt rules
ROBOTSTXT_OBEY = True

# Configure delays for requests (be respectful)
DOWNLOAD_DELAY = 1.5
RANDOMIZE_DOWNLOAD_DELAY = 0.5  # Random delay between 0.5 * DOWNLOAD_DELAY and 1.5 * DOWNLOAD_DELAY

# Concurrent requests settings
CONCURRENT_REQUESTS = 4
CONCURRENT_REQUESTS_PER_DOMAIN = 4

# AutoThrottle settings
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 1
AUTOTHROTTLE_MAX_DELAY = 10
AUTOTHROTTLE_TARGET_CONCURRENCY = 2.0
AUTOTHROTTLE_DEBUG = False

# Retry settings
RETRY_ENABLED = True
RETRY_TIMES = 3
RETRY_HTTP_CODES = [500, 502, 503, 504, 408, 429]

# HTTP Cache settings
HTTPCACHE_ENABLED = True
HTTPCACHE_DIR = str(Path(__file__).parent.parent / 'data' / '.scrapy_cache')
HTTPCACHE_EXPIRATION_SECS = 86400  # 24 hours
HTTPCACHE_STORAGE = 'scrapy.extensions.httpcache.FilesystemCacheStorage'

# User agent
USER_AGENT = 'CareersNG-Crawler/1.0 (+http://www.careersng.com)'

# Item pipelines
ITEM_PIPELINES = {
    'crawler.pipelines.CareersNGPipeline': 300,
}

# Playwright settings (for JavaScript-rendered content)
DOWNLOAD_HANDLERS = {
    "http": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
    "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
}

PLAYWRIGHT_BROWSER_TYPE = "chromium"
PLAYWRIGHT_LAUNCH_OPTIONS = {
    "headless": True,
    "timeout": 30000,  # 30 seconds
}

# Logging
LOG_LEVEL = 'INFO'

# DNS settings
DNSCACHE_ENABLED = True
DNSCACHE_SIZE = 10000

# Enable and configure the AutoThrottle extension
AUTOTHROTTLE_ENABLED = True
