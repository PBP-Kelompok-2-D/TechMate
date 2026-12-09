from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from .models import ArticleBookmark, ArticleFeedback, TroubleshootingArticle

BASE = '/api/v1/troubleshooting/articles/'


class TroubleshootingApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='naufal', password='pass12345')
        self.other = User.objects.create_user(username='rasya', password='pass12345')
        self.token = Token.objects.create(user=self.user)

        self.battery = TroubleshootingArticle.objects.create(
            title='Baterai HP Cepat Habis',
            slug='hp-baterai',
            device_type='HP',
            category='BATTERY',
            symptoms='Baterai drop cepat',
            causes='Degradasi sel',
            step_by_step_solution='Kalibrasi',
            recommendation='TECHNICIAN',
            difficulty='MEDIUM',
            estimated_cost_min=150000,
            estimated_cost_max=350000,
            when_to_replace='Jika bodi rusak',
            related_forum_keyword='baterai',
        )
        self.thermal = TroubleshootingArticle.objects.create(
            title='Laptop Overheat',
            slug='laptop-overheat',
            device_type='ALL',
            category='THERMAL',
            symptoms='Panas sekali',
            causes='Debu',
            step_by_step_solution='Bersihkan kipas',
            when_to_replace='Jika mainboard rusak',
        )

    def auth(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token.key}')

    def test_list_is_public(self):
        res = self.client.get(BASE)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data), 2)
        self.assertFalse(res.data[0]['is_bookmarked'])
        self.assertIn('category_label', res.data[0])

    def test_filter_device_includes_all(self):
        res = self.client.get(BASE, {'device': 'LAPTOP'})
        self.assertEqual([a['slug'] for a in res.data], ['laptop-overheat'])
        res = self.client.get(BASE, {'device': 'HP'})
        self.assertEqual(len(res.data), 2)

    def test_filter_category_and_query(self):
        res = self.client.get(BASE, {'category': 'BATTERY'})
        self.assertEqual([a['slug'] for a in res.data], ['hp-baterai'])
        res = self.client.get(BASE, {'q': 'kipas'})
        self.assertEqual(len(res.data), 0)
        res = self.client.get(BASE, {'q': 'debu'})
        self.assertEqual([a['slug'] for a in res.data], ['laptop-overheat'])

    def test_detail(self):
        res = self.client.get(f'{BASE}hp-baterai/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['related_forum_keyword'], 'baterai')
        self.assertEqual(res.data['stats']['total_reviews'], 0)
        self.assertIsNone(res.data['user_feedback'])
        self.assertEqual(self.client.get(f'{BASE}tidak-ada/').status_code, 404)

    def test_bookmark_requires_login(self):
        res = self.client.post(f'{BASE}hp-baterai/bookmark/')
        self.assertIn(res.status_code, (401, 403))

    def test_bookmark_toggle_and_filter(self):
        self.auth()
        res = self.client.post(f'{BASE}hp-baterai/bookmark/')
        self.assertTrue(res.data['is_bookmarked'])
        res = self.client.get(BASE, {'bookmarked': 'true'})
        self.assertEqual([a['slug'] for a in res.data], ['hp-baterai'])
        self.assertTrue(res.data[0]['is_bookmarked'])
        res = self.client.post(f'{BASE}hp-baterai/bookmark/')
        self.assertFalse(res.data['is_bookmarked'])
        self.assertFalse(ArticleBookmark.objects.exists())

    def test_feedback_create_update_delete(self):
        self.auth()
        url = f'{BASE}hp-baterai/feedback/'
        res = self.client.post(url, {'is_solved': True, 'actual_repair_cost': 200000,
                                     'comment': '<b>Ganti baterai</b> beres'}, format='json')
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data['comment'], 'Ganti baterai beres')

        res = self.client.post(url, {'is_solved': False, 'comment': 'Ternyata kambuh'}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(ArticleFeedback.objects.count(), 1)

        detail = self.client.get(f'{BASE}hp-baterai/').data
        self.assertEqual(detail['user_feedback']['comment'], 'Ternyata kambuh')
        self.assertTrue(detail['feedbacks'][0]['is_author'])
        self.assertEqual(detail['stats']['success_rate'], 0)

        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.delete(url).status_code, 404)

    def test_feedback_empty_comment_rejected(self):
        self.auth()
        res = self.client.post(f'{BASE}hp-baterai/feedback/', {'comment': '   '}, format='json')
        self.assertEqual(res.status_code, 400)

    def test_stats(self):
        ArticleFeedback.objects.create(article=self.battery, user=self.user, is_solved=True,
                                       actual_repair_cost=100000, comment='a')
        ArticleFeedback.objects.create(article=self.battery, user=self.other, is_solved=False,
                                       actual_repair_cost=300000, comment='b')
        stats = self.client.get(f'{BASE}hp-baterai/').data['stats']
        self.assertEqual(stats, {'total_reviews': 2, 'solved_count': 1,
                                 'success_rate': 50, 'avg_actual_cost': 200000})

    def test_helpful(self):
        res = self.client.post(f'{BASE}hp-baterai/helpful/')
        self.assertEqual(res.data['helpful_count'], 1)
