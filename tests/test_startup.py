"""Use separate interpreters so each startup reads a fresh environment."""
import os
import secrets
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class StartupTests(unittest.TestCase):
    def test_non_demo_startup(self):
        with tempfile.TemporaryDirectory() as folder:
            env = dict(os.environ, TRACKSY_DEMO="false", SECRET_KEY="short",
                       DATABASE_URL=f"sqlite+aiosqlite:///{Path(folder) / 'app.db'}")
            script = """
from fastapi.testclient import TestClient
from app.main import app
with TestClient(app) as client:
    assert client.get('/health/ready').status_code == 200
    page = client.get('/login').text
    assert 'Demo Roles' not in page and 'tracksy2024' not in page
    assert 'Simulate Disruption' not in client.get('/admin/dashboard').text
    account = dict(email='worker@example.org', password='fixture-password')
    for role in ('admin', 'driver', 'supplier'):
        assert client.post('/api/auth/register', json=account | dict(role=role)).status_code == 403
    assert client.post('/api/auth/register', json=account).status_code == 200
    assert client.post('/api/auth/login', json=account).status_code == 200
"""
            def run(code):
                return subprocess.run([sys.executable, "-c", code], capture_output=True,
                                      text=True, env=env, timeout=45)
            weak = run(script)
            self.assertNotEqual(weak.returncode, 0)
            self.assertIn("persistent SECRET_KEY", weak.stderr)
            env["SECRET_KEY"] = secrets.token_urlsafe(48)
            normal = run(script)
            self.assertEqual(normal.returncode, 0, normal.stderr)
            env.update(TRACKSY_DEMO="true", DATABASE_URL=f"sqlite+aiosqlite:///{Path(folder) / 'demo.db'}")
            seed = run("import asyncio; from app.seed import seed_data; asyncio.run(seed_data())")
            self.assertEqual(seed.returncode, 0, seed.stderr)
            env["TRACKSY_DEMO"] = "false"
            reused = run(script)
            self.assertNotEqual(reused.returncode, 0)
            self.assertIn("Demo accounts detected", reused.stderr)
