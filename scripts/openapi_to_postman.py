import json
from pathlib import Path

OPENAPI_FILE = Path("docs/openapi.json")
OUTPUT_FILE = Path("docs/postman_collection.json")

openapi = json.loads(
    OPENAPI_FILE.read_text(encoding="utf-8")
)

base_url = "http://localhost:8000"

items = []

for path, path_data in openapi.get("paths", {}).items():
    for method, operation in path_data.items():

        if method.lower() not in {
            "get",
            "post",
            "put",
            "patch",
            "delete"
        }:
            continue

        method_upper = method.upper()

        variables = []
        path_parts = []

        for part in path.strip("/").split("/"):
            if part.startswith("{") and part.endswith("}"):
                name = part[1:-1]

                variables.append({
                    "key": name,
                    "value": name
                })

                path_parts.append(
                    "{{" + name + "}}"
                )
            else:
                path_parts.append(part)

        request_path = "/" + "/".join(path_parts)

        request = {
            "name": operation.get(
                "summary",
                f"{method_upper} {path}"
            ),
            "request": {
                "method": method_upper,
                "header": [],
                "url": {
                    "raw": base_url + request_path,
                    "protocol": "http",
                    "host": ["localhost"],
                    "port": "8000",
                    "path": [
                        p for p in path_parts
                    ]
                }
            },
            "response": []
        }

        if variables:
            request["request"]["url"]["variable"] = variables

        query_parameters = operation.get(
            "parameters",
            []
        )

        query_variables = []

        for parameter in query_parameters:
            if parameter.get("in") != "query":
                continue

            name = parameter.get("name")

            query_variables.append({
                "key": name,
                "value": "",
                "description": parameter.get(
                    "description",
                    ""
                )
            })

        if query_variables:
            request["request"]["url"]["query"] = query_variables

        items.append(request)

collection = {
    "info": {
        "_postman_id": "n100-financial-intelligence-api",
        "name": "N100 Financial Intelligence API",
        "description": openapi.get(
            "info",
            {}
        ).get(
            "description",
            "N100 Financial Intelligence FastAPI collection"
        ),
        "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
    },
    "item": items
}

OUTPUT_FILE.parent.mkdir(
    parents=True,
    exist_ok=True
)

OUTPUT_FILE.write_text(
    json.dumps(
        collection,
        indent=2
    ),
    encoding="utf-8"
)

print(
    f"Created: {OUTPUT_FILE}"
)

print(
    f"Endpoints exported: {len(items)}"
)