from django.core.management.base import BaseCommand

from devices.models import Device


DEVICES = (
    {
        'device_id': 'RTR-CHN-001',
        'device_name': 'Chennai Core Router',
        'device_type': Device.DeviceType.ROUTER,
        'ip_address': '10.40.1.1',
        'status': Device.Status.ONLINE,
        'location': 'Chennai',
    },
    {
        'device_id': 'RTR-BLR-002',
        'device_name': 'Bengaluru Edge Router',
        'device_type': Device.DeviceType.ROUTER,
        'ip_address': '10.40.2.1',
        'status': Device.Status.ONLINE,
        'location': 'Bengaluru',
    },
    {
        'device_id': 'RTR-HYD-003',
        'device_name': 'Hyderabad Distribution Router',
        'device_type': Device.DeviceType.ROUTER,
        'ip_address': '10.40.3.1',
        'status': Device.Status.OFFLINE,
        'location': 'Hyderabad',
    },
    {
        'device_id': 'RTR-CBE-004',
        'device_name': 'Coimbatore Branch Router',
        'device_type': Device.DeviceType.ROUTER,
        'ip_address': '10.40.4.1',
        'status': Device.Status.ONLINE,
        'location': 'Coimbatore',
    },
    {
        'device_id': 'RTR-MUM-005',
        'device_name': 'Mumbai Gateway Router',
        'device_type': Device.DeviceType.ROUTER,
        'ip_address': '10.40.5.1',
        'status': Device.Status.ONLINE,
        'location': 'Mumbai',
    },
    {
        'device_id': 'SWT-CHN-006',
        'device_name': 'Chennai Access Switch',
        'device_type': Device.DeviceType.SWITCH,
        'ip_address': '10.40.1.11',
        'status': Device.Status.ONLINE,
        'location': 'Chennai',
    },
    {
        'device_id': 'SWT-BLR-007',
        'device_name': 'Bengaluru Core Switch',
        'device_type': Device.DeviceType.SWITCH,
        'ip_address': '10.40.2.11',
        'status': Device.Status.OFFLINE,
        'location': 'Bengaluru',
    },
    {
        'device_id': 'SWT-HYD-008',
        'device_name': 'Hyderabad Access Switch',
        'device_type': Device.DeviceType.SWITCH,
        'ip_address': '10.40.3.11',
        'status': Device.Status.ONLINE,
        'location': 'Hyderabad',
    },
    {
        'device_id': 'SWT-CBE-009',
        'device_name': 'Coimbatore Distribution Switch',
        'device_type': Device.DeviceType.SWITCH,
        'ip_address': '10.40.4.11',
        'status': Device.Status.ONLINE,
        'location': 'Coimbatore',
    },
    {
        'device_id': 'SWT-MUM-010',
        'device_name': 'Mumbai Access Switch',
        'device_type': Device.DeviceType.SWITCH,
        'ip_address': '10.40.5.11',
        'status': Device.Status.ONLINE,
        'location': 'Mumbai',
    },
    {
        'device_id': 'SRV-CHN-011',
        'device_name': 'Chennai Monitoring Server',
        'device_type': Device.DeviceType.SERVER,
        'ip_address': '10.40.1.21',
        'status': Device.Status.ONLINE,
        'location': 'Chennai',
    },
    {
        'device_id': 'SRV-BLR-012',
        'device_name': 'Bengaluru Metrics Server',
        'device_type': Device.DeviceType.SERVER,
        'ip_address': '10.40.2.21',
        'status': Device.Status.ONLINE,
        'location': 'Bengaluru',
    },
    {
        'device_id': 'SRV-HYD-013',
        'device_name': 'Hyderabad Log Server',
        'device_type': Device.DeviceType.SERVER,
        'ip_address': '10.40.3.21',
        'status': Device.Status.OFFLINE,
        'location': 'Hyderabad',
    },
    {
        'device_id': 'SRV-CBE-014',
        'device_name': 'Coimbatore Backup Server',
        'device_type': Device.DeviceType.SERVER,
        'ip_address': '10.40.4.21',
        'status': Device.Status.OFFLINE,
        'location': 'Coimbatore',
    },
    {
        'device_id': 'SRV-MUM-015',
        'device_name': 'Mumbai Application Server',
        'device_type': Device.DeviceType.SERVER,
        'ip_address': '10.40.5.21',
        'status': Device.Status.ONLINE,
        'location': 'Mumbai',
    },
)


class Command(BaseCommand):
    help = 'Add the predefined NetPulse devices without changing existing records.'

    def handle(self, *args, **options):
        created_count = 0
        existing_count = 0

        for device in DEVICES:
            _, created = Device.objects.get_or_create(
                device_id=device['device_id'],
                defaults={
                    key: value
                    for key, value in device.items()
                    if key != 'device_id'
                },
            )
            if created:
                created_count += 1
            else:
                existing_count += 1

        self.stdout.write(f'Created: {created_count}')
        self.stdout.write(f'Existing: {existing_count}')
        self.stdout.write(f'Current total: {Device.objects.count()}')
