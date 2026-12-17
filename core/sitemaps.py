from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from catalog.models import Lot, Product

from .models import NewsPost


class StaticViewSitemap(Sitemap):
    priority = 0.8
    changefreq = "monthly"

    def items(self):
        return ["core:home", "core:la_ferme", "core:qualite", "core:news_list", "core:traceability_home", "core:calendar", "commerce:professionals", "commerce:quote_request", "core:contact"]

    def location(self, item):
        return reverse(item)


class ProductSitemap(Sitemap):
    priority = 0.9
    changefreq = "weekly"

    def items(self):
        return Product.objects.filter(is_available=True)

    def lastmod(self, obj):
        return obj.updated_at


class NewsSitemap(Sitemap):
    priority = 0.6
    changefreq = "monthly"

    def items(self):
        return NewsPost.objects.filter(is_published=True)

    def lastmod(self, obj):
        return obj.published_at


class LotSitemap(Sitemap):
    priority = 0.7
    changefreq = "weekly"

    def items(self):
        return Lot.objects.filter(is_published=True)
