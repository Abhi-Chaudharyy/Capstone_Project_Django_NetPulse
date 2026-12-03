from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from .admin import DeviceAdmin
from .models import Device


def make_device(**kwargs):
    data = {
        "device_id": "T-001",
        "device_name": "Test Router",
        "device_type": "Router",
        "ip_address": "10.0.0.1",
        "location": "Chennai",
    }
    data.update(kwargs)
    return Device.objects.create(**data)


class DeviceModelTests(TestCase):
    def test_default_status_is_online(self):
        self.assertEqual(make_device().status, "Online")

    def test_created_at_is_set(self):
        self.assertIsNotNone(make_device().created_at)

    def test_device_id_is_unique(self):
        make_device()
        with self.assertRaises(IntegrityError):
            make_device(device_name="Duplicate")

    def test_str(self):
        self.assertEqual(str(make_device()), "T-001 - Test Router (Router)")


class DeviceAdminTests(TestCase):
    def test_device_registered(self):
        self.assertIn(Device, admin.site._registry)
        self.assertIsInstance(admin.site._registry[Device], DeviceAdmin)

    def test_admin_configuration(self):
        model_admin = admin.site._registry[Device]
        self.assertEqual(
            model_admin.list_display,
            ("device_id", "device_name", "device_type", "ip_address", "status", "location"),
        )
        self.assertEqual(model_admin.search_fields, ("device_id", "device_name", "ip_address"))
        self.assertEqual(model_admin.list_filter, ("device_type", "status"))
        self.assertEqual(model_admin.ordering, ("device_id",))

    def test_admin_pages_load_for_superuser(self):
        user = get_user_model().objects.create_superuser("admin", "a@example.com", "test-pass-123")
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("admin:devices_device_changelist")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:devices_device_add")).status_code, 200)


class DashboardViewTests(TestCase):
    def test_empty_dashboard_shows_zero(self):
        response = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(response.status_code, 200)
        for key in ("total_devices", "online_devices", "offline_devices", "location_count"):
            self.assertEqual(response.context[key], 0)
        self.assertContains(response, "No devices yet")

    def test_dashboard_counts(self):
        make_device(device_id="A", location="Chennai")
        make_device(device_id="B", location="Chennai", status="Offline")
        make_device(device_id="C", location="Mumbai")
        response = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(response.context["total_devices"], 3)
        self.assertEqual(response.context["online_devices"], 2)
        self.assertEqual(response.context["offline_devices"], 1)
        self.assertEqual(response.context["location_count"], 2)

    def test_add_device_link(self):
        response = self.client.get(reverse("devices:dashboard"))
        self.assertContains(response, reverse("admin:devices_device_add"))


class DeviceListViewTests(TestCase):
    def setUp(self):
        make_device(device_id="R-1", device_name="Core Router", device_type="Router",
                    ip_address="10.1.1.1", location="Chennai")
        make_device(device_id="S-1", device_name="Access Switch", device_type="Switch",
                    ip_address="10.2.2.2", location="Mumbai", status="Offline")
        make_device(device_id="V-1", device_name="App Server", device_type="Server",
                    ip_address="192.168.1.5", location="Bengaluru")
        self.url = reverse("devices:device_list")

    def ids(self, response):
        return sorted(d.device_id for d in response.context["devices"])

    def test_inventory_lists_all(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.ids(response), ["R-1", "S-1", "V-1"])
        self.assertContains(response, "192.168.1.5")
        self.assertContains(response, reverse("admin:devices_device_add"))

    def test_search_by_name_id_ip_location(self):
        self.assertEqual(self.ids(self.client.get(self.url, {"q": "router"})), ["R-1"])
        self.assertEqual(self.ids(self.client.get(self.url, {"q": "S-1"})), ["S-1"])
        self.assertEqual(self.ids(self.client.get(self.url, {"q": "192.168"})), ["V-1"])
        self.assertEqual(self.ids(self.client.get(self.url, {"q": "mumbai"})), ["S-1"])

    def test_filter_type_and_status(self):
        self.assertEqual(self.ids(self.client.get(self.url, {"device_type": "Switch"})), ["S-1"])
        self.assertEqual(self.ids(self.client.get(self.url, {"status": "Online"})), ["R-1", "V-1"])
        self.assertEqual(
            self.ids(self.client.get(self.url, {"device_type": "Server", "status": "Offline"})), []
        )

    def test_invalid_filter_values_ignored(self):
        response = self.client.get(self.url, {"device_type": "Bogus", "status": "<script>"})
        self.assertEqual(self.ids(response), ["R-1", "S-1", "V-1"])

    def test_filtered_empty_state(self):
        response = self.client.get(self.url, {"q": "nothing-matches"})
        self.assertContains(response, "No devices match the current filters.")

    def test_empty_inventory_state(self):
        Device.objects.all().delete()
        response = self.client.get(self.url)
        self.assertContains(response, "No devices in inventory yet.")

    def test_filters_do_not_modify_data(self):
        self.client.get(self.url, {"q": "router", "status": "Offline"})
        self.assertEqual(Device.objects.count(), 3)


class SeedDevicesCommandTests(TestCase):
    def run_seed(self):
        out = StringIO()
        call_command("seed_devices", stdout=out)
        return out.getvalue()

    def test_seed_fresh_database(self):
        output = self.run_seed()
        self.assertIn("Created: 15", output)
        self.assertEqual(Device.objects.count(), 15)
        self.assertEqual(Device.objects.filter(status="Online").count(), 11)
        self.assertEqual(Device.objects.filter(status="Offline").count(), 4)
        self.assertEqual(Device.objects.values("location").distinct().count(), 5)
        for device_type in ("Router", "Switch", "Server"):
            self.assertEqual(Device.objects.filter(device_type=device_type).count(), 5)

    def test_seed_is_idempotent(self):
        self.run_seed()
        output = self.run_seed()
        self.assertIn("Created: 0", output)
        self.assertIn("Already existing: 15", output)
        self.assertEqual(Device.objects.count(), 15)

    def test_seed_preserves_existing_records(self):
        learner = make_device(device_id="LEARNER-1", device_name="My Router", location="Pune")
        # Same ID as a seed record but different data: must not be overwritten.
        make_device(device_id="NP-RTR-001", device_name="Custom Name", location="Delhi", status="Offline")
        output = self.run_seed()
        self.assertIn("Created: 14", output)
        self.assertEqual(Device.objects.count(), 16)
        self.assertTrue(Device.objects.filter(pk=learner.pk, device_name="My Router").exists())
        kept = Device.objects.get(device_id="NP-RTR-001")
        self.assertEqual((kept.device_name, kept.location, kept.status), ("Custom Name", "Delhi", "Offline"))

    def test_dashboard_after_seed(self):
        self.run_seed()
        response = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(response.context["total_devices"], 15)
        self.assertEqual(response.context["online_devices"], 11)
        self.assertEqual(response.context["offline_devices"], 4)
        self.assertEqual(response.context["location_count"], 5)

    def test_inventory_filters_after_seed(self):
        self.run_seed()
        url = reverse("devices:device_list")
        self.assertEqual(len(self.client.get(url, {"status": "Offline"}).context["devices"]), 4)
        self.assertEqual(len(self.client.get(url, {"device_type": "Router"}).context["devices"]), 5)
        self.assertEqual(len(self.client.get(url, {"q": "Chennai"}).context["devices"]), 3)
