"""
Item pipelines for CareersNG crawler
"""
import json
import logging
from pathlib import Path
from scrapy import Item

logger = logging.getLogger(__name__)


class CareersNGPipeline:
    """
    Pipeline to write items to JSON Lines file
    """
    
    def __init__(self):
        self.output_file = None
        self.file_handle = None
        
    def open_spider(self, spider):
        """Open output file when spider starts"""
        # Ensure data/raw directory exists
        output_dir = Path(__file__).parent.parent / 'data' / 'raw'
        output_dir.mkdir(parents=True, exist_ok=True)
        
        self.output_file = output_dir / 'careersng_raw.jsonl'
        
        # Open file in append mode (for resume capability)
        self.file_handle = open(self.output_file, 'a', encoding='utf-8')
        logger.info(f"Opened output file: {self.output_file}")
    
    def close_spider(self, spider):
        """Close output file when spider closes"""
        if self.file_handle:
            self.file_handle.close()
            logger.info(f"Closed output file: {self.output_file}")
    
    def process_item(self, item, spider):
        """Process and write item to JSON Lines file"""
        # Validate item
        if not self._is_valid_item(item):
            logger.warning(f"Skipping invalid item: {item.get('url', 'unknown')}")
            return item
        
        # Convert item to dict and handle None values
        item_dict = dict(item)
        
        # Write as JSON line
        json_line = json.dumps(item_dict, ensure_ascii=False)
        self.file_handle.write(json_line + '\n')
        self.file_handle.flush()  # Ensure data is written immediately
        
        logger.debug(f"Wrote item: {item_dict.get('url', 'unknown')}")
        return item
    
    def _is_valid_item(self, item):
        """Validate that item has required fields"""
        if not isinstance(item, Item):
            return False
        
        # Check required fields
        if not item.get('url'):
            return False
        
        if not item.get('title'):
            return False
        
        return True
