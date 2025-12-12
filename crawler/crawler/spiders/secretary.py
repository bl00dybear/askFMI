import scrapy


class SecretarySpider(scrapy.Spider):
    name = "secretary"
    allowed_domains = ["fmi.unibuc.ro"]
    start_urls = ["https://fmi.unibuc.ro/"]

    def parse(self, response):
        pass
