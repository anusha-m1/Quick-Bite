from django import forms

from .models import DiningTable, Order


class CheckoutForm(forms.Form):
    customer_name = forms.CharField(max_length=120, label='Your name')
    phone = forms.CharField(required=False, max_length=64, label='Phone number')

    def __init__(self, *args, table=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.table = table
        if table:
            self.fields['service_type'] = forms.ChoiceField(
                choices=((Order.ServiceType.DINE_IN, 'Dine in at Table ' + table.table_number),),
                initial=Order.ServiceType.DINE_IN,
                label='Order type',
            )
        else:
            self.fields['service_type'] = forms.ChoiceField(
                choices=Order.ServiceType.choices,
                initial=Order.ServiceType.DINE_IN,
                label='Order type',
            )
            self.fields['dining_table'] = forms.ModelChoiceField(
                queryset=DiningTable.objects.filter(is_active=True),
                required=False,
                empty_label='Choose a table',
                label='Dining table',
            )

    def clean(self):
        cleaned_data = super().clean()
        if not self.table and cleaned_data.get('service_type') == Order.ServiceType.DINE_IN:
            if not cleaned_data.get('dining_table'):
                self.add_error('dining_table', 'Choose a table for a dine-in order.')
        return cleaned_data
