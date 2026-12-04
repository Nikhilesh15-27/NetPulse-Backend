from django.db.models import Q
from django.shortcuts import render
from django.urls import reverse

from .models import Device


def dashboard(request):
    context = {
        'total_devices': Device.objects.count(),
        'online_devices': Device.objects.filter(status=Device.Status.ONLINE).count(),
        'offline_devices': Device.objects.filter(status=Device.Status.OFFLINE).count(),
        'location_count': (
            Device.objects.values('location').distinct().count()
        ),
    }
    return render(request, 'devices/dashboard.html', context)


def device_list(request):
    search = request.GET.get('search', '').strip()
    device_type = request.GET.get('device_type', '').strip()
    status = request.GET.get('status', '').strip()

    devices = Device.objects.all()
    if search:
        devices = devices.filter(
            Q(device_name__icontains=search)
            | Q(device_id__icontains=search)
            | Q(ip_address__icontains=search)
            | Q(location__icontains=search)
        )
    if device_type in Device.DeviceType.values:
        devices = devices.filter(device_type=device_type)
    else:
        device_type = ''
    if status in Device.Status.values:
        devices = devices.filter(status=status)
    else:
        status = ''

    context = {
        'devices': devices.order_by('device_id'),
        'search': search,
        'selected_device_type': device_type,
        'selected_status': status,
        'device_types': Device.DeviceType.choices,
        'statuses': Device.Status.choices,
        'admin_add_url': reverse('admin:devices_device_add'),
    }
    return render(request, 'devices/device_list.html', context)
