# TEST CASES

## `generate` function

| given               | expected                                                           | result                                     |
|---------------------|--------------------------------------------------------------------|--------------------------------------------|
| `relation/17175264` | deleted: `false`, version: `3`,  timestamp: `2024-03-03T22:28:57Z` | `relation/17175264@3;2024-03-03T22:28:57Z` |
| `relation/7175162`  | deleted: `true`,  version: `1`,  timestamp: `2025-09-15T13:31:40Z` | `relation/7175162@1;2025-09-15T13:31:40Z`  |
| `way/4649684`       | deleted: `false`, version: `78`, timestamp: `2026-04-05T21:05:48Z` | `way/4649684@78;2026-04-05T21:05:48Z`      |


## `validate` function

| given                                                | result / reason                      | corrected/revised output                   |
|------------------------------------------------------|--------------------------------------|--------------------------------------------|
| `relation/17175264`                                  | `updated/changed`                    | `relation/17175264@3;2024-03-03T22:28:57Z` |
| `relation/7175162`                                   | `deleted`                            | `relation/7175162@1;2025-09-15T13:31:40Z`  |
| `way/4649684`                                        | `updated/changed`                    | `way/4649684@78;2026-04-05T21:05:48Z`      |
| `relation/17175264@3;2024-03-03T22:28:57Z`           | `ok`                                 |                                            |
| `relation/7175162@1;2025-09-15T13:31:40Z`            | `deleted`                            |                                            |
| `way/4649684@78;2026-04-05T21:05:48Z`                | `ok`                                 |                                            |
| `way/4649684@78;2026-04-05T21:05:48Z?military=range` | `ok`                                 |                                            |
| `way/4649684@78;2026-04-05T21:05:48Z?military`       | `ok`                                 |                                            |
| `way/4649684@1;2007-05-25T17:40:52Z`                 | `updated/changed`                    | `way/4649684@78;2026-04-05T21:05:48Z`      |
| `way/4649684@78;2026-04-05T21:05:48Z?building`       | `not found`                          |                                            |
| `way/4649684@9999`                                   | `updated/changed`, unknown version   | `way/4649684@78;2026-04-05T21:05:48Z`      |
| `way/4649684;2099-12-31T23:59:59Z`                   | `updated/changed`, unknown timestamp | `way/4649684@78;2026-04-05T21:05:48Z`      |



TBD: other wrong child timestamps (but older) or
