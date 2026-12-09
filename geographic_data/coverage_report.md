# Geographic source coverage report

Dataset retrieval date: 2026-12-09. These are **local source-file counts**, not imported/live database counts. See `source_manifest.json` for URLs and licensing; `source/download_manifest.json` records file byte lengths and SHA-256 hashes.

| Country | States / provinces / regions | District / equivalent | City / town records | Local subdivisions |
|---|---:|---:|---:|---:|
| Australia | 8 | 540 | 3,730 | 0 |
| Canada | 13 | 1,641 | 2,891 | 0 |
| Germany | 16 | 400 | 7,741 | 0 |
| India | 36 | 765 | 6,729 | 5,633 |
| Singapore | 5 | 55 | 0 | 0 |
| United Arab Emirates | 7 | 28 | 33 | 0 |
| United Kingdom | 4 | 185 | 4,640 | 0 |
| United States | 51 | 3,143 | 17,283 | 0 |
| **Total source rows** | **140** | **6,757** | **43,047** | **5,633** |

“City / town records” are the de-duplicated GeoNames `cities1000` population-place/admin-seat extract entries whose ADM1 and selected district-tier parent codes resolve. They are a subset, not all settlements. The 51 US first-level records are the 50 states and District of Columbia. Singapore's district-equivalent tier is the URA planning area and its first-level tier is the planning region.

## India

The 36 state/UT rows are:

**States (28):** Andhra Pradesh, Arunachal Pradesh, Assam, Bihar, Chhattisgarh, Goa, Gujarat, Haryana, Himachal Pradesh, Jharkhand, Karnataka, Kerala, Madhya Pradesh, Maharashtra, Manipur, Meghalaya, Mizoram, Nagaland, Odisha, Punjab, Rajasthan, Sikkim, Tamil Nadu, Telangana, Tripura, Uttar Pradesh, Uttarakhand, West Bengal.

**Union Territories (8):** Andaman and Nicobar Islands, Chandigarh, Dadra and Nagar Haveli and Daman and Diu, Delhi, Jammu and Kashmir, Ladakh, Lakshadweep, Puducherry.

Current district lists explicitly checked against government registers:

- **Andhra Pradesh (28):** Alluri Sitharama Raju, Anakapalli, Ananthapur, Annamayya, Bapatla, Chittoor, Dr B R Ambedkar Konaseema, East Godavari, Eluru, Guntur, Kadapa, Kakinada, Krishna, Kurnool, Manyam, Markapuram, Nandyal, Nellore, NTR, Palnadu, Polavaram, Prakasam, Sri Balaji, Srikakulam, Sri Sathya Sai, Visakhapatnam, Vizianagaram, West Godavari. Names and district codes are from the AEPOS Government of Andhra Pradesh register. Its 28-district list supersedes the historical 26-district count.
- **Telangana (33):** Adilabad, Bhadradri Kothagudem, Hanumakonda, Hyderabad, Jagtial, Jangaon, Jayashankar Bhupalpally, Jogulamba Gadwal, Kamareddy, Karimnagar, Khammam, Kumuram Bheem, Mahabubabad, Mahabubnagar, Mancherial, Medak, Medchal-Malkajgiri, Mulugu, Nagarkurnool, Nalgonda, Narayanpet, Nirmal, Nizamabad, Peddapalli, Rajanna Sircilla, Rangareddy, Sangareddy, Siddipet, Suryapet, Vikarabad, Wanaparthy, Warangal, Yadadri Bhuvanagiri. Names are from the Telangana State Portal.

Other India district names come from the retrieved GeoNames admin2 code table. That table has 704 records outside AP/Telangana; adding 28 and 33 current official records yields 765. This does not claim that 765 is the current official all-India LGD total. The current LGD state/district/subdistrict/village data was not downloaded in this runtime. India ADM3 subdivisions outside AP/Telangana total 5,633, below a 2026 LGD-derived mirror's 7,081 distinct subdistrict codes. City records omit AP and Telangana because their current districts could not safely be associated using the stale GeoNames place parents.

## Country source levels and limitations

- Australia: GeoNames ADM1 and ADM2 names; no claim that every ADM2 unit has one uniform legal type.
- Canada: GeoNames ADM1 and ADM2. ADM2 labels/types vary by province; the schema has no field to retain the type.
- Germany: GeoNames ADM1 and ADM3 (400 Kreis-level records); ADM2 contains 19 Regierungsbezirke. City rows are linked by ADM3 codes.
- India: GeoNames ADM1/ADM2/ADM3 except current AP/Telangana ADM2 overrides; no AP/Telangana lower local subdivisions or cities are included.
- Singapore: URA Master Plan 2025, five planning regions and 55 planning areas. No city-to-area links are included.
- UAE: GeoNames ADM1/ADM2; lower-level municipality labels have not been independently checked against a complete federal municipality register.
- United Kingdom: GeoNames ADM1/ADM2; constituent-country/local administrative types vary and are not stored in the current schema.
- United States: GeoNames ADM1/ADM2, representing states/DC and county-equivalent units; city records are a GeoNames subset.

Local source-file validation passed: 140 state/province/region rows, 6,757 district/equivalent rows, 43,047 city/town subset rows, and 5,633 India ADM3 subdivision rows. The builder checks normalized duplicates and parent references before generating SQL. No live DB duplicate/orphan check or import result is available.

The builder rejected 485 GeoNames `cities1000` source rows because they lacked an importable parent/name (449 failed the state/district/name eligibility check; 36 referenced an administrative parent absent from the selected level source). Rejected rows are not represented as database records.
