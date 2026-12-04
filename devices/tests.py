from io import StringIO

from django.test import TestCase
from django.db import IntegrityError, transaction

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse

from .admin import DeviceAdmin
from .models import Device
from .management.commands.seed_devices import DEVICES


class DeviceModelTests(TestCase):
    def make_device(self, **overrides):
        values = {
            'device_id': 'RTR-001',
            'device_name': 'Core Router',
            'device_type': Device.DeviceType.ROUTER,
            'ip_address': '192.0.2.10',
            'location': 'Data Center',
        }
        values.update(overrides)
        return Device.objects.create(**values)

    def test_status_defaults_to_online(self):
        device = self.make_device()

        self.assertEqual(device.status, Device.Status.ONLINE)

    def test_device_id_is_unique(self):
        self.make_device()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.make_device(device_name='Duplicate ID')

    def test_string_representation_includes_id_and_name(self):
        device = self.make_device()

        self.assertEqual(str(device), 'RTR-001 - Core Router')


class DeviceAdminTests(TestCase):
    def test_device_is_registered_with_expected_admin_options(self):
        self.assertTrue(admin.site.is_registered(Device))
        registered_admin = admin.site._registry[Device]

        self.assertIsInstance(registered_admin, DeviceAdmin)
        self.assertEqual(
            registered_admin.list_display,
            (
                'device_id',
                'device_name',
                'device_type',
                'ip_address',
                'status',
                'location',
            ),
        )
        self.assertEqual(
            registered_admin.search_fields,
            ('device_id', 'device_name', 'ip_address'),
        )
        self.assertEqual(registered_admin.list_filter, ('device_type', 'status'))
        self.assertEqual(registered_admin.ordering, ('device_id',))


class DeviceFrontendTests(TestCase):
    def setUp(self):
        self.router = Device.objects.create(
            device_id='RTR-201',
            device_name='Core Router',
            device_type=Device.DeviceType.ROUTER,
            ip_address='192.0.2.21',
            status=Device.Status.ONLINE,
            location='North Campus',
        )
        self.server = Device.objects.create(
            device_id='SRV-202',
            device_name='Backup Server',
            device_type=Device.DeviceType.SERVER,
            ip_address='198.51.100.22',
            status=Device.Status.OFFLINE,
            location='South Campus',
        )

    def test_dashboard_shows_orm_device_and_location_counts(self):
        response = self.client.get(reverse('devices:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_devices'], 2)
        self.assertEqual(response.context['online_devices'], 1)
        self.assertEqual(response.context['offline_devices'], 1)
        self.assertEqual(response.context['location_count'], 2)

    def test_inventory_lists_device_fields_and_admin_add_link(self):
        response = self.client.get(reverse('devices:device-list'))
        content = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.router.device_id)
        self.assertContains(response, self.router.device_name)
        self.assertContains(response, self.router.ip_address)
        self.assertContains(response, self.router.location)
        self.assertContains(response, self.router.get_device_type_display())
        self.assertContains(response, self.router.get_status_display())
        self.assertContains(response, self.router.created_at.strftime('%b'))
        self.assertIn(
            f'href="{reverse("admin:devices_device_add")}"',
            content,
        )

    def test_search_matches_name_id_ip_and_location(self):
        for search_term in (
            'Backup Server',
            'SRV-202',
            '198.51.100.22',
            'South Campus',
        ):
            with self.subTest(search_term=search_term):
                response = self.client.get(
                    reverse('devices:device-list'),
                    {'search': search_term},
                )

                self.assertEqual(
                    list(response.context['devices']),
                    [self.server],
                )

    def test_type_and_status_filters_can_be_combined(self):
        response = self.client.get(
            reverse('devices:device-list'),
            {
                'device_type': Device.DeviceType.SERVER,
                'status': Device.Status.OFFLINE,
            },
        )

        self.assertEqual(list(response.context['devices']), [self.server])
        self.assertEqual(response.context['selected_device_type'], 'Server')
        self.assertEqual(response.context['selected_status'], 'Offline')

    def test_invalid_filter_choices_are_ignored_and_empty_inventory_has_state(self):
        invalid_response = self.client.get(
            reverse('devices:device-list'),
            {'device_type': 'unknown', 'status': 'unknown'},
        )
        self.assertEqual(invalid_response.context['devices'].count(), 2)
        self.assertEqual(invalid_response.context['selected_device_type'], '')
        self.assertEqual(invalid_response.context['selected_status'], '')

        Device.objects.all().delete()
        empty_response = self.client.get(reverse('devices:device-list'))

        self.assertEqual(empty_response.status_code, 200)
        self.assertContains(empty_response, 'No devices found')
        self.assertContains(empty_response, 'Your inventory is empty')

    def test_admin_search_and_type_status_filters(self):
        admin_user = get_user_model().objects.create_superuser(
            username='admin-test',
            email='admin@example.test',
            password='test-password-only',
        )
        self.client.force_login(admin_user)

        search_response = self.client.get(
            reverse('admin:devices_device_changelist'),
            {'q': self.server.device_id},
        )
        self.assertEqual(search_response.status_code, 200)
        self.assertEqual(
            list(search_response.context['cl'].result_list),
            [self.server],
        )

        filtered_response = self.client.get(
            reverse('admin:devices_device_changelist'),
            {
                'device_type__exact': Device.DeviceType.SERVER,
                'status__exact': Device.Status.OFFLINE,
            },
        )
        self.assertEqual(filtered_response.status_code, 200)
        self.assertEqual(
            list(filtered_response.context['cl'].result_list),
            [self.server],
        )


