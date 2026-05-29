# TEST CASES

## `generate` function

| No. | given                                              | expected                                             | result                                                               |
|-----|----------------------------------------------------|------------------------------------------------------|----------------------------------------------------------------------|
|`#01`| `relation/17175264`                                | ok.                                                  | `relation/17175264@3;2024-03-03T22:28:57Z`                           |
|`#02`| `relation/7175162`                                 | `Deleted`                                            | `relation/7175162@1;2025-09-15T13:31:40Z`                            |
|`#03`| `way/4649684`                                      | ok.                                                  | `way/4649684@78;2026-04-05T21:05:48Z`                                |
|`#04`| `node/1156859279`                                  | ok.                                                  | `node/1156859279@1;2011-02-16T22:08:09Z`                             |
|`#05`| `lol/0`                                            | _(error: unknown type `lol`)_                        | _(no output)_                                                        |
|`#06`| `node/999999999999`                                | _(error: unknown id `999999999999`)_                 | _(no output)_                                                        |
|`#07`| `way/105031896?name`                               | ok.                                                  | `way/105031896@11;2024-10-25T09:41:02Z?name`                         |
|`#08`| `way/105031896?name&waterway`                      | ok.                                                  | `way/105031896@11;2024-10-25T09:41:02Z?name&waterway`                |
|`#09`| `way/105031896?waterway&name`                      | ok.                                                  | `way/105031896@11;2024-10-25T09:41:02Z?waterway&name`                |
|`#10`| `way/105031896?name&waterway=stream`               | ok.                                                  | `way/105031896@11;2024-10-25T09:41:02Z?name&waterway=stream`         |
|`#11`| `way/105031896?name=Rotbach&waterway`              | ok.                                                  | `way/105031896@11;2024-10-25T09:41:02Z?name=Rotbach&waterway`        |
|`#12`| `way/105031896?name=Rotbach&waterway=stream`       | ok.                                                  | `way/105031896@11;2024-10-25T09:41:02Z?name=Rotbach&waterway=stream` |
|`#13`| `way/4649684?building`                             | _(not found. missing tag `building`)_                | _(no output)_                                                        |
|`#14`| `way/4649684?military=lol`                         | _(not found. tag `military` has the value `range`)_  | _(no output)_                                                        |
|`#15`| `relation/10383346`                                | ok.                                                  | `relation/10383346@1;2019-12-07T13:12:00Z`                           |
|`#16`| `way/753509483`                                    | ok.                                                  | `way/753509483@1;2019-12-07T13:12:00Z`                               |
|`#17`| `way/753509482`                                    | ok.                                                  | `way/753509482@1;2019-12-07T13:12:00Z`                           |


## `validate` function

