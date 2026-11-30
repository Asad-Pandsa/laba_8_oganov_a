from urllib.parse import quote

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

from .models import Blog


User = get_user_model()


class ArtistCatalogueTests(TestCase):
    def test_homepage_lists_seeded_artists_and_photos(self):
        response = self.client.get(reverse("blog:list"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "blog/blog_list.html")
        for title, image in (
            ("Винсент ван Гог: жизнь и творчество", "Ван Гог.jpg"),
            ("Леонардо да Винчи: художник и изобретатель", "Леонардо да Винчи.jpg"),
            ("Микеланджело: мастер эпохи Возрождения", "Микеланджело.jpg"),
        ):
            with self.subTest(title=title):
                self.assertContains(response, title)
                self.assertContains(response, f"/static/{quote(image)}")
                self.assertIsNotNone(finders.find(image))

    def test_artist_detail_increments_view_count(self):
        artist = Blog.objects.get(title="Винсент ван Гог: жизнь и творчество")

        response = self.client.get(reverse("blog:detail", args=[artist.pk]))

        artist.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, artist.content)
        self.assertEqual(artist.likes, 1)

    def test_missing_artist_returns_404(self):
        response = self.client.get(reverse("blog:detail", args=[99999]))

        self.assertEqual(response.status_code, 404)


class ArtistCatalogueCrudTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="editor",
            password="StrongPassword!42",
        )
        self.artist = Blog.objects.get(title="Микеланджело: мастер эпохи Возрождения")
        self.client.force_login(self.user)

    def test_create_artist_article(self):
        response = self.client.post(
            reverse("blog:create"),
            {
                "title": "Новая статья",
                "content": "Описание нового художника",
                "image": "",
            },
        )

        self.assertRedirects(response, reverse("blog:list"))
        self.assertTrue(Blog.objects.filter(title="Новая статья").exists())

    def test_update_artist_article(self):
        response = self.client.post(
            reverse("blog:update", args=[self.artist.pk]),
            {
                "title": "Обновленная статья",
                "content": "Обновленное описание",
                "image": "",
            },
        )

        self.assertRedirects(response, reverse("blog:detail", args=[self.artist.pk]))
        self.artist.refresh_from_db()
        self.assertEqual(self.artist.title, "Обновленная статья")

    def test_delete_artist_requires_confirmation_post(self):
        url = reverse("blog:delete", args=[self.artist.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Blog.objects.filter(pk=self.artist.pk).exists())

        response = self.client.post(url)

        self.assertRedirects(response, reverse("blog:list"))
        self.assertFalse(Blog.objects.filter(pk=self.artist.pk).exists())

    def test_anonymous_user_cannot_create_artist_article(self):
        self.client.logout()

        response = self.client.get(reverse("blog:create"))

        self.assertRedirects(
            response,
            f"{reverse('users:login')}?next={reverse('blog:create')}",
        )

    def test_invalid_artist_article_is_not_saved(self):
        initial_count = Blog.objects.count()

        response = self.client.post(
            reverse("blog:create"),
            {"title": "", "content": "", "image": ""},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        self.assertEqual(Blog.objects.count(), initial_count)
