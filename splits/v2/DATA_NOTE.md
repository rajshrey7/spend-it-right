# Data note for review | Split v2

Manoel Horta Ribeiro and Robert West, [YouNiverse](https://doi.org/10.5281/zenodo.4650046), Zenodo, April 2021. The record specifies [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We filtered, deduplicated and aggregated the metadata. Third-party video rights remain with their owners.

The compressed channel reference is 5,960,728 bytes and the video metadata is 13,636,127,630 bytes. The channel reference contains 136,470 entries. Selection uses individual pre-cutoff video categories. Later follower snapshots serve pricing and the follower baseline only.

Training starts October 1, 2016 and ends June 9, 2019. Tuning spans June 10–August 4, with June 10–July 7 for model choice and July 8–August 4 reserved for calibration. The planned final window is August 5–September 29, 2019. Multiple crawl dates make the anchor and historical visibility provisional pending mentor review. No test outcomes are used here.

Seed 42 selects 4,000 from the channels with at least half of retained earlier videos in the configured categories. The study requires 40 usable posts and 12 months of history. The 10% unseen draw uses sorted IDs and a minimum-two-per-populated-band fallback where feasible. 

## Expanded development cohort
Prefix coverage 22,811/136,470 (16.7150%). File order can bias topic and channel shares. Original malformed and skipped counts are unavailable. 

Inspected 72,924,794 physical lines for channel structure. 136,443 channels had one run and 27 reappeared. Runs per creator and frequencies: {1: 136443, 2: 27}. The stop at line 12,000,000 falls on UCicByKVUvjcDmvJ_e--unOw, whose first line, final line and run count are [11999978, 12000184, 1]. Excluded 4 crossing channels before sampling. All selected channels end at or before the stop. Topic-qualified pool after exclusion: 4,061. The complete run ledger remains local in outputs/channel_runs.csv.

The writer rejected whole-valued decimal snapshots. The post-stop audit matched video, channel and date and retained exact nonnegative integral views, with no rounding. Pre-cutoff prefix quality counters: {'usable': 11545817, 'unusable': 56}. Only channel keys were examined outside the retained prefix.


The observed retained development range is ['2005-11-13', '2019-08-04']. The observed crawl range is ['2019-10-29', '2019-11-23']. The processed window spans 2016-10-01 through 2019-08-04. There are 1,500 creators and 649,448 posts. Missing values: {'creators': {'ch': 0, 'followers': 0, 'band': 0, 'price': 0}, 'posts': {'id': 0, 'ch': 0, 'd': 0, 'title': 0, 'tags': 0, 'views': 0, 'cat': 6}}. See manifest.json for frozen hashes. Selection across the development window can affect earlier dates.

Known gaps include lost or deleted posts, language and channel-size selection, category noise and unequal time to accumulate views. Legacy skips are unavailable. Cumulative crawl counts are a provisional proxy pending the mentor response.

## Unseen creators (150)
The list below must match the accompanying CSV byte-for-byte at the ID level. SHA-256 of the CSV is 8f756751b1750c20671df14e82507f96029673c25f3b0194a0fd6b7ebb8e7339.

- UCig2iQk7OU3j4OLBycya_6g
- UCilvMlTPrm7_ZTx-4PG_0Qg
- UCj1NEvOGuhf9UoknPBF3pbg
- UCj2IxHvYEWWYB5ViYEe5KUA
- UCj4XSmDqIhRT4frKzRTMyrA
- UCj5_1B96L78xU6LeTKB64Bw
- UCjGOhTp9qmQHtlW5DKQ15jg
- UCjIjS5YEl5rDL2ZVCXXs_1Q
- UCjJYD85vaiBowhJNqY_pZOw
- UCjR7V77-AMSs94BXjiHouOQ
- UCjXwQyvwbVext_-3pzYpYlg
- UCjZH65W-7A_iRImv1ax2t3Q
- UCjbRaNcPVV9L58B0N18x1rg
- UCjcDb0ewGmOxy_x_t_2viUw
- UCjk0vVUUPGYBajmRCvuEg7A
- UCjmcqkgSL2nuuVL_OS7kCCg
- UCjscsAiLlEgtBx7JRWA8jGg
- UCjwTFVEeAEyXWFMr2ilUkBw
- UCjyNjV-dxMGk7cn-zHAn3yA
- UCjzdeBIMWAcwrZ9mScu02Cg
- UCk1L276YZV81MiJbXpaHZTQ
- UCk3R35NEOTopccjT_hEXWPg
- UCk3w4CQ_SlLH4V0-V6WjFZg
- UCkA9C_ZPsHna3xItDQPz2OA
- UCkBaUD34z1bB1oEp5MjTqeA
- UCkFMTO28RUq0EYZhXzRgR1A
- UCkNMXC-DCEe3ykInAZRyVzQ
- UCkXk2h_GnO5AAZYk1yhSLpA
- UCkYHgPLntIc24DH_3rZ9LhA
- UCkbcvq5M72zKgIBqXquG6vw
- UCkmAjbIecTIjTQctolYeuDw
- UCkmaMkDzRzP4_AmrZVfwfcQ
- UCkoFA1Gy0hDCJYaK03NjjYg
- UCkorvwmoBSc4LTGA1SDTK4Q
- UCkpHjikWzPMBLswAu1O4Oyw
- UCkrPdy1XAEIyh91mxf_9OLQ
- UCkrkWsPiaBCN_6M34LQU3yw
- UCkwIqjiTLq4R8FrB6K4APNQ
- UClGJXPEYFjjhsvPN0WgBD-A
- UClKX8ESDQkqu0draap3YEHw
- UClWhT93wbu0YWdD1uX8Ogmw
- UCl_9bBCSS55nOg0bETREIbQ
- UClaluOXYumIh1hAMPgcxuLQ
- UCleItTVGpNwVuQll-41c9NA
- UClgihdkPzNDtuoQy4xDw5mA
- UClhhAwMk-G8pwGHG0stnF2g
- UCljvvURTJJQ9iYzXA1kBnLg
- UClmNjMqPfpcePn1JdRBq7mw
- UClozNP-QPyVatzpGKC25s0A
- UClqE1UOTbvSw57w4_nbWtVA
- UCluM_vhhRZCwhGwNspHc2PA
- UCm4JnxTxtvItQecKUc4zRhQ
- UCm6QQCLvdfm4e9nMJFd4nHg
- UCm99c6g9MKBL4lNTlWrjyFQ
- UCmJR6skOBuYS1PtFV0Rugbw
- UCmKdqsvmV6e7Pwy7N2PMnnA
- UCmKnJ1mLbnHNXS-fPNWO0OA
- UCmLv8hOZJCqZ9POmkZsCAMQ
- UCmMwQ1dpfAu4eYLWBiqF5lQ
- UCmNtZvZB8IUNJK-LP8EsCuQ
- UCmSCddOIsO15vJsFaC7fnOg
- UCmUk-VYGLE1pu3-13XpszQw
- UCmdsugNBIkepDFep1v4GakA
- UCmheCYT4HlbFi943lpH009Q
- UCmiPCj4-eMEduaUl_DozfOQ
- UCmyGZ0689ODyReHw3rsKLtQ
- UCmydrQwDJ12_8vAwRv-aqKw
- UCn6S357Qavdbjccl0YCfqjg
- UCnJriaofCXGuqniK5SIMinQ
- UCnM2Fy_-0dShpJiYOeFcWpA
- UCnS-sZJLnwQhzfo7b8sxhTg
- UCnZuiqr8-pnHZsfvhqU6OZw
- UCndbX0rrNObDBTEBYfniqLg
- UCngE8zkE4cUPgSSFAsGaJCA
- UCngME-1eOs4Skkx8JPGcjiQ
- UCnh8S07afaBnXfoiU_FDizQ
- UCnmgSO_4g6QcRzy0yFeglyA
- UCnrylwm0T6W15ue1GxJ0_9g
- UCnsAsKJ9nYda-7IOrw0JD5g
- UCnsEhLNp2-rjWo6CHgBFoMQ
- UCnsR0APfVzmTuYP0spNAK7w
- UCnwZZHboukKCsMSXYUVRCwA
- UCo2VRBas3X8OFc6SzA_v9vw
- UCo6p2NdDfoUvH2Iw3O3ipPg
- UCoA075gjqQO_1ai1_bnmhlw
- UCoQy7bIaDkPOszLEbJsWTtw
- UCoY97TRFC5U8oZc0JCUv50Q
- UCoYSJRscWd9m2ArB8M4XqSg
- UCofNexGUsTb8z0Qo4uclRIg
- UComIr_SYmKrR6PbX2AezIJg
- UCozS9yJ1nl6HXekd0tV3tRg
- UCp4IONH53iejeF2ApadLQJA
- UCpB959t8iPrxQWj7G6n0ctQ
- UCpCdknuBcSiYKpQewvTVjgw
- UCpEfywR5-8InJ_XMGXbqt2Q
- UCpJ0B78tuclUhIQA7XqQlXA
- UCphTF9wHwhCt-BzIq-s4V-g
- UCpnYAXukEoEq1wIvCQb4loA
- UCpvX-WQHi-Lz6wBbXUEJRfw
- UCq-RGlVvKGH9IyXNbhvX0cA
- UCqIKs7AA72QNBN2-QyZ7eng
- UCqOImP6uDXQxng62Q3bH8Vw
- UCqQzKnjSPjkJGMcjPg-Wktw
- UCqRiv7rQuxge63bqJ2hVNUQ
- UCqTA6JFpt6l4y0gz72AQswA
- UCqZXZB5TmNzcUzpJrsbmjjQ
- UCqdE3EBCwNWNBeo6Qq1gxOw
- UCqdteki6OaQSlSlzwfppN7A
- UCqhQRA_Y8Lyu5BYnFOpvtAQ
- UCqm8ofd19EKgkPWS8TPjVJg
- UCqpj_YyXYXg9irRH6PI45NA
- UCqvU9Uxf_8YJOq67S6qcrFw
- UCr1jF09uL7J_evqa_BgoSiQ
- UCr2amlwXxOx14mtt9FORipw
- UCr6n2gOy_WwuXFm-YjC28GQ
- UCr7cs39WsRhCr5mUMHDutMw
- UCrCV5tUDXg9d8vvbcoixJbQ
- UCrCzdjzB3drM2AzgU3Oizwg
- UCrH66H6nCG4JiPt7IofX5fg
- UCrIwTfEj9cmnz7gTf9KkBWA
- UCrQBgWbUI4K4qjuQLmVmqKA
- UCrXeEWfSZHP3cfe0bmgn0tQ
- UCrfRX1SX7jYVMZHtx8aahaw
- UCrgSjkvsbNJ7VLKI8jC6Hkg
- UCrn_dH5CiLC13GNimQvlVlg
- UCrniLr5HDebHfskhSSAAt0A
- UCrsAcO8rqzMkkbhPSUiFcSw
- UCrsthRFeiMdnfwOQ1FYkMGg
- UCrtY49ygqbYoISOFlybqSRQ
- UCrvCoQKM1E4UIE8s0eS7WLQ
- UCyGpRnHSOw0p56hevClKE9w
- UCyHf3-pvRysM2eQSCqAWi8Q
- UCyMDsH1Oyhz0oRyqhUB723w
- UCySJzQidzXp5qNTII3A0eFQ
- UCyZn4XpRRkgc7edhZzz7NBg
- UCyeVV8fpjad5v6J3eYbKYiQ
- UCyhVSnFMFOvlK56Pk4Ktk-g
- UCyiTWmZehWpNqGE3ruA8rqg
- UCyj4jRVO1P5_UuMVRKwmoqA
- UCylVqS5Hk_i175AyCeYKT2w
- UCyoyBYiR8VI9L4wPhNi5gPA
- UCyxv-Kecjm1eH83nmDmVlvA
- UCz2b1ZbJMT8ZRNJdbF7SouA
- UCz2f7fRuelDhZO1JSTh5Q4g
- UCz6B_SmmQca3Uv0a-GxlEzA
- UCzHH7HnQIX5F3vQLLayfj4w
- UCzJWy4r_V89YYt4GBxNaJfQ
- UCzN1hsvKfpcX0HXjzIqExNQ
- UCzUlyaNAdtHUbbhpG_xHqIA
- UCzV74pBOfwtAMuOm-Jg8gqg


## View recovery

Final prefix coverage 16.7150% of reference channels. Both cohorts used the same rule. Exact finite nonnegative whole count, signed SQLite integer storage. Both cohorts use view_parser.normalize.

| Cohort | Rows | Already valid | Recovered views | Still unusable views | Recovered posts | Still unusable posts | Unexplained |
|---|---:|---:|---:|---:|---:|---:|---:|
| legacy | 8,200,000 | 1,915,040 | 6,284,922 | 38 | 6,284,922 | 38 | 0 |
| extension | 3,345,873 | 0 | 3,345,855 | 18 | 3,345,855 | 18 | 0 |

View-only counts include posts without usable titles. Post counts require both title and views, before the study-window, category and boundary filters. A missing title and a missing count on the same post count once toward unusable posts.

Legacy reasons {'missing': 38}. Extension reasons {'missing': 18}. Legacy malformed/skipped counts remain unavailable. Cohorts use the first retained occurrence of each ID in source order. File-order bias remains.
