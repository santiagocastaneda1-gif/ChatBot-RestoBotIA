-- RestoBot IA: datos de demostración para el catálogo público.
-- Seguro para ejecutar más de una vez: no duplica los restaurantes/productos demo.
-- No crea usuarios ni modifica restaurantes reales.

begin;

with demo_restaurants(name, business_type, description, logo_url) as (
  values
    ('La Esquina Burger · Demo', 'Hamburguesería', 'Hamburguesas artesanales, ingredientes frescos y papas crocantes.', 'https://images.unsplash.com/photo-1550547660-d9450f859349?auto=format&fit=crop&w=1000&q=85'),
    ('Pasta & Punto · Demo', 'Comida italiana', 'Pastas preparadas al momento, salsas caseras y sabores italianos.', 'https://images.unsplash.com/photo-1473093295043-cdd812d0e601?auto=format&fit=crop&w=1000&q=85'),
    ('Verde Vivo · Demo', 'Comida saludable', 'Bowls, ensaladas y opciones frescas para comer rico y ligero.', 'https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=1000&q=85'),
    ('Sazón de Casa · Demo', 'Comida colombiana', 'Platos caseros inspirados en la cocina tradicional colombiana.', 'https://images.unsplash.com/photo-1547592180-85f173990554?auto=format&fit=crop&w=1000&q=85')
)
insert into public.restaurants (name, business_type, plan, description, is_active, logo_url)
select d.name, d.business_type, 'Crecimiento', d.description, true, d.logo_url
from demo_restaurants d
where not exists (
  select 1 from public.restaurants r where r.name = d.name
);

-- Si los datos demo ya existían, garantizar que se puedan ver en el catálogo.
update public.restaurants
set is_active = true
where name in (
  'La Esquina Burger · Demo', 'Pasta & Punto · Demo',
  'Verde Vivo · Demo', 'Sazón de Casa · Demo'
);

