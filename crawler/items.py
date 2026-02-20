"""
Scrapy items for CareersNG.com crawler
"""
import scrapy


class CareersNGItem(scrapy.Item):
    """Item model for CareersNG forum content"""
    
    # Required fields
    url = scrapy.Field()  # Page URL
    title = scrapy.Field()  # Page title
    
    # Optional fields (can be None)
    category = scrapy.Field()  # Forum section/category
    post_author = scrapy.Field()  # Author of the post
    post_date = scrapy.Field()  # ISO datetime string
    thread_title = scrapy.Field()  # Thread title if applicable
    content = scrapy.Field()  # Main body text (HTML stripped)
    reply_count = scrapy.Field()  # Number of replies (int or None)
