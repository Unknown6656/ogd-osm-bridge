# TEST CASES

## `generate` function

| given               | expected                                                           | result                                     |
|---------------------|--------------------------------------------------------------------|--------------------------------------------|
| `relation/17175264` | deleted: `false`, version: `3`,  timestamp: `2024-03-03T22:28:57Z` | `relation/17175264@3;2024-03-03T22:28:57Z` |
| `relation/7175162`  | deleted: `true`,  version: `1`,  timestamp: `2025-09-15T13:31:40Z` | `relation/7175162@1;2025-09-15T13:31:40Z`  |
| `way/4649684`       | deleted: `false`, version: `78`, timestamp: `2026-04-05T21:05:48Z` | `way/4649684@78;2026-04-05T21:05:48Z`      |
| `node/1156859279`   | deleted: `false`, version: `1`,  timestamp: `2011-02-16T22:08:09Z` | `node/1156859279@1;2011-02-16T22:08:09Z`   |


## `validate` function

| given                                                | result / reason                                    | corrected/revised output                             |
|------------------------------------------------------|----------------------------------------------------|------------------------------------------------------|
| `relation/17175264`                                  | `Changed`                                          | `relation/17175264@3;2024-03-03T22:28:57Z`           |
| `relation/7175162`                                   | `Deleted`                                          | `relation/7175162@1;2025-09-15T13:31:40Z`            |
| `way/4649684`                                        | `Changed`                                          | `way/4649684@78;2026-04-05T21:05:48Z`                |
| `relation/17175264@3;2024-03-03T22:28:57Z`           | `Unchanged`                                        | `relation/17175264@3;2024-03-03T22:28:57Z`           |
| `relation/7175162@1;2025-09-15T13:31:40Z`            | `Deleted`                                          | `relation/7175162@1;2025-09-15T13:31:40Z`            |
| `way/4649684@78;2026-04-05T21:05:48Z`                | `Unchanged`                                        | `way/4649684@78;2026-04-05T21:05:48Z`                |
| `way/4649684@78;2026-04-05T21:05:48Z?military=range` | `Unchanged`                                        | `way/4649684@78;2026-04-05T21:05:48Z?military=range` |
| `way/4649684@78;2026-04-05T21:05:48Z?military`       | `Unchanged`                                        | `way/4649684@78;2026-04-05T21:05:48Z?military`       |
| `way/4649684@1;2007-05-25T17:40:52Z`                 | `Changed`                                          | `way/4649684@78;2026-04-05T21:05:48Z`                |
| `way/4649684@78;2026-04-05T21:05:48Z?building`       | `Unknown`                                          | _(no output)_                                        |
| `way/4649684@9999`                                   | `Changed` or `Unknown` (unknown version)           | `way/4649684@78;2026-04-05T21:05:48Z`                |
| `way/4649684;2099-12-31T23:59:59Z`                   | `Changed` or `Unknown` (unknown timestamp)         | `way/4649684@78;2026-04-05T21:05:48Z`                |
| `node/1156859279@1;2011-02-16T22:08:09Z`             | `Unchanged`                                        | `node/1156859279@1;2011-02-16T22:08:09Z`             |
| `way/105031896@11;2024-10-25T09:41:02Z`              | `Changed`, child node `1026123456` updated         | `way/105031896@11;2026-05-29T09:57:44Z`              |
| `node/1026123456@1;2010-12-07T09:35:17Z`             | `Changed`                                          | `node/1026123456@2;2026-05-29T09:57:44Z`             |
| `lol/0`                                              | `Malformed ID`                                     | _(no output)_                                        |
| `way/0@x`                                            | `Malformed ID`                                     | _(no output)_                                        |
| `way/0@0;x`                                          | `Malformed ID`                                     | _(no output)_                                        |
| `way/0@0;0000-000-00-00`                             | `Malformed ID`                                     | _(no output)_                                        |
| `way/0@0?`                                           | `Malformed ID`                                     | _(no output)_                                        |
| `way/0@0?=`                                          | `Malformed ID`                                     | _(no output)_                                        |
| `way/0@0?&`                                          | `Malformed ID`                                     | _(no output)_                                        |
| `way/0@0?=&`                                         | `Malformed ID`                                     | _(no output)_                                        |
| `way/0@0?&=`                                         | `Malformed ID`                                     | _(no output)_                                        |
| `way/0@0?=&=`                                        | `Malformed ID`                                     | _(no output)_                                        |
| `way/0@0&=`                                          | `Malformed ID`                                     | _(no output)_                                        |
| `way/0@0&=val`                                       | `Malformed ID`                                     | _(no output)_                                        |
| `way/0@0?=val`                                       | `Malformed ID`                                     | _(no output)_                                        |

edge case: `node/1026123456` is a child of `way/105031896` and has been updated at `2026-05-29T09:57:44Z`, but `way/105031896` is "stuck" on `2024-10-25T09:41:02Z`.


