# Exploratory Data Analysis 

## Overview

`fraudTrain` and `fraudTest` have the same number of features (23)

`fraudTrain` contains 1296675 entries
`fraudTest` contains 555719 entries

For both datasets:
- Non-null count = 0
- Duplicated = 0

Number of fraudulent transactions:
- `fraudTrain` = 7506 (0.5789%)
- `fraudTest` = 2145 (0.386%)

### An example entry
| **Feature** | Value |
| --- | --- |
| Unnamed: 0 | 0 |
| trans_date_trans_time | 2019-01-01 00:00:18 | 
| cc_num | 2703186189652095
| merchant | fraud_Rippin, Kub and Mann
| category | misc_net | 
| amt | 4.97 |
| first | Jennifer |
| last | Banks |
| gender | F |
| street | 561 Perry Cove |
| city | Moravian Falls |
| state | NC |
| zip | 28654 |
| lat | 36.0788 |
| long | -81.1781 |
| city_pop | 3495 |
| job | Psychologist, counselling |
| dob | 1988-03-09 |
| trans_num | 0b242abb623afc578575680df30655b9 |
| unix_time | 1325376018 |
| merch_lat | 36.011293 |
| merch_long | -82.048315 |
| is_fraud | 0 |

## Columns and its meaning

| # | Column | Meaning | Example |
|---|---|---|---|
| 1 | `Unnamed: 0` | Saved row index. The CSV header is actually blank; pandas names it `Unnamed: 0`. It has no transaction meaning. | `0` |
| 2 | `trans_date_trans_time` | Date and time when the transaction occurred. | `2019-01-01 00:00:18` |
| 3 | `cc_num` | Credit-card number, identifying the card used. Treat it as an identifier, not a numerical measurement. | `2703186189652095` |
| 4 | `merchant` | Name of the merchant receiving the payment. The `fraud_` prefix does **not** indicate that the transaction is fraudulent. | `fraud_Rippin, Kub and Mann` |
| 5 | `category` | Purchase category. `_net` indicates online purchases; `_pos` indicates point-of-sale purchases. | `misc_net`, `grocery_pos` |
| 6 | `amt` | Transaction amount in dollars. | `4.97` |
| 7 | `first` | Cardholder’s first name. | `Jennifer` |
| 8 | `last` | Cardholder’s last name. | `Banks` |
| 9 | `gender` | Cardholder’s recorded gender: `F` = female, `M` = male. | `F` |
| 10 | `street` | Cardholder’s home street address. | `561 Perry Cove` |
| 11 | `city` | Cardholder’s home city or locality. | `Moravian Falls` |
| 12 | `state` | Two-letter US state abbreviation for the home address. | `NC` = North Carolina |
| 13 | `zip` | Postal ZIP code for the home address. Treat it as text to preserve leading zeros. | `28654` |
| 14 | `lat` | Latitude of the cardholder’s home location, in degrees. | `36.0788` |
| 15 | `long` | Longitude of the cardholder’s home location, in degrees. Negative values indicate west longitude. | `-81.1781` |
| 16 | `city_pop` | Population of the cardholder’s home city or locality. | `3495` |
| 17 | `job` | Cardholder’s occupation. | `Psychologist, counselling` |
| 18 | `dob` | Cardholder’s date of birth. Age can be calculated relative to the transaction date. | `1988-03-09` |
| 19 | `trans_num` | Transaction identifier. | `0b242abb623afc578575680df30655b9` |
| 20 | `unix_time` | Numeric transaction timestamp in seconds. **Its calendar interpretation is inconsistent with the date column; see below.** | `1325376018` |
| 21 | `merch_lat` | Latitude of the merchant’s transaction location, in degrees. | `36.011293` |
| 22 | `merch_long` | Longitude of the merchant’s transaction location, in degrees. | `-82.048315` |
| 23 | `is_fraud` | Target label: `1` = fraudulent transaction, `0` = legitimate transaction. | `0` |


## Category meaning
| Category | Meaning | Example |
|---|---|---|
| `shopping_pos` | General shopping in a physical store | Buying clothes at a mall |
| `shopping_net` | General shopping online | Ordering clothes from a website |
| `grocery_pos` | Grocery shopping in person | Paying at a supermarket checkout |
| `grocery_net` | Grocery shopping online | Ordering groceries for delivery |
| `misc_pos` | Other miscellaneous purchases in person | An uncategorized purchase at a shop |
| `misc_net` | Other miscellaneous purchases online | An uncategorized online purchase |
| `gas_transport` | Fuel and transportation expenses | Petrol or transportation fares |
| `food_dining` | Prepared food and dining | Restaurants or cafés |
| `entertainment` | Recreation and entertainment | Cinema tickets or games |
| `health_fitness` | Health and fitness spending | Gym fees or fitness products |
| `personal_care` | Personal grooming and care | Haircuts or cosmetics |
| `home` | Home-related purchases | Furniture or household supplies |
| `kids_pets` | Spending related to children and pets | Toys or pet food |
| `travel` | Travel-related spending | Flights or hotel bookings |




# CONCLUSIONS

## Ranking features

