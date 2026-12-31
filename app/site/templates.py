from jinja2 import Environment, FileSystemLoader, StrictUndefined

from app.config import TEMPLATES

ENV = Environment(
    loader=FileSystemLoader(TEMPLATES),
    autoescape=True,
    undefined=StrictUndefined,
    trim_blocks=True,
)


def template(name, **data):
    return ENV.get_template(name).render(data)
