"""
HTML cleaning pipeline for CareersNG scraped data
"""
import json
import logging
from pathlib import Path
from bs4 import BeautifulSoup
import re

logger = logging.getLogger(__name__)


class HTMLCleaner:
    """
    Clean HTML content and extract text
    """
    
    # CSS selectors for boilerplate elements to remove
    BOILERPLATE_SELECTORS = [
        'nav',
        'footer',
        'header',
        '.sidebar',
        '.advertisement',
        '.ads',
        '.ad',
        '.navigation',
        '.menu',
        '.footer',
        '.header',
        '.social-share',
        '.comments',
        'script',
        'style',
        'noscript',
    ]
    
    def __init__(self, input_file, output_file):
        self.input_file = Path(input_file)
        self.output_file = Path(output_file)
        
    def clean(self):
        """Process all records from input file and write cleaned output"""
        # Ensure output directory exists
        self.output_file.parent.mkdir(parents=True, exist_ok=True)
        
        processed_count = 0
        skipped_count = 0
        
        with open(self.input_file, 'r', encoding='utf-8') as infile, \
             open(self.output_file, 'w', encoding='utf-8') as outfile:
            
            for line_num, line in enumerate(infile, 1):
                try:
                    record = json.loads(line.strip())
                    cleaned_record = self._clean_record(record)
                    
                    if cleaned_record:
                        json_line = json.dumps(cleaned_record, ensure_ascii=False)
                        outfile.write(json_line + '\n')
                        processed_count += 1
                    else:
                        skipped_count += 1
                        logger.debug(f"Skipped record at line {line_num}: {record.get('url', 'unknown')}")
                
                except json.JSONDecodeError as e:
                    logger.warning(f"Invalid JSON at line {line_num}: {e}")
                    skipped_count += 1
                    continue
                except Exception as e:
                    logger.error(f"Error processing line {line_num}: {e}")
                    skipped_count += 1
                    continue
        
        logger.info(f"Cleaning complete: {processed_count} processed, {skipped_count} skipped")
        return processed_count, skipped_count
    
    def _clean_record(self, record):
        """Clean a single record"""
        # Extract content HTML
        content_html = record.get('content', '')
        
        if not content_html:
            return None
        
        # Parse HTML
        try:
            soup = BeautifulSoup(content_html, 'lxml')
        except Exception as e:
            logger.warning(f"Failed to parse HTML for {record.get('url', 'unknown')}: {e}")
            return None
        
        # Remove boilerplate elements
        for selector in self.BOILERPLATE_SELECTORS:
            for element in soup.select(selector):
                element.decompose()
        
        # Extract text
        text = soup.get_text(separator=' ', strip=True)
        
        # Normalize whitespace
        text = self._normalize_whitespace(text)
        
        # Skip if content is too short
        if len(text) < 50:
            return None
        
        # Build cleaned record
        cleaned_record = {
            'url': record.get('url'),
            'title': record.get('title'),
            'category': record.get('category'),
            'post_date': record.get('post_date'),
            'thread_title': record.get('thread_title'),
            'content': text,
        }
        
        return cleaned_record
    
    def _normalize_whitespace(self, text):
        """Normalize whitespace in text"""
        # Replace multiple spaces with single space
        text = re.sub(r' +', ' ', text)
        # Replace multiple newlines with double newline (paragraph break)
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
        # Replace single newlines with space
        text = re.sub(r'(?<!\n)\n(?!\n)', ' ', text)
        # Strip leading/trailing whitespace
        text = text.strip()
        return text


def clean_html(input_file, output_file):
    """
    Convenience function to clean HTML from input file
    """
    cleaner = HTMLCleaner(input_file, output_file)
    return cleaner.clean()


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: python cleaner.py <input_file> <output_file>")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    
    logging.basicConfig(level=logging.INFO)
    clean_html(input_file, output_file)
