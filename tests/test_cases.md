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

| Test case name | CH? | Input Type | OSM Input ID   | Input tags                     | Expected result                                     | Generated OSMPID                                                     |
|----------------|-----|------------|----------------|--------------------------------|-----------------------------------------------------|----------------------------------------------------------------------|
| `generate_001` | yes | `relation` | `17175264`     | _(empty)_                      | ok.                                                 | `relation/17175264@3;2024-03-03T22:28:57Z`                           |
| `generate_002` | yes | `relation` | `7175162`      | _(empty)_                      | `deleted`                                           | `relation/7175162@1;2025-09-15T13:31:40Z`                            |
| `generate_003` | no  | `way`      | `4649684`      | _(empty)_                      | ok.                                                 | `way/4649684@78;2026-04-05T21:05:48Z`                                |
| `generate_004` | yes | `node`     | `1156859279`   | _(empty)_                      | ok.                                                 | `node/1156859279@1;2011-02-16T22:08:09Z`                             |
| `generate_005` | --  | `lol`      | `0`            | _(empty)_                      | `malformed` _(unknown type `lol`)_                  | _(no output)_                                                        |
| `generate_006` | --  | `node`     | `999999999999` | _(empty)_                      | `malformed` _(unknown id `999999999999`)_           | _(no output)_                                                        |
| `generate_007` | yes | `way`      | `105031896`    | `name`                         | ok.                                                 | `way/105031896@11;2024-10-25T09:41:02Z?name`                         |
| `generate_008` | yes | `way`      | `105031896`    | `name&waterway`                | ok.                                                 | `way/105031896@11;2024-10-25T09:41:02Z?name&waterway`                |
| `generate_009` | yes | `way`      | `105031896`    | `waterway&name`                | ok.                                                 | `way/105031896@11;2024-10-25T09:41:02Z?waterway&name`                |
| `generate_010` | yes | `way`      | `105031896`    | `name&waterway=stream`         | ok.                                                 | `way/105031896@11;2024-10-25T09:41:02Z?name&waterway=stream`         |
| `generate_011` | yes | `way`      | `105031896`    | `name=Rotbach&waterway`        | ok.                                                 | `way/105031896@11;2024-10-25T09:41:02Z?name=Rotbach&waterway`        |
| `generate_012` | yes | `way`      | `105031896`    | `name=Rotbach&waterway=stream` | ok.                                                 | `way/105031896@11;2024-10-25T09:41:02Z?name=Rotbach&waterway=stream` |
| `generate_013` | no  | `way`      | `4649684`      | `building`                     | `unknown` _(missing tag `building`)_                | _(no output)_                                                        |
| `generate_014` | no  | `way`      | `4649684`      | `military=lol`                 | `changed` _(tag `military` has the value `range`)_  | `way/4649684@78;2026-04-05T21:05:48Z?military=range`                 |
| `generate_015` | no  | `relation` | `10383346`     | _(empty)_                      | ok.                                                 | `relation/10383346@1;2019-12-07T13:12:00Z`                           |
| `generate_016` | no  | `way`      | `753509483`    | _(empty)_                      | ok.                                                 | `way/753509483@1;2019-12-07T13:12:00Z`                               |
| `generate_017` | no  | `way`      | `753509482`    | _(empty)_                      | ok.                                                 | `way/753509482@1;2019-12-07T13:12:00Z`                               |
| `generate_018` | yes | `way`      | `41691860`     | _(empty)_                      | ok.                                                 | `way/41691860@17;2025-08-02T17:27:50Z`                               |
| `generate_019` | yes | `way`      | `41691860`     | `alt_name`                     | ok.                                                 | `way/41691860@17;2025-08-02T17:27:50Z?alt_name`                      |
| `generate_020` | yes | `way`      | `41691860`     | `alt_name=Swiss%20Pentagon`    | ok.                                                 | `way/41691860@17;2025-08-02T17:27:50Z?alt_name=Swiss%20Pentagon`     |
| `generate_021` | --  | `node`     | `0`            | _(empty)_                      | `malformed` _(unknown id `0`)_                      | _(no output)_                                                        |
| `generate_022` | yes | `node`     | `1483220650`   | `=`                            | `malformed`                                         | _(no output)_                                                        |
| `generate_023` | yes | `node`     | `1483220650`   | `=gate`                        | `malformed`                                         | _(no output)_                                                        |
| `generate_024` | yes | `node`     | `1483220650`   | `&=`                           | `malformed`                                         | _(no output)_                                                        |
| `generate_025` | yes | `node`     | `1483220650`   | `&=gate`                       | `malformed`                                         | _(no output)_                                                        |
| `generate_026` | yes | `node`     | `1483220650`   | `barrier=`                     | `malformed`                                         | _(no output)_                                                        |
| `generate_027` | yes | `node`     | `1483220650`   | `barrier=&=`                   | `malformed`                                         | _(no output)_                                                        |
| `generate_028` | yes | `node`     | `1483220650`   | `barrier=&=gate`               | `malformed`                                         | _(no output)_                                                        |


