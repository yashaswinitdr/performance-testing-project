"""
Locust load test script for a public demo e-commerce site (demoblaze.com).

demoblaze.com is a site that Toolsqa/Demoblaze publish specifically for QA/test
automation and API-testing practice (used widely in test-automation courses),
which is why it was chosen as a safe public target for this exercise instead of
a production or unrelated third-party site.

Simulated user journey (weighted so "browsing" dominates, like real traffic):
  1. View product catalog   -> GET  /entries
  2. View a single product  -> POST /view
  3. Log in                 -> POST /login
  4. Add item to cart       -> POST /addtocart

Run (headless, 10 users, spawn 2/sec, for 5 minutes):
  locust -f locustfile.py --headless -u 10 -r 2 -t 5m \
      --csv=results/demoblaze --html=results/report.html
"""

import random

from locust import HttpUser, task, between


PRODUCT_IDS = list(range(1, 12))  # demoblaze catalog uses ids 1-11


class DemoblazeUser(HttpUser):
    host = "https://api.demoblaze.com"
    wait_time = between(1, 3)  # think-time between actions, like a real user

    def on_start(self):
        self.username = f"loadtest_{random.randint(1, 1_000_000)}"
        self.password = "not-a-real-password"

    @task(4)
    def view_product_catalog(self):
        with self.client.get("/entries", name="/entries [list products]", catch_response=True) as resp:
            if resp.status_code != 200:
                resp.failure(f"unexpected status {resp.status_code}")

    @task(3)
    def view_single_product(self):
        product_id = random.choice(PRODUCT_IDS)
        payload = {"id": str(product_id)}
        with self.client.post(
            "/view", json=payload, name="/view [product detail]", catch_response=True
        ) as resp:
            if resp.status_code != 200:
                resp.failure(f"unexpected status {resp.status_code}")

    @task(2)
    def login(self):
        payload = {"username": self.username, "password": self.password}
        with self.client.post(
            "/login", json=payload, name="/login", catch_response=True
        ) as resp:
            # Demoblaze returns HTTP 200 with an errorMessage body for invalid
            # creds rather than a 4xx status, so we only flag transport/server
            # failures, not "user does not exist" business-logic responses.
            if resp.status_code != 200:
                resp.failure(f"unexpected status {resp.status_code}")

    @task(1)
    def add_to_cart(self):
        product_id = random.choice(PRODUCT_IDS)
        payload = {"id": f"{self.username}-{product_id}", "cookie": None, "prod_id": product_id}
        with self.client.post(
            "/addtocart", json=payload, name="/addtocart", catch_response=True
        ) as resp:
            if resp.status_code != 200:
                resp.failure(f"unexpected status {resp.status_code}")
