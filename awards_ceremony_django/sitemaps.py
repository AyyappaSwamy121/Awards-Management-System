from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from ceremonies.models import Ceremony, Category
from nominations.models import Archive


class StaticViewSitemap(Sitemap):
    priority = 0.5
    changefreq = 'monthly'

    def items(self):
        return ['ceremonies:home', 'ceremonies:about', 'ceremonies:contact', 
                'ceremonies:ceremony_list', 'ceremonies:category_list', 
                'ceremonies:archive_list', 'certificates:verify']

    def location(self, item):
        return reverse(item)


class CeremonySitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return Ceremony.objects.filter(is_active=True)

    def lastmod(self, obj):
        return obj.created_at

    def location(self, obj):
        return reverse('ceremonies:ceremony_detail', args=[obj.pk])


class CategorySitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.6

    def items(self):
        return Category.objects.filter(is_active=True)

    def lastmod(self, obj):
        return obj.created_at

    def location(self, obj):
        return reverse('ceremonies:category_detail', args=[obj.pk])


class ArchiveSitemap(Sitemap):
    changefreq = "yearly"
    priority = 0.7

    def items(self):
        return Archive.objects.filter(is_published=True)

    def lastmod(self, obj):
        return obj.created_at

    def location(self, obj):
        return reverse('ceremonies:archive_detail', args=[obj.pk])


sitemaps = {
    'static': StaticViewSitemap,
    'ceremonies': CeremonySitemap,
    'categories': CategorySitemap,
    'archives': ArchiveSitemap,
}

