from django.core.management.base import BaseCommand

from devices.models import Device

# 5 Router / 5 Switch / 5 Server, 5 locations, 11 Online / 4 Offline.
SEED_DEVICES = [
    {"device_id": "NP-RTR-001", "device_name": "Chennai Core Router", "device_type": "Router", "ip_address": "10.10.1.1", "status": "Online", "location": "Chennai"},
    {"device_id": "NP-RTR-002", "device_name": "Bengaluru Edge Router", "device_type": "Router", "ip_address": "10.20.1.1", "status": "Online", "location": "Bengaluru"},
    {"device_id": "NP-RTR-003", "device_name": "Hyderabad WAN Router", "device_type": "Router", "ip_address": "10.30.1.1", "status": "Offline", "location": "Hyderabad"},
    {"device_id": "NP-RTR-004", "device_name": "Coimbatore Branch Router", "device_type": "Router", "ip_address": "10.40.1.1", "status": "Online", "location": "Coimbatore"},
    {"device_id": "NP-RTR-005", "device_name": "Mumbai Internet Gateway", "device_type": "Router", "ip_address": "10.50.1.1", "status": "Online", "location": "Mumbai"},
    {"device_id": "NP-SW-001", "device_name": "Chennai Access Switch", "device_type": "Switch", "ip_address": "10.10.2.10", "status": "Online", "location": "Chennai"},
    {"device_id": "NP-SW-002", "device_name": "Bengaluru Distribution Switch", "device_type": "Switch", "ip_address": "10.20.2.10", "status": "Online", "location": "Bengaluru"},
    {"device_id": "NP-SW-003", "device_name": "Hyderabad Floor Switch", "device_type": "Switch", "ip_address": "10.30.2.10", "status": "Online", "location": "Hyderabad"},
    {"device_id": "NP-SW-004", "device_name": "Coimbatore Access Switch", "device_type": "Switch", "ip_address": "10.40.2.10", "status": "Offline", "location": "Coimbatore"},
    {"device_id": "NP-SW-005", "device_name": "Mumbai Core Switch", "device_type": "Switch", "ip_address": "10.50.2.10", "status": "Online", "location": "Mumbai"},
    {"device_id": "NP-SRV-001", "device_name": "Chennai App Server", "device_type": "Server", "ip_address": "192.168.10.20", "status": "Online", "location": "Chennai"},
    {"device_id": "NP-SRV-002", "device_name": "Bengaluru Database Server", "device_type": "Server", "ip_address": "192.168.20.20", "status": "Online", "location": "Bengaluru"},
    {"device_id": "NP-SRV-003", "device_name": "Hyderabad Monitoring Server", "device_type": "Server", "ip_address": "192.168.30.20", "status": "Offline", "location": "Hyderabad"},
    {"device_id": "NP-SRV-004", "device_name": "Coimbatore File Server", "device_type": "Server", "ip_address": "192.168.40.20", "status": "Online", "location": "Coimbatore"},
    {"device_id": "NP-SRV-005", "device_name": "Mumbai Backup Server", "device_type": "Server", "ip_address": "172.16.50.20", "status": "Offline", "location": "Mumbai"},
]


class Command(BaseCommand):
    help = "Seed 15 NetPulse demo devices (idempotent; never modifies existing records)."

    def handle(self, *args, **options):
        created_count = 0
        existing_count = 0
        for data in SEED_DEVICES:
            defaults = {k: v for k, v in data.items() if k != "device_id"}
            _, created = Device.objects.get_or_create(device_id=data["device_id"], defaults=defaults)
            if created:
                created_count += 1
            else:
                existing_count += 1

        self.stdout.write(self.style.SUCCESS(f"Created: {created_count}"))
        self.stdout.write(f"Already existing: {existing_count}")
        self.stdout.write(f"Current total devices: {Device.objects.count()}")
