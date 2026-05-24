use handlevaktenDB;

INSERT INTO categories (category_id, category_name, depth)
VALUES
    (1, 'Barneprodukter', -1),
    (32, 'Ukategorisert', 0),
    (128, 'Dessert', -2),
    (817, 'Frukt & grønt', -2),
    (824, 'Meieri & egg', -2),
    (839, 'Ost', -2),
    (841, 'Personlige artikler', -2),
    (1019, 'Middagstilbehør', -2),
    (1026, 'Pålegg & frokost', -2),
    (1048, 'Drikke', -1),
    (1063, 'Middag', -2),
    (1067, 'Snacks & godteri', -1),
    (1114, 'Fisk & skalldyr', -2),
    (1125, 'Bakeri', -2),
    (1212, 'Dessert og iskrem', -2),
    (1322, 'Hus & hjem', -2),
    (1409, 'Kjøtt', -1),
    (1491, 'Bakevarer og kjeks', -2),
    (1633, 'Dyr', -1),
    (2189, 'Kylling og fjærkre', -2),
    (2981, 'Kioskvarer', -1),
    (7821, 'Apotekvarer', -1),
    (18731, 'Blomster og planter', -1);

INSERT INTO products (product_id, ean, category_id, product_name, image_url, description, updated_at)

VALUES (
    1,
    '7035620025037',
    1,
    'Våtservietter 64stk Lillego',
    'https://bilder.ngdata.no/7035620025037/kmh/large.jpg',
    'LilleGo sensitive våtservietter er milde og parfymefrie. Ideelle til bleiestell, samt vask av ansikt og hender. Våtserviettene er dermatologisk testet og dokumentert egnet for sensitiv hud.',
    '2026-05-22 11:06:09'
),
(   
    13,
    '7035620021466',
    1,
    'Engangskluter Tørre Sensitiv 100stk Lillego',
    'https://bilder.ngdata.no/7035620021466/meny/large.jpg',
    'LilleGo tørre engangskluter brukes til vask og stell av barnet. Uten klor og parfyme. 100 stk.',
    '2026-05-22 11:06:09'
),
(
   847,
   '7622300327958',
   1491,
   'Daim strøssel 100 g',
   'https://images.oda.com/local_products/10bd3e61-3924-4f4d-9eb9-5f416a4a1e83.jpg?fit=bounds&format=auto&optimize=medium&width=501&s=0xe397d6caf9f105d6c403a3eea3e13cec61c03631',
   'Daim Støssel er vår kjente og kjære mandelkrokan trukket i melkesjokolade. Som strøssel passer Daim ypperlig som topping på kaker, is og andre desserter.',
   '2026-05-22 11:12:54'
),
(
    1123,
    '7300400118415',
    1125,
    'Knekkebrød Husman 260 g',
    'https://images.oda.com/local_products/f7d33990-046a-4cdc-97bd-2ff1e644e0ea.jpg?fit=bounds&format=auto&optimize=medium&width=1000&s=0x79123011095343dacdad614600897d35e174dcaa',
    'Wasa knekkebrød Husman er vårt klassiske knekkebrød bakt på grovt rugmel. Vi følger fortsatt samme oppskrift som fra da den først ble bakt, for mer enn 80 år siden. Vår grove rugknekkebrød er like elsket nå som da. Rik på smak og samtidig nøytral, Husman knekkebrød passer til alle typer pålegg, både som tilbehør eller som hovedprodukt. Den inneholder 100 % fullkorn og er et knekkebrød rikt på fiber og jern. Wasa rugknekkebrød Husman har 100% grovhet på brødskala, 20% fiber, 100 % klimakompensert og nøkkelhullsmerket.',
    '2026-05-22 11:12:49'
);

INSERT INTO stores (store_id, store_name, store_code, store_logo)
VALUES
    (1, 'Meny', 'MENY_NO', 'https://kassal.app/logos/Meny.svg'),
    (2, 'Joker', 'JOKER_NO', 'https://kassal.app/logos/Joker.svg'),
    (8, 'SPAR', 'SPAR_NO', 'https://kassal.app/logos/Spar.svg'),
    (815, 'Oda', 'ODA_NO', 'https://kassal.app/logos/Oda.svg'),
    (1050, 'Coop', 'COOP_NO', 'https://kassal.app/logos/Coop.svg'),
    (35664, 'Engrosnett', 'ENGROSSNETT_NO', 'https://kassal.app/logos/Engrosnett.svg');

INSERT INTO prices (price_id, product_id, store_id, price)
VALUES
    (1, 1, 1, 24.90),
    (6, 1, 2, 28.90),
    (18, 1, 8, 24.90),
    (13, 13, 8, 23.90),
    (97, 13, 1, 21.00),
    (847, 847, 2, 43.90),
    (1123, 1123, 1050, 15.50);

INSERT INTO users (user_id, email, password_hash, first_name, last_name, created_at, account_type)
VALUE (
    1,
    'admin@example.com',
    'scrypt:32768:8:1$myfz7VvtUS22xcIL$1b703c1bad3b0809232af4d086e0a59c31793d6ff865897d7a3efa1407a0797f49b2c846c5328f2ae0190071a4b3a4c24e84c1896e8b9927a94bb7eb334f4f37',
    'admin',
    'admin',
    '2026-05-24',
    'user'
);

INSERT INTO wishlist (wishlist_id, user_id, wishlist_name)
VALUES (1, 1, 'Favoritter'), (2, 1, 'Min ønskeliste');

INSERT INTO wishlist_items (wishlist_item_id, wishlist_id, product_id)
VALUES (1, 1, 1), (2, 1, 13), (4, 2, 847), (3, 2, 1123);