with demo_products(restaurant_name, name, description, price, category, image_url) as (
  values
    ('La Esquina Burger · Demo', 'Burger Clásica', 'Carne a la parrilla, queso cheddar, lechuga, tomate y salsa de la casa.', 22900, 'Hamburguesas', 'https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=900&q=85'),
    ('La Esquina Burger · Demo', 'Burger BBQ', 'Carne, queso, cebolla caramelizada, tocineta y salsa BBQ.', 26900, 'Hamburguesas', 'https://images.unsplash.com/photo-1553979459-d2229ba7433a?auto=format&fit=crop&w=900&q=85'),
    ('La Esquina Burger · Demo', 'Papas Cargadas', 'Papas crocantes con queso fundido, tocineta y cebollín.', 14900, 'Acompañamientos', 'https://images.unsplash.com/photo-1573080496219-bb080dd4f877?auto=format&fit=crop&w=900&q=85'),
    ('La Esquina Burger · Demo', 'Malteada de Vainilla', 'Malteada cremosa de vainilla.', 11900, 'Bebidas', 'https://images.unsplash.com/photo-1572490122747-3968b75cc699?auto=format&fit=crop&w=900&q=85'),
    ('La Esquina Burger · Demo', 'Burger Doble', 'Doble carne, doble cheddar, pepinillos y salsa especial.', 31900, 'Hamburguesas', 'https://images.unsplash.com/photo-1553979459-d2229ba7433a?auto=format&fit=crop&w=900&q=85'),

    ('Pasta & Punto · Demo', 'Spaghetti Pomodoro', 'Spaghetti con salsa de tomate natural, albahaca y parmesano.', 24900, 'Pastas', 'https://images.unsplash.com/photo-1473093295043-cdd812d0e601?auto=format&fit=crop&w=900&q=85'),
    ('Pasta & Punto · Demo', 'Fettuccine Alfredo', 'Pasta en salsa cremosa con parmesano.', 28900, 'Pastas', 'https://images.unsplash.com/photo-1645112411341-6c4fd023714a?auto=format&fit=crop&w=900&q=85'),
    ('Pasta & Punto · Demo', 'Lasaña de la Casa', 'Capas de pasta, ragú de carne y queso gratinado.', 31900, 'Pastas', 'https://images.unsplash.com/photo-1574897691312-3aa2f5f6a2c2?auto=format&fit=crop&w=900&q=85'),
    ('Pasta & Punto · Demo', 'Bruschettas', 'Pan tostado con tomate, ajo, albahaca y aceite de oliva.', 15900, 'Entradas', 'https://images.unsplash.com/photo-1572695157366-5e585ab2b69f?auto=format&fit=crop&w=900&q=85'),
    ('Pasta & Punto · Demo', 'Limonada Natural', 'Limonada fresca preparada al momento.', 8900, 'Bebidas', 'https://images.unsplash.com/photo-1513558161293-cd174e8a6b9a?auto=format&fit=crop&w=900&q=85'),

    ('Verde Vivo · Demo', 'Bowl Mediterráneo', 'Quinua, garbanzos, pepino, tomate, aguacate y aderezo de limón.', 25900, 'Bowls', 'https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=900&q=85'),
    ('Verde Vivo · Demo', 'Ensalada César', 'Lechuga fresca, pollo a la plancha, parmesano y crutones.', 22900, 'Ensaladas', 'https://images.unsplash.com/photo-1550304943-4f24f54ddde9?auto=format&fit=crop&w=900&q=85'),
    ('Verde Vivo · Demo', 'Wrap de Pollo', 'Tortilla integral con pollo, vegetales y salsa de yogur.', 19900, 'Wraps', 'https://images.unsplash.com/photo-1626700051175-6818013e1d4f?auto=format&fit=crop&w=900&q=85'),
    ('Verde Vivo · Demo', 'Jugo Verde', 'Mezcla fresca de piña, pepino, espinaca y limón.', 9900, 'Bebidas', 'https://images.unsplash.com/photo-1610970881699-44a5587cabec?auto=format&fit=crop&w=900&q=85'),
    ('Verde Vivo · Demo', 'Bowl Tropical', 'Arroz integral, mango, aguacate, vegetales y semillas.', 23900, 'Bowls', 'https://images.unsplash.com/photo-1546069901-ba9599a7e63c?auto=format&fit=crop&w=900&q=85'),

    ('Sazón de Casa · Demo', 'Bandeja Paisa', 'Fríjoles, arroz, carne molida, chicharrón, huevo, arepa y aguacate.', 32900, 'Platos fuertes', 'https://images.unsplash.com/photo-1547592180-85f173990554?auto=format&fit=crop&w=900&q=85'),
    ('Sazón de Casa · Demo', 'Ajiaco', 'Sopa tradicional con pollo, papa, mazorca y guascas.', 27900, 'Platos fuertes', 'https://images.unsplash.com/photo-1547592166-23ac45744acd?auto=format&fit=crop&w=900&q=85'),
    ('Sazón de Casa · Demo', 'Arepa con Queso', 'Arepa de maíz dorada con queso fundido.', 9900, 'Entradas', 'https://images.unsplash.com/photo-1604467707321-70d5ac45adda?auto=format&fit=crop&w=900&q=85'),
    ('Sazón de Casa · Demo', 'Patacones con Hogao', 'Patacones crocantes acompañados de hogao casero.', 13900, 'Entradas', 'https://images.unsplash.com/photo-1624300629298-e9de39c13be5?auto=format&fit=crop&w=900&q=85'),
    ('Sazón de Casa · Demo', 'Lulada', 'Bebida tradicional de lulo con hielo.', 8900, 'Bebidas', 'https://images.unsplash.com/photo-1544145945-f90425340c7e?auto=format&fit=crop&w=900&q=85')
)
insert into public.products (restaurant_id, name, description, price, available, image_url, category)
select r.id, p.name, p.description, p.price, true, p.image_url, p.category
from demo_products p
join public.restaurants r on r.name = p.restaurant_name
where not exists (
  select 1 from public.products existing
  where existing.restaurant_id = r.id
    and existing.name = p.name
    and existing.deleted_at is null
);

commit;
