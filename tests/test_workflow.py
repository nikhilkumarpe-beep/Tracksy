import os
import tempfile
import unittest

from fastapi.testclient import TestClient


class TracksyWorkflowTest(unittest.TestCase):
    def test_seed_login_orders_and_tracking(self):
        with tempfile.TemporaryDirectory() as directory:
            previous = os.environ.get('DATABASE_URL')
            os.environ['DATABASE_URL'] = f'sqlite+aiosqlite:///{directory}/tracksy.db'
            try:
                from app.main import app
                from app.seed import seed_data

                with TestClient(app) as client:
                    client.portal.call(seed_data)
                    self.assertEqual(client.get('/login').status_code, 200)
                    login = client.post('/api/auth/login', json={
                        'email': 'admin@tracksy.io', 'password': 'tracksy2024'
                    })
                    self.assertEqual(login.status_code, 200, login.text)
                    headers = {'Authorization': 'Bearer ' + login.json()['access_token']}
                    self.assertEqual(client.get('/api/auth/me', headers=headers).status_code, 200)
                    orders = client.get('/api/orders/', headers=headers)
                    self.assertEqual(orders.status_code, 200, orders.text)
                    self.assertTrue(orders.json())
                    order_id = orders.json()[0]['id']
                    history = client.get(f'/api/orders/{order_id}/tracking', headers=headers)
                    self.assertEqual(history.status_code, 200, history.text)
            finally:
                if previous is None:
                    os.environ.pop('DATABASE_URL', None)
                else:
                    os.environ['DATABASE_URL'] = previous
