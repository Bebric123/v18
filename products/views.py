import os
import secrets
import string
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import (
    BooleanField,
    Case,
    DecimalField,
    ExpressionWrapper,
    F,
    Q,
    When,
    Value,
)
from django.db.models.functions import Coalesce
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.text import slugify
from django.views import View
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .forms import LoginForm, OrderForm, ProductForm
from .models import Category, Orders, OrderStatus, Products, Users


def _normalize_role(role_name: str) -> str:
    return (role_name or '').strip().lower()


def _role_matches(role_name: str, allowed_roles: list[str]) -> bool:
    normalized = _normalize_role(role_name)
    allowed_normalized = {_normalize_role(r) for r in (allowed_roles or [])}
    if normalized in allowed_normalized:
        return True

    synonyms = {
        'admin': {'administrator', 'администратор', 'admin', 'админ'},
        'manager': {'manager', 'менеджер'},
        'client': {'client', 'клиент', 'покупатель'},
        'guest': {'guest', 'гость'},
    }
    for key, values in synonyms.items():
        if normalized in values and any(_normalize_role(r) in values for r in allowed_roles):
            return True
    return False


def _get_user_context(request):
    return {
        'current_user_name': request.session.get('user_name', ''),
        'current_role_name': request.session.get('role_name', 'Гость') if 'user_id' in request.session else 'Гость',
        'is_authenticated': 'user_id' in request.session,
    }


class RoleRequiredMixin:
    allowed_roles: list[str] = []

    def dispatch(self, request, *args, **kwargs):
        if 'user_id' not in request.session:
            messages.error(request, 'Требуется вход в систему.')
            return redirect('login')

        role = request.session.get('role_name', '')
        if not _role_matches(role, self.allowed_roles):
            messages.error(request, f'Недостаточно прав. Ваша роль: {role}')
            return redirect('products_list')

        return super().dispatch(request, *args, **kwargs)

    
class LoginView(View):
    template_name = 'login.html'

    def get(self, request):
        if 'user_id' in request.session:
            return redirect('products_list')
        return render(request, self.template_name, {'form': LoginForm()})

    def post(self, request):
        form = LoginForm(request.POST)
        if form.is_valid():
            login = form.cleaned_data['login']
            password = form.cleaned_data['password']
            try:
                user = Users.objects.select_related('role').get(login=login, password=password)
                request.session['user_id'] = user.id
                request.session['user_name'] = user.full_name
                request.session['role_name'] = user.role.role_name if user.role else ""
                messages.success(request, f'Здравствуйте, {user.full_name}')
                return redirect('products_list')
            except Users.DoesNotExist:
                messages.error(request, "Неверный логин или пароль.")
        return render(request, self.template_name, {'form': form})


class LogoutView(View):
    def get(self, request):
        request.session.flush()
        messages.success(request, 'Вы вышли из системы.')
        return redirect('login')


class ProductsListView(ListView):
    model = Products
    template_name = 'products_list.html'
    context_object_name = 'products'

    def get_queryset(self):
        qs = (
            Products.objects.select_related('category', 'manufacturer', 'supplier', 'unit')
            .all()
        )

        search = (self.request.GET.get('search') or '').strip()
        category_id = (self.request.GET.get('category') or '').strip()
        supplier_id = (self.request.GET.get('supplier') or '').strip()
        sort_key = (self.request.GET.get('sort') or '').strip()
        sort_dir = (self.request.GET.get('dir') or 'asc').strip().lower()

        sale_value = Coalesce(F('sale'), Value(0))
        price_value = Coalesce(F('price'), Value(Decimal('0')))
        qty_value = Coalesce(F('qty_werehouse'), Value(0))

        final_price_expr = ExpressionWrapper(
            price_value * (Value(Decimal('1.0')) - (sale_value / Value(Decimal('100.0')))),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        )

        qs = qs.annotate(
            final_price=final_price_expr,
            qty=qty_value,
            out_of_stock=Case(
                When(qty_werehouse__isnull=True, then=Value(True)),
                When(qty_werehouse__lte=0, then=Value(True)),
                default=Value(False),
                output_field=BooleanField(),
            ),
        )

        if category_id and category_id != 'all':
            qs = qs.filter(category_id=category_id)

        if supplier_id and supplier_id != 'all':
            qs = qs.filter(supplier_id=supplier_id)

        if search:
            qs = qs.filter(
                Q(article__icontains=search)
                | Q(name_product__icontains=search)
                | Q(desc__icontains=search)
                | Q(path_img__icontains=search)
                | Q(category__name_category__icontains=search)
                | Q(manufacturer__name_product__icontains=search)
                | Q(supplier__name_supplier__icontains=search)
                | Q(unit__unit__icontains=search)
            )

        if sort_key in {'qty', 'final_price'}:
            prefix = '-' if sort_dir == 'desc' else ''
            qs = qs.order_by(f'{prefix}{sort_key}', 'id')
        else:
            qs = qs.order_by('id')

        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(_get_user_context(self.request))
        context['categories'] = Category.objects.all().order_by('name_category')
        context['suppliers'] = self.model._meta.get_field('supplier').related_model.objects.all().order_by('name_supplier')
        context['search'] = (self.request.GET.get('search') or '').strip()
        context['selected_category'] = (self.request.GET.get('category') or 'all').strip()
        context['selected_supplier'] = (self.request.GET.get('supplier') or 'all').strip()
        context['sort'] = (self.request.GET.get('sort') or '').strip()
        context['dir'] = (self.request.GET.get('dir') or 'asc').strip().lower()
        return context


