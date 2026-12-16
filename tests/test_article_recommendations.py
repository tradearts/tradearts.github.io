import html
import re
import unittest

from scripts.normalize_site import (
    ROOT,
    SITE,
    normalize_article_recommendations,
    normalize_research_archive,
    read_research_articles,
    sync_research_card_images,
)


class ArticleRecommendationTests(unittest.TestCase):
    def test_every_article_has_three_other_current_articles(self):
        catalogue = read_research_articles()
        articles_by_route = {article["route"]: article for article in catalogue}
        for path in (ROOT / "blog").glob("*/index.html"):
            current_route = "/" + path.parent.relative_to(ROOT).as_posix() + "/"
            with self.subTest(article=current_route):
                source = path.read_text(encoding="utf-8")
                result = normalize_article_recommendations(source, current_route)
                cards = re.findall(
                    r'<a href="([^"]+)" class="home_feature-2_item-link w-inline-block">(.*?)</a>',
                    result,
                    re.S,
                )
                routes = [route for route, _ in cards]
                self.assertEqual(len(routes), 3)
                self.assertEqual(len(set(routes)), 3)
                self.assertNotIn(current_route, routes)
                self.assertEqual(routes, [a["route"] for a in catalogue if a["route"] != current_route][:3])
                for route, card in cards:
                    article = articles_by_route[route]
                    self.assertIn(html.escape(article["title"], quote=True), card)
                    self.assertIn(article["date"], card)
                    self.assertIn('loading="lazy"', card)
                    self.assertIn('<h3 class="text-size-medium blog text-color-80 text-letter-spacing-mobile-none">', card)
                self.assertEqual(normalize_article_recommendations(result, current_route), result)

    def test_replacement_preserves_surrounding_article_and_list_wrapper(self):
        source = (
            '<h1>Article to preserve</h1><p>Opening paragraph.</p>'
            '<div class="home_feature-2_list-wrapper"><h2>Recent Research</h2>'
            '<div role="list" class="home_feature-2_list w-dyn-items"><div>Old card</div></div>'
            '<a href="/research/">View more research</a></div><footer>Footer</footer>'
        )
        result = normalize_article_recommendations(source, "/blog/from-cad-to-camera-film-props/")
        prefix, suffix = source.split('<div>Old card</div>')
        self.assertTrue(result.startswith(prefix))
        self.assertTrue(result.endswith(suffix))
        self.assertNotIn("Old card", result)


    def test_camera_ready_cover_is_distinct_from_the_wide_link_preview(self):
        route = "/blog/what-makes-a-prop-camera-ready/"
        article = next(a for a in read_research_articles() if a["route"] == route)
        self.assertTrue(article["image"].endswith("/practical-lights-full-housings-1024.webp"))
        for path in [ROOT / "research/index.html", ROOT / "blog/how-props-are-made-australian-film/index.html"]:
            source = path.read_text(encoding="utf-8")
            card = re.search(rf'<a href="{route}" class="home_feature-2_item-link[^"]*">(.*?)</a>', source, re.S)
            self.assertIsNotNone(card, path)
            tag = re.search(r"<img\b[^>]*>", card.group(1)).group(0)
            self.assertIn('class="home_feature-2_image"', tag)
            self.assertIn('object-position: 50% 54%', tag)
            self.assertNotIn('data-research-cover', tag)
            for width in (480, 768, 1080):
                asset = f"assets/mosquito-bowl/production-light-bench-{width}.webp"
                self.assertIn(f"/{asset} {width}w", tag)
                self.assertTrue((ROOT / asset).is_file())

    def test_hand_picked_research_cards_use_each_article_share_image(self):
        images = {a["route"]: a["image"].removeprefix(SITE) for a in read_research_articles()}
        research = (ROOT / "research/index.html").read_text(encoding="utf-8")
        featured = re.search(r'<img\b[^>]*research_feature_featured-image[^>]*>', research).group(0)
        self.assertIn(f'src="{images["/blog/custom-fabrication-cost-australia/"]}"', featured)
        home = (ROOT / "index.html").read_text(encoding="utf-8")
        cards = re.findall(
            r'<a href="(/blog/[^"]+/)" class="home_feature-2_item-link[^"]*">\s*<div class="home_feature-2_image-wrapper">\s*<img\b[^>]*src="([^"]+)"',
            home,
        )
        self.assertTrue(cards)
        for route, src in cards:
            self.assertEqual(src, images[route], route)
        self.assertEqual(sync_research_card_images(home), home)

    def test_research_archive_lists_each_article_once_after_a_featured_image_change(self):
        source = (ROOT / "research/index.html").read_text(encoding="utf-8")
        stale = re.sub(
            r'(<img\b[^>]*research_feature_featured-image[^>]*src=")[^"]+',
            r"\1/assets/stale-cover-with-a-much-longer-file-name-than-the-current-one.webp",
            source,
            count=1,
        )
        stale = re.sub(
            r'(<img\b[^>]*src=")[^"]+("[^>]*research_feature_featured-image)',
            r"\1/assets/stale-cover-with-a-much-longer-file-name-than-the-current-one.webp\2",
            stale,
            count=1,
        )
        self.assertNotEqual(stale, source)
        result = normalize_research_archive(stale)
        routes = re.findall(r'href="(/blog/[^"]+/)" class="home_feature-2_item-link', result)
        self.assertEqual(len(routes), len(set(routes)))
        self.assertEqual(len(routes), len(read_research_articles()) - 1)
        self.assertEqual(normalize_research_archive(result), result)


if __name__ == "__main__":
    unittest.main()
