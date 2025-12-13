import scrapy
from ..items import MetadataItem, QueryItem
import datetime
from urllib.parse import urlparse
from w3lib.html import remove_tags

class SecretarySpider(scrapy.Spider):
    name = "secretary"
    allowed_domains = ["fmi.unibuc.ro"]
    
    # sequential and DFS
    custom_settings = {
        'CONCURRENT_REQUESTS': 1,
        'ROBOTSTXT_OBEY': False,
    }

    start_urls = [
        "https://fmi.unibuc.ro/prezentare/",
        # "https://fmi.unibuc.ro/concurs-mateinfoub-2025/",
        # "https://fmi.unibuc.ro/admitere/",
        # "https://fmi.unibuc.ro/finalizare-studii/",
        # "https://fmi.unibuc.ro/orar/",
        # "https://fmi.unibuc.ro/conducere/",
        # "https://fmi.unibuc.ro/secretariat/",
        # "https://fmi.unibuc.ro/casierie/",
        # "https://fmi.unibuc.ro/regulamente/"
    ]

    IGNORED_EXTENSIONS = [
        '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', 
        '.zip', '.rar', '.jpg', '.jpeg', '.png', '.gif'
    ]

    FORBIDDEN_URLS = [
        'facebook.com', 'instagram.com', 'linkedin.com', 'youtube.com',
        'twitter.com', 'old.fmi.unibuc.ro', 'prezentare/camine', 
        'prezentare/schite/', 'conducerea-facultatii-2019-2023/',
        'anunturi-mateinfoub/', 'noutati/', 'planuri-de-invatamant/',
        'https://admitere.fmi.unibuc.ro', 'cazare/',
        'mailto:', 'tel:'
    ]


    # assign priority to the urls
    def start_requests(self):
        for i, url in enumerate(self.start_urls):
            prio = (len(self.start_urls) - i) * 10
            yield scrapy.Request(url=url, callback=self.parse, priority=prio)


    def parse(self, response):
        content_div = response.css('.entry-content')
        
        if content_div:
            elements = content_div.xpath('.//*[self::h1 or self::h2 or self::h3 or self::h4 or self::p or self::ul or self::ol]')
        else:
            content_div = response.xpath('//div[contains(@class, "nv-single-page-wrap")]')
            elements = content_div.xpath('.//*[self::h1 or self::h2 or self::h3 or self::h4 or self::p or self::ul or self::ol]')

        metaData = MetadataItem()
        query = QueryItem()

        metaData['title'] = response.xpath('//h1/text()').get()
        metaData['date_scraped'] = datetime.datetime.now()
        metaData['url'] = response.url

        structured_text = []

        for element in elements:
             raw_html = element.get()
             
             html_with_spaces = raw_html.replace('<br>', ' ').replace('<br/>', ' ').replace('<br />', ' ')
             
             text_content = remove_tags(html_with_spaces)
             
             clean_text = text_content.replace('\n', ' ').strip()
             clean_text = " ".join(clean_text.split())
             
             if not clean_text: 
                 continue
             
             tag_name = element.root.tag
             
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
                     li.xpath('string(.)').get().replace('\n', ' ').strip()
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

        # crawling
        links = content_div.css('a::attr(href)').getall()

        current_priority = response.request.priority

        for link in links:
            absolute_url = response.urljoin(link)
            parsed_url = urlparse(absolute_url)

            if self.allowed_domains[0] not in parsed_url.netloc:
                continue

            path_lower = parsed_url.path.lower()
            if any(path_lower.endswith(ext) for ext in self.IGNORED_EXTENSIONS):
                continue

            if any(forbidden in absolute_url.lower() for forbidden in self.FORBIDDEN_URLS):
                continue
            
            # pass the priority to child urls
            yield scrapy.Request(
                url=absolute_url, 
                callback=self.parse, 
                priority=current_priority
            )