| No. | given                                                | result / reason                                    | corrected/revised output                                             |
|-----|------------------------------------------------------|----------------------------------------------------|----------------------------------------------------------------------|
|`#01`| `relation/17175264`                                  | `Changed`                                          | `relation/17175264@2;2024-03-03T22:28:57Z`                           |
|`#02`| `relation/7175162`                                   | `Deleted`                                          | `relation/7175162@2;2025-09-15T13:31:40Z`                            |
|`#03`| `way/4649684`                                        | `Changed`                                          | `way/4649684@78;2026-04-05T21:05:48Z`                                |
|`#04`| `relation/17175264@3;2024-03-03T22:28:57Z`           | `Unchanged`                                        | `relation/17175264@3;2024-03-03T22:28:57Z`                           |
|`#05`| `relation/7175162@1;2025-09-15T13:31:40Z`            | `Deleted`                                          | `relation/7175162@1;2025-09-15T13:31:40Z`                            |
|`#06`| `way/4649684@78;2026-04-05T21:05:48Z`                | `Unchanged`                                        | `way/4649684@78;2026-04-05T21:05:48Z`                                |
|`#07`| `way/4649684@78;2026-04-05T21:05:48Z?military=range` | `Unchanged`                                        | `way/4649684@78;2026-04-05T21:05:48Z?military=range`                 |
|`#08`| `way/4649684@78;2026-04-05T21:05:48Z?military`       | `Unchanged`                                        | `way/4649684@78;2026-04-05T21:05:48Z?military`                       |
|`#09`| `way/4649684@1;2007-05-25T17:40:52Z`                 | `Changed`                                          | `way/4649684@78;2026-04-05T21:05:48Z`                                |
|`#10`| `way/4649684@78;2026-04-05T21:05:48Z?building`       | `Changed`                                          | `way/4649684@78;2026-04-05T21:05:48Z`                                |
|`#11`| `way/4649684@9999`                                   | `Changed` or `Unknown` (unknown version)           | `way/4649684@78;2026-04-05T21:05:48Z`                                |
|`#12`| `way/4649684;2099-12-31T23:59:59Z`                   | `Changed` or `Unknown` (unknown timestamp)         | `way/4649684@78;2026-04-05T21:05:48Z`                                |
|`#13`| `node/1156859279@1;2011-02-16T22:08:09Z`             | `Unchanged`                                        | `node/1156859279@1;2011-02-16T22:08:09Z`                             |
|`#14`| `way/105031896@11;2024-10-25T09:41:02Z`              | `Changed`, child node `1026123456` updated         | `way/105031896@11;2026-05-29T09:57:44Z`                              |
|`#15`| `node/1026123456@1;2010-12-07T09:35:17Z`             | `Changed`                                          | `node/1026123456@2;2026-05-29T09:57:44Z`                             |
|`#16`| `lol/0`                                              | `Malformed ID`                                     | _(no output)_                                                        |
|`#17`| `way/0@x`                                            | `Malformed ID`                                     | _(no output)_                                                        |
|`#18`| `way/0@0;x`                                          | `Malformed ID`                                     | _(no output)_                                                        |
|`#19`| `way/0@0;0000-000-00-00`                             | `Malformed ID`                                     | _(no output)_                                                        |
|`#20`| `way/0@0?`                                           | `Malformed ID`                                     | _(no output)_                                                        |
|`#21`| `way/0@0?=`                                          | `Malformed ID`                                     | _(no output)_                                                        |
|`#22`| `way/0@0?&`                                          | `Malformed ID`                                     | _(no output)_                                                        |
|`#23`| `way/0@0?=&`                                         | `Malformed ID`                                     | _(no output)_                                                        |
|`#24`| `way/0@0?&=`                                         | `Malformed ID`                                     | _(no output)_                                                        |
|`#25`| `way/0@0?=&=`                                        | `Malformed ID`                                     | _(no output)_                                                        |
|`#26`| `way/0@0&=`                                          | `Malformed ID`                                     | _(no output)_                                                        |
|`#27`| `way/0@0&=val`                                       | `Malformed ID`                                     | _(no output)_                                                        |
|`#28`| `way/0@0?=val`                                       | `Malformed ID`                                     | _(no output)_                                                        |
|`#29`| `way/0@0?x?y`                                        | `Malformed ID`                                     | _(no output)_                                                        |
|`#30`| `way/105031896?name`                                 | `Changed`                                          | `way/105031896@11;2024-10-25T09:41:02Z?name`                         |
|`#31`| `way/105031896?name&waterway`                        | `Changed`                                          | `way/105031896@11;2024-10-25T09:41:02Z?name&waterway`                |
|`#32`| `way/105031896?waterway&name`                        | `Changed`                                          | `way/105031896@11;2024-10-25T09:41:02Z?waterway&name`                |
|`#33`| `way/105031896?name&waterway=stream`                 | `Changed`                                          | `way/105031896@11;2024-10-25T09:41:02Z?name&waterway=stream`         |
|`#34`| `way/105031896?name=Rotbach&waterway`                | `Changed`                                          | `way/105031896@11;2024-10-25T09:41:02Z?name=Rotbach&waterway`        |
|`#35`| `way/105031896?name=Rotbach&waterway=stream`         | `Changed`                                          | `way/105031896@11;2024-10-25T09:41:02Z?name=Rotbach&waterway=stream` |


edge case: `node/1026123456` is a child of `way/105031896` and has been updated at `2026-05-29T09:57:44Z`, but `way/105031896` is "stuck" on `2024-10-25T09:41:02Z`.
