# TEST CASES
Given the following enums and functions:
```python
class VALIDATION_STATUS(StrEnum):
    UNCHANGED = "unchanged"
    CHANGED = "changed"
    DELETED = "deleted"
    UNKNOWN = "unknown"
    MALFORMED = "malformed"

class OSM_TYPES(StrEnum):
    NODE = "node"
    WAY = "way"
    RELATION = "relation"


def generate(osm_type: OSM_TYPES, osm_id: int, tags: str | None = None) -> str | None: ...

def validate(osmpid: str) -> str | None: ...
```


## `generate` function
To test the `generate` function, we use the following test cases:

| Test case name | Input Type | OSM Input ID   | Input tags                     | Expected result                                     | Generated OSMPID                                                     |
|----------------|------------|----------------|--------------------------------|-----------------------------------------------------|----------------------------------------------------------------------|
| `generate_001` | `relation` | `17175264`     | _(empty)_                      | ok.                                                 | `relation/17175264@3;2024-03-03T22:28:57Z`                           |
| `generate_002` | `relation` | `7175162`      | _(empty)_                      | `deleted`                                           | `relation/7175162@1;2025-09-15T13:31:40Z`                            |
| `generate_003` | `way`      | `4649684`      | _(empty)_                      | ok.                                                 | `way/4649684@78;2026-04-05T21:05:48Z`                                |
| `generate_004` | `node`     | `1156859279`   | _(empty)_                      | ok.                                                 | `node/1156859279@1;2011-02-16T22:08:09Z`                             |
| `generate_005` | `lol`      | `0`            | _(empty)_                      | `malformed` _(unknown type `lol`)_                  | _(no output)_                                                        |
| `generate_006` | `node`     | `0`            | _(empty)_                      | `malformed` _(unknown id `0`)_                      | _(no output)_                                                        |
| `generate_007` | `node`     | `999999999999` | _(empty)_                      | `malformed` _(unknown id `999999999999`)_           | _(no output)_                                                        |
| `generate_008` | `way`      | `105031896`    | `name`                         | ok.                                                 | `way/105031896@11;2024-10-25T09:41:02Z?name`                         |
| `generate_009` | `way`      | `105031896`    | `name&waterway`                | ok.                                                 | `way/105031896@11;2024-10-25T09:41:02Z?name&waterway`                |
| `generate_010` | `way`      | `105031896`    | `waterway&name`                | ok.                                                 | `way/105031896@11;2024-10-25T09:41:02Z?waterway&name`                |
| `generate_011` | `way`      | `105031896`    | `name&waterway=stream`         | ok.                                                 | `way/105031896@11;2024-10-25T09:41:02Z?name&waterway=stream`         |
| `generate_012` | `way`      | `105031896`    | `name=Rotbach&waterway`        | ok.                                                 | `way/105031896@11;2024-10-25T09:41:02Z?name=Rotbach&waterway`        |
| `generate_013` | `way`      | `105031896`    | `name=Rotbach&waterway=stream` | ok.                                                 | `way/105031896@11;2024-10-25T09:41:02Z?name=Rotbach&waterway=stream` |
| `generate_014` | `way`      | `4649684`      | `building`                     | `unknown` _(missing tag `building`)_                | _(no output)_                                                        |
| `generate_015` | `way`      | `4649684`      | `military=lol`                 | `changed` _(tag `military` has the value `range`)_  | `way/4649684@78;2026-04-05T21:05:48Z?military=range`                 |
| `generate_016` | `relation` | `10383346`     | _(empty)_                      | ok.                                                 | `relation/10383346@1;2019-12-07T13:12:00Z`                           |
| `generate_017` | `way`      | `753509483`    | _(empty)_                      | ok.                                                 | `way/753509483@1;2019-12-07T13:12:00Z`                               |
| `generate_018` | `way`      | `753509482`    | _(empty)_                      | ok.                                                 | `way/753509482@1;2019-12-07T13:12:00Z`                               |
| `generate_019` | `way`      | `41691860`     | _(empty)_                      | ok.                                                 | `way/753509482@17;2025-08-02T17:27:50Z`                              |
| `generate_020` | `way`      | `41691860`     | `alt_name`                     | ok.                                                 | `way/753509482@17;2025-08-02T17:27:50Z?alt_name`                     |
| `generate_021` | `way`      | `41691860`     | `alt_name=Swiss%20Pentagon`    | ok.                                                 | `way/753509482@17;2025-08-02T17:27:50Z?alt_name=Swiss%20Pentagon`    |


