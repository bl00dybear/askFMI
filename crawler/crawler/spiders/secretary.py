import scrapy
from ..items import MetadataItem, QueryItem
from unidecode import unidecode
import datetime

class SecretarySpider(scrapy.Spider):
    name = "secretary"
    allowed_domains = ["fmi.unibuc.ro"]
    start_urls = ["https://fmi.unibuc.ro/prezentare/"]

    def parse(self, response):
        content_div = response.css('.entry-content')

        elements = content_div.xpath('./*[self::h1 or self::h2 or self::h3 or self::p or self::ul or self::ol]')

        metaData = MetadataItem()
        query = QueryItem()

        metaData['title'] = response.xpath('//h1/text()').get()
        metaData['date_scraped'] = datetime.datetime.now()
        metaData['url'] = response.url

        structured_text = []

        for element in elements:
            tag_name = element.root.tag
            
            raw_text = element.xpath('string(.)').get().strip()
            clean_text = unidecode(raw_text)
            
            if not clean_text:
                continue

            if tag_name in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
                structured_text.append({
                    "type": "heading",
                    "level": tag_name,
                    "content": clean_text
                })
            
            elif tag_name == 'p':
                structured_text.append({
                    "type": "paragraph",
                    "content": clean_text
                })

            elif tag_name in ['ul', 'ol']:
                list_items = element.xpath('.//li')
                items_text = [
                    unidecode(li.xpath('string(.)').get().strip()) 
                    for li in list_items 
                    if li.xpath('string(.)').get().strip()
                ]
                
                if items_text:
                    structured_text.append({
                        "type": "list",
                        "items": items_text
                    })

        query['metadata'] = metaData
        query['text'] = structured_text

        yield query
