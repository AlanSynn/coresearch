from layers import apply_layer


def resolve(profiles,name,overrides=None):
    profile=profiles[name]
    result={}
    for p in profile.get("parents",[]):
        result=apply_layer(result,resolve(profiles,p))
    return apply_layer(apply_layer(result,profile.get("values",{})),overrides or {})
