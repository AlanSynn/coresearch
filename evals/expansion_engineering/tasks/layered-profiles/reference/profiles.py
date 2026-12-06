from layers import apply_layer


def resolve(profiles, name, overrides=None):
    visiting, applied, order = set(), set(), []
    def visit(key):
        if key in applied:
            return
        if key not in profiles or key in visiting:
            raise ValueError("missing or cyclic profile")
        visiting.add(key)
        for parent in profiles[key].get("parents", []):
            visit(parent)
        visiting.remove(key)
        applied.add(key)
        order.append(key)
    visit(name)
    result = {}
    for key in order:
        result = apply_layer(result,profiles[key].get("values",{}))
    return apply_layer(result,overrides or {})
