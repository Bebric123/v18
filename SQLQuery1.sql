create database v18
use v18

alter table Users alter column [role] int
alter table Suppliers alter column [rating] int
alter table Orders alter column [date_order] date
alter table Orders alter column [date_v] date
alter table Products alter column [price] int
alter table Products alter column [qty_werehouse] int
alter table Products alter column [sale] int

alter table Users 
drop column id
alter table Roles 
drop column id
alter table Units 
drop column id
alter table Suppliers 
drop column id
alter table Order_status 
drop column id
alter table Manufacturers
drop column id
alter table Category
drop column id
alter table Products
drop column id

alter table Users
add id int primary key identity(1,1)
alter table Roles
add id int primary key identity(1,1)
alter table Units
add id int primary key identity(1,1)
alter table Suppliers
add id int primary key identity(1,1)
alter table Orders
add id int primary key identity(1,1)
alter table Order_status
add id int primary key identity(1,1)
alter table Manufacturers
add id int primary key identity(1,1)
alter table Category
add id int primary key identity(1,1)
alter table Products
add id int primary key identity(1,1)

alter table Orders
add status_id int
alter table Orders
add user_id int
alter table Products
add unit_id int
alter table Products
add supplier_id int
alter table Products
add manufacturer_id int
alter table Products
add category_id int

update o
set o.category_id = s.id
from Products o
join Category s on o.category = s.name_category
update o
set o.manufacturer_id = s.id
from Products o
join Manufacturers s on o.supplier = s.name_product
update o
set o.supplier_id = s.id
from Products o
join Suppliers s on o.manufacturer = s.name_supplier
update o
set o.unit_id = s.id
from Products o
join Units s on o.unit = s.unit

update o
set o.status_id = s.id
from Orders o
join Order_status s on o.status = s.name_status
update o
set o.user_id = s.id
from Orders o
join Users s on o.user_name = s.full_name

insert into 

alter table Orders
drop column status
alter table Orders
drop column user_name

alter table Products
drop column unit
alter table Products
drop column manufacturer
alter table Products
drop column supplier
alter table Products
drop column category

alter table Users
add constraint FK_roles
foreign key (role) references Roles(id)

alter table Orders
add constraint FK_orders_status
foreign key (status_id) references Order_status(id)
alter table Orders
add constraint FK_orders_user
foreign key (user_id) references Users(id)


alter table Products
add constraint FK_products1
foreign key (unit_id) references Units(id)
alter table Products
add constraint FK_products2
foreign key (supplier_id) references Suppliers(id)
alter table Products
add constraint FK_products3
foreign key (manufacturer_id) references Manufacturers(id)
alter table Products
add constraint FK_products4
foreign key (category_id) references Category(id)

create user django_user for login django_user
alter role db_owner add member django_user