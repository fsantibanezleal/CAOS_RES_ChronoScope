# Published comparison metadata validation

| requirement | adversarial check | gate |
|---|---|---|
| MT-005 | a repository whose ladder has two sota methods is planted with one named, none named, unknown/proposed IDs, methods on a level 2 notebook, a string, and the two languages disagreeing: each fails; all named passes | `tests/test_method_tiers_notebooks.py::test_adversarial_a_sota_method_no_level_3_notebook_names_is_found_in_each_language` |
