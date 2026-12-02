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
                    self.assertEqual(client.get(f'/api/orders/{order_id}').status_code, 401)
                    self.assertEqual(
                        client.patch(f'/api/orders/{order_id}/status?status=delivered').status_code, 401
                    )
                    registration = client.post('/api/auth/register', json={
                        'email': 'new-admin@example.com', 'password': 'LocalDemoPass456', 'role': 'admin',
                    })
                    self.assertEqual(registration.status_code, 403)

                    registration = client.post('/api/auth/register', json={
                        'email': 'new-driver@example.com', 'password': 'LocalDemoPass456', 'role': 'driver',
                    })
                    self.assertEqual(registration.status_code, 200, registration.text)
                    driver = client.post('/api/auth/login', json={
                        'email': 'new-driver@example.com', 'password': 'LocalDemoPass456',
                    })
                    driver_headers = {'Authorization': 'Bearer ' + driver.json()['access_token']}
                    self.assertEqual(client.get('/api/orders/', headers=driver_headers).json(), [])
                    self.assertEqual(client.get('/api/tracking/live').status_code, 401)
                    self.assertEqual(client.get('/api/tracking/live', headers=driver_headers).status_code, 403)
                    self.assertEqual(client.get(f'/api/orders/{order_id}', headers=driver_headers).status_code, 404)
                    self.assertEqual(
                        client.get(f'/api/orders/{order_id}/tracking', headers=driver_headers).status_code, 404
                    )
                    self.assertEqual(
                        client.patch(f'/api/orders/{order_id}/status?status=delivered',
                                     headers=driver_headers).status_code, 404
                    )
                    event = {'order_id': order_id, 'lat': 12.9, 'lon': 77.6, 'status': 'In Transit',
                             'transport_mode': 'road', 'message': 'Demo update', 'speed_kmh': 20, 'heading': 90}
                    self.assertEqual(client.post('/api/tracking/update', json=event).status_code, 401)
                    self.assertEqual(
                        client.post('/api/tracking/update', json=event, headers=driver_headers).status_code, 404
                    )
                    self.assertEqual(client.post('/api/tracking/update', json=event, headers=headers).status_code, 200)

                    from sqlalchemy import select
                    from app.database import AsyncSessionLocal
                    from app.models import Driver, Order

                    async def assign_driver():
                        async with AsyncSessionLocal.begin() as session:
                            assigned = await session.scalar(
                                select(Driver).where(Driver.user_id == driver.json()['user_id'])
                            )
                            order = await session.get(Order, order_id)
                            order.driver_id = assigned.id

                    client.portal.call(assign_driver)
                    self.assertEqual(client.get(f'/api/orders/{order_id}', headers=driver_headers).status_code, 200)
                    self.assertEqual(
                        client.post('/api/tracking/update', json=event, headers=driver_headers).status_code, 200
                    )
                    self.assertEqual(
                        client.patch(f'/api/orders/{order_id}/status?status=delivered',
                                     headers=driver_headers).status_code, 200
                    )
                    self.assertEqual(
                        client.get('/api/tracking/public/' + orders.json()[0]['tracking_id']).status_code, 200
                    )
            finally:
                if previous is None:
                    os.environ.pop('DATABASE_URL', None)
                else:
                    os.environ['DATABASE_URL'] = previous
