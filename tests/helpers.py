from emulica.core.emulation import Model

ProductTrace = list[tuple[int, list, list, dict, float, float]]
ResourceTrace = list[list[tuple[float, float, str]]]

def extract_prod_trace(model: Model) -> ProductTrace:
    return [
        (pid, p.shape_history, p.space_history, dict(p.properties.items()), p.create_time, p.dispose_time)
        for (pid, p) in model.products.items()
    ]
