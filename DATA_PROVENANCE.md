# Data provenance — Experiment 02

Source: U.S. Census Bureau, Monthly Retail Trade, [Monthly Retail Sales & Seasonal Factors](https://www.census.gov/retail/marts/www/timeseries.html), adjusted series. Retrieved through public web retrieval on 29 December 2026. These are published aggregate statistics, not microdata.

The original source text files contain a sales-value block and a separate seasonal-factor block. The fixture retains the first block's integer monthly sales values only, for complete calendar years 1994–2024 inclusive.

| Key | Census series | Original source |
| --- | --- | --- |
| retail_food_services | Retail and food services, total | [adv44X72.txt](https://www.census.gov/retail/marts/www/adv44X72.txt) |
| apparel | Clothing and clothing accessories stores | [adv44800.txt](https://www.census.gov/retail/marts/www/adv44800.txt) |
| nonstore | Nonstore retailers | [adv45400.txt](https://www.census.gov/retail/marts/www/adv45400.txt) |

Values are millions of nominal US dollars, adjusted for seasonal and calendar effects but not inflation. The extract preserves original year and monthly order, no interpolation or filtering. Validation confirms 31 consecutive years × 12 complete monthly values per series. The data were read from retrieved official source lines and converted to JSON; the web retrieval path did not provide a raw-file byte hash. The frozen repository file itself is versioned by Git. The source files are revised over time, so re-fetching now can differ from the fixture. This is not a vintage-aware simulation.

The [Census Bureau open-data policy](https://www.census.gov/topics/research/research-transparency-public-access/open-data.html) and [citation guidance](https://www.census.gov/about/policies/citation.html) document reuse of published data. The MIT license covers original software, not ownership of Census data. The Census Bureau is credited as data source; interpretation and analysis are the responsibility of this project. No government endorsement is implied.

No confidential, customer or proprietary source is included.
