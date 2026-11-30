"""Types of the JSON the client and the server exchange.

Rows, object models, request bodies and answers are JSON objects in wire form
(camelCase names). Their fields vary per model and are not all known, so they
are typed as Json; handlers check the fields they use. Models whose fields are
known exactly are pydantic classes in models.py.
"""

from collections.abc import Callable
from typing import Any, cast

# A JSON object in wire form: a row, an object model, a body or an answer.
type Json = dict[str, Any]
# A request body: parsed JSON, or the text of a text body.
type Body = Json | str
# Rows by model name: {model: [row]}.
type Rows = dict[str, list[Json]]
# A seed for a new account: (objects, rows) for Store.save_changes.
type Seed = Callable[[Json], tuple[dict[str, Json], dict[str, dict[str, Json]]]]


def as_json(body: object) -> Json:
  """A body or value as a JSON object; {} for anything else (text, null)."""
  return cast(Json, body) if isinstance(body, dict) else {}


def json_list(obj: Json, name: str) -> list[Any]:
  """A list field, or [] if it is missing, null or empty."""
  return obj.get(name) or []


def json_obj(obj: Json, name: str) -> Json:
  """An object field, or {} if it is missing or null."""
  return obj.get(name) or {}
