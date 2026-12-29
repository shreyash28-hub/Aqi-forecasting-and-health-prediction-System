# Stations behind the live city AQI

Checked on 29 Dec 2026 against CPCB's station list (February 2025 to 30 November 2026) and every Indian station on OpenAQ. The site uses every station that CPCB counts in the city and OpenAQ carries: 97 in all, listed in `data/openaq/stations.json`.

| City | CPCB counts | Used | Not on OpenAQ |
|---|---|---|---|
| Delhi | 59 | 46 | 13 |
| Bengaluru | 14 | 14 | 0 |
| Chennai | 9 | 8 | 1 |
| Hyderabad | 14 | 14 | 0 |
| Lucknow | 6 | 6 | 0 |
| Ahmedabad | 9 | 9 | 0 |

Stations are picked by the city in their name, as CPCB does, inside a box of 0.55 degrees (about 60 km) either side of the centre. No station named for one of the cities lies outside the box, apart from an old registration of Manali Village, whose current one is used.

## Left out: OpenAQ does not have them

- **Delhi (13, all opened in October 2026):** Badarpur, Burari (DPCC), Chhawla, Ghoga, Ghummanhera, Jharoda Kalan, Karala, Maidan Garhi, NIH Narela, Nangloi, Tikri Kalan, Uttam Nagar, Vasundhara Enclave.
- **Chennai (1):** Gandhi Nagar, Ennore. CPCB has only 37 days for it, October 2025 to January 2026.

## Left out: CPCB does not count them in the city

- New Moti Bagh, Delhi (MHUA): not in CPCB's Delhi list; silent since June 2026.
- Neighbouring cities such as Noida, Ghaziabad, Gurugram, Faridabad, Gandhinagar and Vatva: CPCB reports them separately.
- Old registrations of the same stations, silent since 2022 or earlier, and non-CPCB monitors (US embassy, AirGradient).

## Used for their history, but silent for over 60 days

- Bengaluru: BWSSB Kadabesanahalli (last reading 11 October 2026)
- Chennai: Alandur Bus Depot (2 December 2025)
- Ahmedabad: Sardar Vallabhbhai Patel Stadium (29 August 2025)

The daily refresh does not ask for these. If one returns, or OpenAQ adds a station, `python -m src.openaq` renews the list.

## Used, with some faulty readings dropped

The station stays in; only the pollutant's days that read far above the city's other stations, or are stuck or impossible, are dropped. The largest cases, in days dropped out of days with readings:

| Station | Pollutant | Days dropped |
|---|---|---|
| Manali Village, Chennai | O3 | 152 of 628 |
| Gyaspur, Ahmedabad | SO2 | 134 of 648 |
| B R Ambedkar University, Lucknow | SO2 | 82 of 659 |
| DTU, Delhi | SO2 | 76 of 657 |
| Maninagar, Ahmedabad | SO2 | 72 of 647 |
| Zoo Park, Hyderabad | NO2 | 68 of 634 |

CPCB still counts the Manali Village ozone readings, which is why Chennai reads about 6 points below its figure.

Bengaluru's stations report with many gaps: Kasturi Nagar had no usable AQI in the last 30 days, RVCE-Mailasandra 7% of hours and Jigani 13%. They count whenever they report.