class SeedDevicesCommandTests(TestCase):
    def run_seed_command(self):
        output = StringIO()
        call_command('seed_devices', stdout=output)
        return output.getvalue()

    def test_seed_creates_expected_devices_counts_and_filterable_values(self):
        output = self.run_seed_command()

        self.assertIn('Created: 15', output)
        self.assertIn('Existing: 0', output)
        self.assertIn('Current total: 15', output)
        self.assertEqual(Device.objects.count(), 15)
        self.assertEqual(
            Device.objects.filter(status=Device.Status.ONLINE).count(),
            11,
        )
        self.assertEqual(
            Device.objects.filter(status=Device.Status.OFFLINE).count(),
            4,
        )
        self.assertEqual(
            Device.objects.values('location').distinct().count(),
            5,
        )
        self.assertEqual(
            Device.objects.filter(device_type=Device.DeviceType.ROUTER).count(),
            5,
        )
        self.assertEqual(
            Device.objects.filter(device_type=Device.DeviceType.SWITCH).count(),
            5,
        )
        self.assertEqual(
            Device.objects.filter(device_type=Device.DeviceType.SERVER).count(),
            5,
        )
        self.assertEqual(
            Device.objects.filter(location='Chennai').count(),
            3,
        )
        self.assertEqual(
            Device.objects.filter(device_name__icontains='server').count(),
            5,
        )

    def test_seed_is_idempotent(self):
        first_output = self.run_seed_command()
        second_output = self.run_seed_command()

        self.assertIn('Created: 15', first_output)
        self.assertIn('Existing: 0', first_output)
        self.assertIn('Created: 0', second_output)
        self.assertIn('Existing: 15', second_output)
        self.assertEqual(Device.objects.count(), 15)

    def test_seed_preserves_existing_seeded_and_learner_records(self):
        seeded_record = Device.objects.create(
            device_id='RTR-CHN-001',
            device_name='Learner Customized Router',
            device_type=Device.DeviceType.ROUTER,
            ip_address='172.20.8.8',
            status=Device.Status.OFFLINE,
            location='Learner Lab',
        )
        learner_record = Device.objects.create(
            device_id='LAB-CUSTOM-900',
            device_name='Learner Lab Switch',
            device_type=Device.DeviceType.SWITCH,
            ip_address='172.20.9.9',
            status=Device.Status.ONLINE,
            location='Learner Lab',
        )

        output = self.run_seed_command()

        self.assertIn('Created: 14', output)
        self.assertIn('Existing: 1', output)
        self.assertIn('Current total: 16', output)
        seeded_record.refresh_from_db()
        learner_record.refresh_from_db()
        self.assertEqual(seeded_record.device_name, 'Learner Customized Router')
        self.assertEqual(seeded_record.ip_address, '172.20.8.8')
        self.assertEqual(seeded_record.status, Device.Status.OFFLINE)
        self.assertEqual(seeded_record.location, 'Learner Lab')
        self.assertEqual(learner_record.device_name, 'Learner Lab Switch')
        self.assertEqual(learner_record.location, 'Learner Lab')
        self.assertEqual(
            Device.objects.filter(device_id__in=[d['device_id'] for d in DEVICES]).count(),
            15,
        )
