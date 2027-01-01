from io import BytesIO

import qrcode
from django.conf import settings
from django.core.files.base import ContentFile
from django.urls import reverse
from django.utils.text import slugify


def generate_table_qr(table):
    relative_url = reverse('table_menu', kwargs={'public_token': table.public_token})
    target_url = f'{settings.PUBLIC_BASE_URL}{relative_url}'
    image = qrcode.make(target_url)
    buffer = BytesIO()
    image.save(buffer, format='PNG')
    filename = f'table-{slugify(table.table_number)}-{str(table.public_token)[:8]}.png'
    table.qr_code.save(filename, ContentFile(buffer.getvalue()), save=False)
    table.save(update_fields=('qr_code',))
    return table.qr_code