def _ensure_media_dirs():
    os.makedirs(os.path.join(settings.MEDIA_ROOT, 'product_images'), exist_ok=True)


def _save_product_image(uploaded_file, article: str) -> str:
    _ensure_media_dirs()
    safe_article = slugify(article) or 'product'
    ext = os.path.splitext(uploaded_file.name)[1].lower() or '.jpg'
    filename = f'{safe_article}-{secrets.token_hex(8)}{ext}'
    rel_path = os.path.join('product_images', filename).replace('\\', '/')
    abs_path = os.path.join(settings.MEDIA_ROOT, rel_path)
    with open(abs_path, 'wb') as f:
        for chunk in uploaded_file.chunks():
            f.write(chunk)
    return rel_path


def _try_delete_media_file(path_img: str):
    if not path_img:
        return
    normalized = path_img.replace('\\', '/')
    if normalized.startswith(settings.MEDIA_URL.strip('/')):
        normalized = normalized[len(settings.MEDIA_URL.strip('/')) + 1:]
    abs_path = os.path.join(settings.MEDIA_ROOT, normalized)
    if os.path.isfile(abs_path):
        os.remove(abs_path)


class AdminOnlyMixin(RoleRequiredMixin):
    allowed_roles = ['Администратор', 'admin', 'administrator', 'админ']


