# This is an auto-generated Django model module.
# You'll have to do the following manually to clean this up:
#   * Rearrange models' order
#   * Make sure each model has one field with primary_key=True
#   * Make sure each ForeignKey and OneToOneField has `on_delete` set to the desired behavior
#   * Remove `managed = False` lines if you wish to allow Django to create, modify, and delete the table
# Feel free to rename the models, but don't rename db_table values or field names.
from django.db import models


class Category(models.Model):
    name_category = models.CharField(max_length=50, db_collation='Cyrillic_General_CI_AS')

    class Meta:
        managed = False
        db_table = 'Category'


class Manufacturers(models.Model):
    name_product = models.CharField(max_length=50, db_collation='Cyrillic_General_CI_AS')

    class Meta:
        managed = False
        db_table = 'Manufacturers'


class OrderStatus(models.Model):
    name_status = models.CharField(max_length=50, db_collation='Cyrillic_General_CI_AS')

    class Meta:
        managed = False
        db_table = 'Order_status'


class Orders(models.Model):
    code_order = models.CharField(max_length=50, db_collation='Cyrillic_General_CI_AS')
    adress_v = models.CharField(max_length=50, db_collation='Cyrillic_General_CI_AS')
    date_order = models.DateField(blank=True, null=True)
    date_v = models.DateField(blank=True, null=True)
    status = models.ForeignKey(OrderStatus, models.DO_NOTHING, blank=True, null=True)
    user = models.ForeignKey('Users', models.DO_NOTHING, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'Orders'


class Products(models.Model):
    article = models.CharField(max_length=50, db_collation='Cyrillic_General_CI_AS')
    name_product = models.CharField(max_length=50, db_collation='Cyrillic_General_CI_AS')
    desc = models.CharField(max_length=50, db_collation='Cyrillic_General_CI_AS')
    price = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    qty_werehouse = models.IntegerField(blank=True, null=True)
    sale = models.IntegerField(blank=True, null=True)
    path_img = models.CharField(max_length=50, db_collation='Cyrillic_General_CI_AS')
    unit = models.ForeignKey('Units', models.DO_NOTHING, blank=True, null=True)
    supplier = models.ForeignKey('Suppliers', models.DO_NOTHING, blank=True, null=True)
    manufacturer = models.ForeignKey(Manufacturers, models.DO_NOTHING, blank=True, null=True)
    category = models.ForeignKey(Category, models.DO_NOTHING, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'Products'


class Roles(models.Model):
    role_name = models.CharField(max_length=50, db_collation='Cyrillic_General_CI_AS')

    class Meta:
        managed = False
        db_table = 'Roles'


class Suppliers(models.Model):
    name_supplier = models.CharField(max_length=50, db_collation='Cyrillic_General_CI_AS')
    inn = models.CharField(max_length=50, db_collation='Cyrillic_General_CI_AS')
    rating = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'Suppliers'


class Units(models.Model):
    unit = models.CharField(max_length=50, db_collation='Cyrillic_General_CI_AS')

    class Meta:
        managed = False
        db_table = 'Units'


class Users(models.Model):
    full_name = models.CharField(max_length=50, db_collation='Cyrillic_General_CI_AS')
    login = models.CharField(max_length=50, db_collation='Cyrillic_General_CI_AS')
    password = models.CharField(max_length=50, db_collation='Cyrillic_General_CI_AS')
    role = models.ForeignKey(Roles, models.DO_NOTHING, db_column='role', blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'Users'


class Sysdiagrams(models.Model):
    name = models.CharField(max_length=128, db_collation='Cyrillic_General_CI_AS')
    principal_id = models.IntegerField()
    diagram_id = models.AutoField(primary_key=True)
    version = models.IntegerField(blank=True, null=True)
    definition = models.BinaryField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'sysdiagrams'
        unique_together = (('principal_id', 'name'),)
