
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

-- Coordinates from OpenStreetMap (Nominatim). pricing_url left NULL: TODO (Leon) add the lift ticket pages.
INSERT INTO resorts (slug, name, latitude, longitude, website_url, report_url, adapter_name, pricing_url)
VALUES
    ('horseshoe', 'Horseshoe Resort', 44.5489673, -79.6736700,
     'https://horseshoeresort.com/', 'https://horseshoeresort.com/ski-report-trails/',
     'horseshoe', NULL),
    ('snow-valley', 'Snow Valley', 44.4100736, -79.7915655,
     'https://www.skisnowvalley.com/', 'https://www.skisnowvalley.com/plan/weather-webcams/print/',
     'snow_valley', NULL)
ON CONFLICT (slug) DO NOTHING;