| Rank | Column | Expected usefulness | Reason / best use | Example
|---|---|---|---| --- |
| 1 | `amt` | Very high | Transaction size and deviation from the card’s normal spending can reveal suspicious purchases. | A card usually makes purchases of $10–$80, then suddenly buys something for $2,500. The unusual amount deserves attention. |
| 2 | `category` | Very high | Fraud patterns can differ substantially between online shopping, groceries, transport, and other categories. Particularly useful together with amount. | $300 at a grocery store and $300 on online entertainment have different meanings. The model can learn different spending patterns for each category. |
| 3 | `trans_date_trans_time` | Very high | Extract hour, weekday, time since previous transaction, and recent transaction frequency. | A card makes eight purchases within two minutes, although it normally makes two purchases per day. Time reveals the burst. | A card makes eight purchases within two minutes, although it normally makes two purchases per day. Time reveals the burst. |
| 4 | `cc_num` | High **for building history** | Groups transactions by card to calculate spending averages, transaction counts, and unusual behavior. The number itself has little meaningful numerical signal. | A $500 purchase may be routine for one card and highly unusual for another. The card identifier lets you retrieve the appropriate spending history. |
| 5 | `merchant` | High | Captures merchant-specific patterns and whether a card has previously used that merchant. Requires suitable categorical handling. | A card repeatedly shops at the same supermarket, then makes several purchases at an unfamiliar online merchant. Merchant history adds context. |
| 6–9 | `lat`, `long`, `merch_lat`, `merch_long` | Medium, potentially high together | Combine them into distance between home and merchant, or changes between successive transaction locations. Individual coordinates are less informative. Their value depends on this simulator’s location-generation rules. | merch_lat, merch_long	The cardholder lives in North Carolina, but the merchant location is 2,000 km away. Combining the coordinates reveals distance; travel and online shopping can still explain it. |
| 10 | `dob` | Medium | Convert to **age at transaction time**. Age can provide context for spending patterns; the raw birth-date string is less useful. | A 22-year-old and a 75-year-old may have different typical spending patterns. Age can help interpret a purchase, but neither age makes it fraudulent. |
| 11 | `city_pop` | Low–medium | Adds geographic context, such as rural versus urban environments. Usually an indirect signal. | Someone in a town of 500 people may routinely shop farther from home than someone in a city of one million. Population can provide context for distance. |
| 12 | `job` | Low–medium | May reflect spending profiles, especially in synthetic data. Numerous categories and simulator-specific relationships can limit generalization. | Frequent travel purchases might fit a travelling salesperson’s spending pattern. Occupation provides weak context; the person’s actual history is stronger evidence. |
| 13 | `state` | Low–medium | Broad geographic context, partly overlapping with coordinates. | The model might learn regional differences in purchase patterns. However, “this customer lives in Texas” says little about whether this particular payment is fraudulent. |
| 14 | `zip` | Low | More detailed geography, but overlaps with coordinates and can encourage memorization. | Two ZIP codes might have different typical purchase amounts. That can add local context, but latitude and longitude already capture much of the geography. |
| 15 | `city` | Low | Similar geographic information, with many categories and substantial redundancy. | A customer lives in a tourist destination where travel-related purchases are common. City may add context, but overlaps with other location fields. |
| 16 | `gender` | Low | Limited direct connection to whether a particular transaction is fraudulent. Any usefulness may reflect simulated customer profiles. | Two otherwise identical transactions differ only in the cardholder’s gender. That alone gives little reason to judge one as more suspicious. |
| 17 | `unix_time` | Low **additional value** | Mostly duplicates transaction time. | A transaction date and its numeric timestamp both tell you it occurred at 10:30 p.m. Keeping both usually adds little new information. This dataset’s inconsistency needs checking first. |
| 18 | `street` | Very low | Mostly identifies a household; coordinates and card history provide more useful representations. | “561 Perry Cove” identifies an address, but the street name itself does not explain suspicious behavior. Coordinates are more useful for measuring distance. |
| 19–20 | `first`, `last` | Very low | Names have no strong transaction-level fraud meaning and can encourage customer memorization. | Changing “Jennifer Banks” to “Sarah Wilson”, while keeping the transaction and history identical, should not meaningfully change the fraud assessment. |
| 21 | `trans_num` | Negligible | A transaction identifier; useful for tracking records, generally unsuitable as a predictor. | An identifier such as 0b242abb... helps locate the transaction. Its characters do not tell you whether the purchase makes sense. |
| 22 | `Unnamed: 0` | Drop | Saved row index. Any apparent predictive value could come from row ordering. | Should drop this column. |
| 23 | `is_fraud` | **Target only** | The answer the model learns to predict. Including it as an input would leak the answer. | This is the target column. |


## Analysis
The clearest patterns are amount within category, time of day, and spending relative to a card’s history. Home-to-merchant distance shows very little separation.
- **Category** provides useful context.
- **Amount** becomes much more informative when interpreted within a category.
- **Hour of day** has a striking association with fraud.
- **Card history** adds useful context, particularly for amounts.
- **Geographic distance** currently looks weak
- Also, **unix_time** converts to 2012–2013, while the dataset reports calendar dates in 2019–2020.



**READ `eda.ipynb` FOR MORE INFORMATION**