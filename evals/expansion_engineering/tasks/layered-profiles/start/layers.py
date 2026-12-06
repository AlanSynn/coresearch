def apply_layer(base,patch):
    result=base.copy()
    for k,v in patch.items():
        if isinstance(v,dict) and isinstance(result.get(k),dict):
            result[k]=apply_layer(result[k],v)
        elif v is None:
            result.pop(k,None)
        else:
            result[k]=v
    return result
