from copy import deepcopy


def apply_layer(base, patch):
    result = deepcopy(base)
    for key, value in patch.items():
        if isinstance(value, dict):
            if len(value) == 1 and value.get("$delete") is True:
                result.pop(key, None)
            else:
                old = result.get(key)
                result[key] = apply_layer(old if isinstance(old,dict) else {}, value)
        else:
            result[key] = deepcopy(value)
    return result
