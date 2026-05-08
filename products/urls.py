from django.urls import path

from .views import (
    LoginView,
    LogoutView,
    OrdersCreateView,
    OrdersDeleteView,
    OrdersListView,
    OrdersUpdateView,
    ProductCreateView,
    ProductDeleteView,
    ProductUpdateView,
    ProductsListView,
)

urlpatterns = [
    path('', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),

    path('products/', ProductsListView.as_view(), name='products_list'),
    path('products/add/', ProductCreateView.as_view(), name='product_add'),
    path('products/<int:pk>/edit/', ProductUpdateView.as_view(), name='product_edit'),
    path('products/<int:pk>/delete/', ProductDeleteView.as_view(), name='product_delete'),

    path('orders/', OrdersListView.as_view(), name='orders_list'),
    path('orders/add/', OrdersCreateView.as_view(), name='order_add'),
    path('orders/<int:pk>/edit/', OrdersUpdateView.as_view(), name='order_edit'),
    path('orders/<int:pk>/delete/', OrdersDeleteView.as_view(), name='order_delete'),
]