## `validate` function
To test the `validate` function, we use the following test cases:

| Test case name | CH? | Given input value (OSMPID)                                           | Validation result (and optional reason/explanation)| Corrected/revised OSMPID                                             |
|----------------|-----|----------------------------------------------------------------------|----------------------------------------------------|----------------------------------------------------------------------|
| `validate_001` | yes | `relation/17175264@1`                                                | `changed`                                          | `relation/17175264@2;2024-03-03T22:28:57Z`                           |
| `validate_002` | yes | `relation/7175162@2`                                                 | `deleted`                                          | `relation/7175162@2;2025-09-15T13:31:40Z`                            |
| `validate_003` | no  | `way/4649684@70`                                                     | `changed`                                          | `way/4649684@78;2026-04-05T21:05:48Z`                                |
| `validate_004` | yes | `relation/17175264@2;2024-03-03T22:28:57Z`                           | `unchanged`                                        | `relation/17175264@2;2024-03-03T22:28:57Z`                           |
| `validate_005` | yes | `relation/7175162@1;2025-09-15T13:31:40Z`                            | `deleted`                                          | `relation/7175162@1;2025-09-15T13:31:40Z`                            |
| `validate_006` | no  | `way/4649684@78;2026-04-05T21:05:48Z`                                | `unchanged`                                        | `way/4649684@78;2026-04-05T21:05:48Z`                                |
| `validate_007` | no  | `way/4649684@78;2026-04-05T21:05:48Z?military=range`                 | `unchanged`                                        | `way/4649684@78;2026-04-05T21:05:48Z?military=range`                 |
| `validate_008` | no  | `way/4649684@78;2026-04-05T21:05:48Z?military`                       | `unchanged`                                        | `way/4649684@78;2026-04-05T21:05:48Z?military`                       |
| `validate_009` | no  | `way/4649684@1;2007-05-25T17:40:52Z`                                 | `changed`                                          | `way/4649684@78;2026-04-05T21:05:48Z`                                |
| `validate_010` | no  | `way/4649684@78;2026-04-05T21:05:48Z?building`                       | `changed`                                          | `way/4649684@78;2026-04-05T21:05:48Z`                                |
| `validate_011` | no  | `way/4649684@9999`                                                   | `changed` or `unknown` (unknown version)           | `way/4649684@78;2026-04-05T21:05:48Z`                                |
| `validate_012` | no  | `way/4649684;2099-12-31T23:59:59Z`                                   | `malformed`                                        | _(no output)_                                                        |
| `validate_013` | yes | `node/1156859279@1;2011-02-16T22:08:09Z`                             | `unchanged`                                        | `node/1156859279@1;2011-02-16T22:08:09Z`                             |
| `validate_014` | yes | `way/105031896@11;2024-10-25T09:41:02Z`                              | `changed` (child node `1026123456` updated)        | `way/105031896@11;2026-05-29T09:57:44Z`                              |
| `validate_015` | yes | `node/1026123456@1;2010-12-07T09:35:17Z`                             | `changed`                                          | `node/1026123456@2;2011-02-16T22:08:09Z`                             |
| `validate_016` | --  | `lol/0`                                                              | `malformed`                                        | _(no output)_                                                        |
| `validate_017` | --  | `way/0@x`                                                            | `malformed`                                        | _(no output)_                                                        |
| `validate_018` | --  | `way/0@0;x`                                                          | `malformed`                                        | _(no output)_                                                        |
| `validate_019` | --  | `way/0@0;0000-000-00-00`                                             | `malformed`                                        | _(no output)_                                                        |
| `validate_020` | --  | `way/0@0?`                                                           | `malformed`                                        | _(no output)_                                                        |
| `validate_021` | --  | `way/0@0?=`                                                          | `malformed`                                        | _(no output)_                                                        |
| `validate_022` | --  | `way/0@0?&`                                                          | `malformed`                                        | _(no output)_                                                        |
| `validate_023` | --  | `way/0@0?=&`                                                         | `malformed`                                        | _(no output)_                                                        |
| `validate_024` | --  | `way/0@0?&=`                                                         | `malformed`                                        | _(no output)_                                                        |
| `validate_025` | --  | `way/0@0?=&=`                                                        | `malformed`                                        | _(no output)_                                                        |
| `validate_026` | --  | `way/0@0&=`                                                          | `malformed`                                        | _(no output)_                                                        |
| `validate_027` | --  | `way/0@0&=val`                                                       | `malformed`                                        | _(no output)_                                                        |
| `validate_028` | --  | `way/0@0?=val`                                                       | `malformed`                                        | _(no output)_                                                        |
| `validate_029` | --  | `way/0@0?x?y`                                                        | `malformed`                                        | _(no output)_                                                        |
| `validate_030` | yes | `way/105031896@1?name`                                               | `changed` (child node `1026123456` updated)        | `way/105031896@11;2026-05-29T09:57:44Z?name`                         |
| `validate_031` | yes | `way/105031896@1?name&waterway`                                      | `changed` (child node `1026123456` updated)        | `way/105031896@11;2026-05-29T09:57:44Z?name&waterway`                |
| `validate_032` | yes | `way/105031896@1?waterway&name`                                      | `changed` (child node `1026123456` updated)        | `way/105031896@11;2026-05-29T09:57:44Z?waterway&name`                |
| `validate_033` | yes | `way/105031896@1?name&waterway=stream`                               | `changed` (child node `1026123456` updated)        | `way/105031896@11;2026-05-29T09:57:44Z?name&waterway=stream`         |
| `validate_034` | yes | `way/105031896@1?name=Rotbach&waterway`                              | `changed` (child node `1026123456` updated)        | `way/105031896@11;2026-05-29T09:57:44Z?name=Rotbach&waterway`        |
| `validate_035` | yes | `way/105031896@1?name=Rotbach&waterway=stream`                       | `changed` (child node `1026123456` updated)        | `way/105031896@11;2026-05-29T09:57:44Z?name=Rotbach&waterway=stream` |
| `validate_036` | no  | `way/753509482@17;2025-08-02T17:27:50Z?alt_name`                     | `unchanged`                                        | `way/753509482@17;2025-08-02T17:27:50Z?alt_name`                     |
| `validate_037` | no  | `way/753509482@17;2025-08-02T17:27:50Z?alt_name=Swiss%20Pentagon`    | `unchanged`                                        | `way/753509482@17;2025-08-02T17:27:50Z?alt_name=Swiss%20Pentagon`    |
| `validate_038` | yes | `way/256675429`                                                      | `malformed`                                        | _(no output)_                                                        |
| `validate_039` | yes | `way/256675429@1`                                                    | `changed`                                          | `way/256675429@6;2021-03-23T23:19:53Z`                               |
| `validate_040` | yes | `way/256675429@6`                                                    | `changed`                                          | `way/256675429@6;2021-03-23T23:19:53Z`                               |
| `validate_041` | yes | `way/256675429@6?military`                                           | `changed`                                          | `way/256675429@6;2021-03-23T23:19:53Z?military`                      |
| `validate_042` | yes | `way/256675429@6?military=barracks`                                  | `changed`                                          | `way/256675429@6;2021-03-23T23:19:53Z?military=barracks`             |
| `validate_043` | yes | `way/256675429@6?military=surveillience`                             | `changed`                                          | `way/256675429@6;2021-03-23T23:19:53Z?military=barracks`             |
| `validate_044` | yes | `way/256675429@5;2019-02-07T09:10:42Z?military=surveillience`        | `changed`                                          | `way/256675429@6;2021-03-23T23:19:53Z?military=barracks`             |
| `validate_045` | yes | `way/256675429@6;2021-03-23T23:19:53Z`                               | `unchanged`                                        | `way/256675429@6;2021-03-23T23:19:53Z`                               |
| `validate_046` | yes | `way/256675429@6;2021-03-23T23:19:53Z?military`                      | `unchanged`                                        | `way/256675429@6;2021-03-23T23:19:53Z?military`                      |
| `validate_047` | yes | `way/256675429@6;2021-03-23T23:19:53Z?military=surveillience`        | `changed`                                          | `way/256675429@6;2021-03-23T23:19:53Z?military=barracks`             |
| `validate_048` | yes | `way/256675429@6;2021-03-23T23:19:53Z?military=barracks`             | `unchanged`                                        | `way/256675429@6;2021-03-23T23:19:53Z?military=barracks`             |
| `validate_049` | yes | `node/1483220650@4;2013-09-20T10:38:14Z?=`                           | `malformed`                                        | _(no output)_                                                        |
| `validate_050` | yes | `node/1483220650@4;2013-09-20T10:38:14Z?=gate`                       | `malformed`                                        | _(no output)_                                                        |
| `validate_051` | yes | `node/1483220650@4;2013-09-20T10:38:14Z?&=`                          | `malformed`                                        | _(no output)_                                                        |
| `validate_052` | yes | `node/1483220650@4;2013-09-20T10:38:14Z?&=gate`                      | `malformed`                                        | _(no output)_                                                        |
| `validate_053` | yes | `node/1483220650@4;2013-09-20T10:38:14Z?barrier=`                    | `malformed`                                        | _(no output)_                                                        |
| `validate_054` | yes | `node/1483220650@4;2013-09-20T10:38:14Z?barrier=&=`                  | `malformed`                                        | _(no output)_                                                        |
| `validate_055` | yes | `node/1483220650@4;2013-09-20T10:38:14Z?barrier=&=gate`              | `malformed`                                        | _(no output)_                                                        |
| `validate_056` | yes | `node/2473460956@1;2013-09-27T12:33:34Z`                             | `unchanged`                                        | `node/2473460956@1;2013-09-27T12:33:34Z`                             |
| `validate_056` | yes | `node/2473460956@1;2013-09-27T12:33:34Z`                             | `unchanged`                                        | `node/2473460956@1;2013-09-27T12:33:34Z`                             |
| `validate_057` | yes | `node/2473460956@1;2013-09-27T12:33:34Z?man_made`                    | `unchanged`                                        | `node/2473460956@1;2013-09-27T12:33:34Z?man_made`                    |
| `validate_058` | yes | `node/2473460956@1;2013-09-27T12:33:34Z?man_made=telescope`          | `unchanged`                                        | `node/2473460956@1;2013-09-27T12:33:34Z?man_made=telescope`          |
| `validate_059` | yes | `node/2473460956@1;2013-09-27T12:33:34Z?telescope:usage`             | `unchanged`                                        | `node/2473460956@1;2013-09-27T12:33:34Z?telescope%3Ausage`           |
| `validate_060` | yes | `node/2473460956@1;2013-09-27T12:33:34Z?telescope%3Ausage`           | `unchanged`                                        | `node/2473460956@1;2013-09-27T12:33:34Z?telescope%3Ausage`           |
| `validate_061` | yes | `node/2473460956@1;2013-09-27T12:33:34Z?telescope:usage=espionage`   | `unchanged`                                        | `node/2473460956@1;2013-09-27T12:33:34Z?telescope%3Ausage=espionage` |
| `validate_062` | yes | `node/2473460956@1;2013-09-27T12:33:34Z?telescope%3Ausage=espionage` | `unchanged`                                        | `node/2473460956@1;2013-09-27T12:33:34Z?telescope%3Ausage=espionage` |
| `validate_063` | yes | `node/2473460956@1;2013-09-27T12:33:34Z?ligma`                       | `unknown`                                          | _(no output)_                                                        |
| `validate_064` | yes | `node/2473460956@1;2013-09-27T12:33:34Z?ligma=balls`                 | `unknown`                                          | _(no output)_                                                        |
| `validate_065` | yes | `node/2473460956@1;2013-09-27T12:33:34Z?man_made=balls`              | `changed`                                          | `node/2473460956@1;2013-09-27T12:33:34Z?man_made=telescope`          |

edge case: `node/1026123456` is a child of `way/105031896` and has been updated at `2026-05-29T09:57:44Z`, but `way/105031896` is "stuck" on `2024-10-25T09:41:02Z`.
