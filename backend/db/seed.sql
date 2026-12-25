
INSERT INTO resorts (slug, name, latitude, longitude, website_url, report_url, adapter_name, pricing_url)
VALUES (
    'moonstone',
    'Mount St. Louis Moonstone',
    44.6249198,   
    -79.6725548,   
    'https://www.mountstlouis.com/',
    'https://www.mountstlouis.com/status/',
    'moonstone',
    'https://shop.mountstlouis.com/lift-tickets/'
)
ON CONFLICT (slug) DO NOTHING;

-- Coordinates from OpenStreetMap (Nominatim).
INSERT INTO resorts (slug, name, latitude, longitude, website_url, report_url, adapter_name, pricing_url)
VALUES
    ('horseshoe', 'Horseshoe Resort', 44.5489673, -79.6736700,
     'https://horseshoeresort.com/', 'https://horseshoeresort.com/ski-report-trails/',
     'horseshoe', 'https://horseshoeresort.com/ski/lift-ticket-and-rentals-pricing/'),
    ('snow-valley', 'Snow Valley', 44.4100736, -79.7915655,
     'https://www.skisnowvalley.com/', 'https://www.skisnowvalley.com/plan/weather-webcams/print/',
     'snow_valley', 'https://skisnowvalley.resortstore.net/en/catalogue/categories/daily-lift-tickets_255/')
ON CONFLICT (slug) DO NOTHING;

-- D17: the other 9 resorts (no adapter yet, so adapter_name is NULL).
-- Coordinates from OpenStreetMap, pulled Dec 25, 2026. Check each one on the map before running this.
INSERT INTO resorts (slug, name, latitude, longitude, website_url, report_url, adapter_name, pricing_url)
VALUES
    -- Blue Mountain: OSM node "Blue Mountain Resort, Lift Plaza" (node 2634102207), at the village base area.
    ('blue-mountain', 'Blue Mountain Resort', 44.5025586, -80.3127754,
     'https://www.bluemountain.ca/', 'https://www.bluemountain.ca/mountain/mountain-report',
     NULL, 'https://www.bluemountain.ca/plan-your-trip/day-tickets/winter-lift-tickets'),
    -- Chicopee: centroid of the 22 OSM lifts and pistes; agrees with the OSM resort polygon (way 68309088) within 35 m.
    ('chicopee', 'Chicopee', 43.4339204, -80.4201711,
     'https://www.chicopee.ca/', 'https://www.chicopee.ca/activity-report',
     NULL, 'https://www.chicopee.ca/plan-a-day'),
    -- Boler: centroid of the 21 OSM lifts and pistes (the OSM resort polygon centroid is about 330 m south, over parking and fields).
    ('boler', 'Boler Mountain', 42.9431484, -81.3400044,
     'https://www.bolermountain.com/', NULL,
     NULL, 'https://www.bolermountain.com/day-tickets/'),
    -- Glen Eden: centroid of the OSM landuse=winter_sports polygon (way 1254861406).
    ('glen-eden', 'Glen Eden', 43.5040492, -79.9442483,
     'https://gleneden.on.ca/', 'https://gleneden.on.ca/at-glen-eden/slope-conditions/',
     NULL, 'https://gleneden.on.ca/plan-your-visit/'),
    -- Lakeridge: centroid of the OSM landuse=winter_sports polygon (way 1266092792).
    ('lakeridge', 'Ski Lakeridge', 44.0299160, -79.0600163,
     'https://ski-lakeridge.com/', 'https://ski-lakeridge.com/skiing-snowboarding/trail-status/',
     NULL, 'https://ski-lakeridge.com/skiing-snowboarding/hours-ticket-prices/'),
    -- Dagmar: centroid of the 26 OSM lifts and pistes; OSM resort node 2633885388 is 170 m away.
    ('dagmar', 'Dagmar Ski Resort', 44.0102663, -79.0583747,
     'https://www.skidagmar.com/', 'https://www.skidagmar.com/trailmap/',
     NULL, 'https://www.skidagmar.com/alpine-rates/'),
    -- Batawa: centroid of the 21 OSM lifts and pistes; OSM resort node 2633950934 is 140 m away.
    ('batawa', 'Batawa Ski Hill', 44.1655117, -77.5959706,
     'https://www.batawaskihill.com/', 'https://www.batawaskihill.com/',
     NULL, 'https://www.batawaskihill.com/lift-tickets'),
    -- Sir Sam's: centroid of the 21 OSM lifts and pistes; OSM resort node 2633961982 is 300 m away.
    ('sir-sams', 'Sir Sam''s Ski & Ride', 45.1277187, -78.4847944,
     'https://www.sirsams.ca/', 'https://www.sirsams.ca/winter/conditions',
     NULL, 'https://www.sirsams.ca/winter/lift-tickets'),
    -- Brimacombe: centroid of the 34 OSM lifts and pistes; OSM resort node 2633908112 is 210 m away.
    ('brimacombe', 'Brimacombe', 44.0245037, -78.5780446,
     'https://brimacombe.ca/', 'https://brimacombe.ca/at-the-brim/snow-conditions-and-trails/',
     NULL, 'https://brimacombe.ca/plan-your-visit/lift-tickets/')
ON CONFLICT (slug) DO NOTHING;
