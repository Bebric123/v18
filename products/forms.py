from django import forms

from .models import Orders, Products


class LoginForm(forms.Form):
    login = forms.CharField(label='Логин', max_length=50)
    password = forms.CharField(label='Пароль', max_length=50, widget=forms.PasswordInput)


class ProductForm(forms.ModelForm):
    image_file = forms.ImageField(label='Фото товара', required=False)

    class Meta:
        model = Products
        fields = [
            'article',
            'name_product',
            'category',
            'desc',
            'manufacturer',
            'supplier',
            'price',
            'unit',
            'qty_werehouse',
            'sale',
        ]
        widgets = {
            'price': forms.NumberInput(attrs={'min': '0', 'step': '0.01', 'placeholder': '0.00'}),
            'qty_werehouse': forms.NumberInput(attrs={'min': '0', 'step': '1', 'placeholder': '0'}),
            'sale': forms.NumberInput(attrs={'min': '0', 'max': '100', 'step': '1', 'placeholder': '0'}),
        }

    def clean_price(self):
        price = self.cleaned_data.get('price')
        if price is None:
            return price
        if price < 0:
            raise forms.ValidationError('Цена не может быть отрицательной.')
        return price

    def clean_qty_werehouse(self):
        qty = self.cleaned_data.get('qty_werehouse')
        if qty is None:
            return qty
        if qty < 0:
            raise forms.ValidationError('Количество на складе не может быть отрицательным.')
        return qty

    def clean_sale(self):
        sale = self.cleaned_data.get('sale')
        if sale is None:
            return sale
        if sale < 0 or sale > 100:
            raise forms.ValidationError('Скидка должна быть в диапазоне 0–100.')
        return sale


class OrderForm(forms.ModelForm):
    class Meta:
        model = Orders
        fields = [
            'code_order',
            'status',
            'adress_v',
            'date_order',
            'date_v',
            'user',
        ]
        widgets = {
            'date_order': forms.DateInput(attrs={'type': 'date'}),
            'date_v': forms.DateInput(attrs={'type': 'date'}),
        }

    def clean_code_order(self):
        code_order = (self.cleaned_data.get('code_order') or '').strip()
        if not code_order:
            raise forms.ValidationError('Код заказа обязателен.')
        return code_order