## `validate` function
To test the `validate` function, we use the following test cases:

| Test case name | Given input value (OSMPID)                                        | Validation result (and optional reason/explanation)| Corrected/revised OSMPID                                             |
|----------------|-------------------------------------------------------------------|----------------------------------------------------|----------------------------------------------------------------------|
| `validate_001` | `relation/17175264@1`                                             | `changed`                                          | `relation/17175264@2;2024-03-03T22:28:57Z`                           |
| `validate_002` | `relation/7175162@2`                                              | `deleted`                                          | `relation/7175162@2;2025-09-15T13:31:40Z`                            |
| `validate_003` | `way/4649684@70`                                                  | `changed`                                          | `way/4649684@78;2026-04-05T21:05:48Z`                                |
| `validate_004` | `relation/17175264@3;2024-03-03T22:28:57Z`                        | `unchanged`                                        | `relation/17175264@3;2024-03-03T22:28:57Z`                           |
| `validate_005` | `relation/7175162@1;2025-09-15T13:31:40Z`                         | `deleted`                                          | `relation/7175162@1;2025-09-15T13:31:40Z`                            |
| `validate_006` | `way/4649684@78;2026-04-05T21:05:48Z`                             | `unchanged`                                        | `way/4649684@78;2026-04-05T21:05:48Z`                                |
| `validate_007` | `way/4649684@78;2026-04-05T21:05:48Z?military=range`              | `unchanged`                                        | `way/4649684@78;2026-04-05T21:05:48Z?military=range`                 |
| `validate_008` | `way/4649684@78;2026-04-05T21:05:48Z?military`                    | `unchanged`                                        | `way/4649684@78;2026-04-05T21:05:48Z?military`                       |
| `validate_009` | `way/4649684@1;2007-05-25T17:40:52Z`                              | `changed`                                          | `way/4649684@78;2026-04-05T21:05:48Z`                                |
| `validate_010` | `way/4649684@78;2026-04-05T21:05:48Z?building`                    | `changed`                                          | `way/4649684@78;2026-04-05T21:05:48Z`                                |
| `validate_011` | `way/4649684@9999`                                                | `changed` or `unknown` (unknown version)           | `way/4649684@78;2026-04-05T21:05:48Z`                                |
| `validate_012` | `way/4649684;2099-12-31T23:59:59Z`                                | `malformed`                                        | _(no output)_                                                        |
| `validate_013` | `node/1156859279@1;2011-02-16T22:08:09Z`                          | `unchanged`                                        | `node/1156859279@1;2011-02-16T22:08:09Z`                             |
| `validate_014` | `way/105031896@11;2024-10-25T09:41:02Z`                           | `changed` (child node `1026123456` updated)        | `way/105031896@11;2026-05-29T09:57:44Z`                              |
| `validate_015` | `node/1026123456@1;2010-12-07T09:35:17Z`                          | `changed`                                          | `node/1026123456@2;2026-05-29T09:57:44Z`                             |
| `validate_016` | `lol/0`                                                           | `malformed`                                        | _(no output)_                                                        |
| `validate_017` | `way/0@x`                                                         | `malformed`                                        | _(no output)_                                                        |
| `validate_018` | `way/0@0;x`                                                       | `malformed`                                        | _(no output)_                                                        |
| `validate_019` | `way/0@0;0000-000-00-00`                                          | `malformed`                                        | _(no output)_                                                        |
| `validate_020` | `way/0@0?`                                                        | `malformed`                                        | _(no output)_                                                        |
| `validate_021` | `way/0@0?=`                                                       | `malformed`                                        | _(no output)_                                                        |
| `validate_022` | `way/0@0?&`                                                       | `malformed`                                        | _(no output)_                                                        |
| `validate_023` | `way/0@0?=&`                                                      | `malformed`                                        | _(no output)_                                                        |
| `validate_024` | `way/0@0?&=`                                                      | `malformed`                                        | _(no output)_                                                        |
| `validate_025` | `way/0@0?=&=`                                                     | `malformed`                                        | _(no output)_                                                        |
| `validate_026` | `way/0@0&=`                                                       | `malformed`                                        | _(no output)_                                                        |
| `validate_027` | `way/0@0&=val`                                                    | `malformed`                                        | _(no output)_                                                        |
| `validate_028` | `way/0@0?=val`                                                    | `malformed`                                        | _(no output)_                                                        |
| `validate_029` | `way/0@0?x?y`                                                     | `malformed`                                        | _(no output)_                                                        |
| `validate_030` | `way/105031896@1?name`                                            | `changed` (child node `1026123456` updated)        | `way/105031896@11;2026-05-29T09:57:44Z?name`                         |
| `validate_031` | `way/105031896@1?name&waterway`                                   | `changed` (child node `1026123456` updated)        | `way/105031896@11;2026-05-29T09:57:44Z?name&waterway`                |
| `validate_032` | `way/105031896@1?waterway&name`                                   | `changed` (child node `1026123456` updated)        | `way/105031896@11;2026-05-29T09:57:44Z?waterway&name`                |
| `validate_033` | `way/105031896@1?name&waterway=stream`                            | `changed` (child node `1026123456` updated)        | `way/105031896@11;2026-05-29T09:57:44Z?name&waterway=stream`         |
| `validate_034` | `way/105031896@1?name=Rotbach&waterway`                           | `changed` (child node `1026123456` updated)        | `way/105031896@11;2026-05-29T09:57:44Z?name=Rotbach&waterway`        |
| `validate_035` | `way/105031896@1?name=Rotbach&waterway=stream`                    | `changed` (child node `1026123456` updated)        | `way/105031896@11;2026-05-29T09:57:44Z?name=Rotbach&waterway=stream` |
| `validate_036` | `way/753509482@17;2025-08-02T17:27:50Z?alt_name`                  | `unchanged`                                        | `way/753509482@17;2025-08-02T17:27:50Z?alt_name`                     |
| `validate_037` | `way/753509482@17;2025-08-02T17:27:50Z?alt_name=Swiss%20Pentagon` | `unchanged`                                        | `way/753509482@17;2025-08-02T17:27:50Z?alt_name=Swiss%20Pentagon`    |
| `validate_038` | `way/256675429`                                                   | `malformed`                                        | _(no output)_                                                        |
| `validate_039` | `way/256675429@1`                                                 | `changed`                                          | `way/256675429@6;2021-03-23T23:19:53Z`                               |
| `validate_040` | `way/256675429@6`                                                 | `changed`                                          | `way/256675429@6;2021-03-23T23:19:53Z`                               |
| `validate_041` | `way/256675429@6?military`                                        | `changed`                                          | `way/256675429@6;2021-03-23T23:19:53Z?military`                      |
| `validate_042` | `way/256675429@6?military=barracks`                               | `changed`                                          | `way/256675429@6;2021-03-23T23:19:53Z?military=barracks`             |
| `validate_043` | `way/256675429@6?military=surveillience`                          | `changed`                                          | `way/256675429@6;2021-03-23T23:19:53Z?military=barracks`             |
| `validate_044` | `way/256675429@5;2019-02-07T09:10:42Z?military=surveillience`     | `changed`                                          | `way/256675429@6;2021-03-23T23:19:53Z?military=barracks`             |
| `validate_045` | `way/256675429@6;2021-03-23T23:19:53Z`                            | `unchanged`                                        | `way/256675429@6;2021-03-23T23:19:53Z`                               |
| `validate_046` | `way/256675429@6;2021-03-23T23:19:53Z?military`                   | `unchanged`                                        | `way/256675429@6;2021-03-23T23:19:53Z?military`                      |
| `validate_047` | `way/256675429@6;2021-03-23T23:19:53Z?military=surveillience`     | `changed`                                          | `way/256675429@6;2021-03-23T23:19:53Z?military=barracks`             |
| `validate_048` | `way/256675429@6;2021-03-23T23:19:53Z?military=barracks`          | `unchanged`                                        | `way/256675429@6;2021-03-23T23:19:53Z?military=barracks`             |



edge case: `node/1026123456` is a child of `way/105031896` and has been updated at `2026-05-29T09:57:44Z`, but `way/105031896` is "stuck" on `2024-10-25T09:41:02Z`.