class ProductCreateView(AdminOnlyMixin, CreateView):
    model = Products
    form_class = ProductForm
    template_name = 'product_form.html'

    def form_valid(self, form):
        article = (form.cleaned_data.get('article') or '').strip()
        if Products.objects.filter(article=article).exists():
            form.add_error('article', 'Артикул уже существует.')
            return self.form_invalid(form)

        image_file = form.cleaned_data.get('image_file')
        obj = form.save(commit=False)
        if image_file:
            obj.path_img = _save_product_image(image_file, article=obj.article)
        else:
            obj.path_img = obj.path_img or ''
        obj.save()
        messages.success(self.request, 'Товар добавлен.')
        return redirect('products_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(_get_user_context(self.request))
        context['page_title'] = 'Добавление товара'
        context['is_edit'] = False
        return context


class ProductUpdateView(AdminOnlyMixin, UpdateView):
    model = Products
    form_class = ProductForm
    template_name = 'product_form.html'

    def dispatch(self, request, *args, **kwargs):
        editing_product_id = request.session.get('editing_product_id')
        current_pk = int(kwargs.get('pk'))
        if editing_product_id is not None and int(editing_product_id) != current_pk:
            messages.error(request, 'Нельзя открыть более одного окна редактирования товара.')
            return redirect('products_list')

        response = super().dispatch(request, *args, **kwargs)
        if request.method == 'GET':
            request.session['editing_product_id'] = current_pk
        return response

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['article'].disabled = True
        return form

    def form_valid(self, form):
        image_file = form.cleaned_data.get('image_file')
        obj = form.save(commit=False)

        if image_file:
            old_path = obj.path_img
            obj.path_img = _save_product_image(image_file, article=obj.article)
            try:
                _try_delete_media_file(old_path)
            except OSError:
                pass

        obj.save()
        self.request.session.pop('editing_product_id', None)
        messages.success(self.request, 'Товар обновлён.')
        return redirect('products_list')

    def form_invalid(self, form):
        self.request.session.pop('editing_product_id', None)
        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(_get_user_context(self.request))
        context['page_title'] = 'Редактирование товара'
        context['is_edit'] = True
        return context


class ProductDeleteView(AdminOnlyMixin, DeleteView):
    model = Products
    template_name = 'confirm_delete.html'

    def post(self, request, *args, **kwargs):
        obj = self.get_object()
        old_path = obj.path_img
        obj.delete()
        try:
            _try_delete_media_file(old_path)
        except OSError:
            pass
        messages.success(request, 'Товар удалён.')
        return redirect('products_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(_get_user_context(self.request))
        context['page_title'] = 'Удаление товара'
        context['object_name'] = getattr(self.get_object(), 'name_product', '')
        context['cancel_url'] = reverse('products_list')
        return context


class OrdersListView(RoleRequiredMixin, ListView):
    model = Orders
    template_name = 'orders_list.html'
    context_object_name = 'orders'
    allowed_roles = ['Менеджер', 'Администратор', 'manager', 'admin', 'administrator', 'менеджер', 'администратор']

    def get_queryset(self):
        qs = Orders.objects.select_related('status', 'user').all()
        search = (self.request.GET.get('search') or '').strip()
        status_id = (self.request.GET.get('status') or '').strip()
        if status_id and status_id != 'all':
            qs = qs.filter(status_id=status_id)
        if search:
            qs = qs.filter(
                Q(adress_v__icontains=search)
                | Q(status__name_status__icontains=search)
            )
        return qs.order_by('-date_order', 'id')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(_get_user_context(self.request))
        context['statuses'] = OrderStatus.objects.all().order_by('name_status')
        context['search'] = (self.request.GET.get('search') or '').strip()
        context['selected_status'] = (self.request.GET.get('status') or 'all').strip()
        context['is_admin'] = _role_matches(self.request.session.get('role_name', ''), ['Администратор', 'admin', 'administrator', 'админ'])
        return context


def _generate_unique_order_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    for _ in range(50):
        code = ''.join(secrets.choice(alphabet) for _ in range(8))
        if not Orders.objects.filter(code_order=code).exists():
            return code
    raise ValidationError('Не удалось сгенерировать уникальный код заказа.')


class OrdersCreateView(AdminOnlyMixin, CreateView):
    model = Orders
    form_class = OrderForm
    template_name = 'order_form.html'

    def get_initial(self):
        initial = super().get_initial()
        initial['code_order'] = _generate_unique_order_code()
        return initial

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['code_order'].disabled = True
        return form

    def form_valid(self, form):
        obj = form.save(commit=False)
        if not obj.code_order:
            obj.code_order = _generate_unique_order_code()
        obj.save()
        messages.success(self.request, 'Заказ добавлен.')
        return redirect('orders_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(_get_user_context(self.request))
        context['page_title'] = 'Добавление заказа'
        context['is_edit'] = False
        return context


class OrdersUpdateView(AdminOnlyMixin, UpdateView):
    model = Orders
    form_class = OrderForm
    template_name = 'order_form.html'

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['code_order'].disabled = True
        return form

    def form_valid(self, form):
        obj = form.save()
        messages.success(self.request, 'Заказ обновлён.')
        return redirect('orders_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(_get_user_context(self.request))
        context['page_title'] = 'Редактирование заказа'
        context['is_edit'] = True
        return context


class OrdersDeleteView(AdminOnlyMixin, DeleteView):
    model = Orders
    template_name = 'confirm_delete.html'

    def post(self, request, *args, **kwargs):
        self.get_object().delete()
        messages.success(request, 'Заказ удалён.')
        return redirect('orders_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(_get_user_context(self.request))
        context['page_title'] = 'Удаление заказа'
        context['object_name'] = getattr(self.get_object(), 'code_order', '')
        context['cancel_url'] = reverse('orders_list')
        return context
