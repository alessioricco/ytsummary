from jinja2 import Template


def render(template: str, context: dict) -> str:
    return Template(template).render(**context)
