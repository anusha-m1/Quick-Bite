from decimal import Decimal

from django.core.management.base import BaseCommand

from store.models import Category, MenuItem


SAMPLE_MENU = {
    'Fresh bowls': [
        ('Paneer tikka bowl', 'Smoky paneer, herbed rice, crunchy greens, and mint yogurt.', '249.00', 'vegetarian'),
        ('Garden grain bowl', 'Roasted seasonal vegetables, quinoa, lemon, and tahini.', '219.00', 'vegan'),
    ],
    'Burgers': [
        ('House chicken burger', 'Crispy chicken, lettuce, pickled onion, and our house sauce.', '229.00', 'any'),
        ('Green garden burger', 'A spiced chickpea patty with greens and coriander yogurt.', '199.00', 'vegetarian'),
    ],
    'Pizza': [
        ('Margherita pizza', 'Tomato, mozzarella, basil, and a crisp stone-baked base.', '279.00', 'vegetarian'),
        ('Roasted veggie pizza', 'Peppers, mushrooms, olives, and slow-roasted tomato.', '299.00', 'vegan'),
    ],
    'Sides & drinks': [
        ('Masala fries', 'Golden fries tossed with our warm house spice blend.', '119.00', 'vegan'),
        ('Mango lassi', 'A cool, creamy mango yogurt drink.', '99.00', 'vegetarian'),
    ],
}


class Command(BaseCommand):
    help = 'Add the sample Quick Bite menu without duplicating existing items.'

    def handle(self, *args, **options):
        created_count = 0
        for category_name, dishes in SAMPLE_MENU.items():
            category, _ = Category.objects.get_or_create(name=category_name)
            for name, description, price, dietary_type in dishes:
                _, created = MenuItem.objects.get_or_create(
                    name=name,
                    defaults={
                        'category': category,
                        'description': description,
                        'price': Decimal(price),
                        'dietary_type': dietary_type,
                    },
                )
                created_count += int(created)
        self.stdout.write(self.style.SUCCESS(f'Quick Bite menu ready. Added {created_count} new dishes.'))
