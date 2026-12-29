"""Print a synthetic snapshot; nothing is read from your machine."""
import datetime
import json

now = datetime.datetime.now(datetime.timezone.utc).isoformat()
example = {
    "project": "Preparing a playtest",
    "updatedAt": now,
    "maxActive": 6,
    "coordinator": {"status": "working", "task": "Review the playtest notes"},
    "agents": [
        {"slot": 1, "label": "Scout", "role": "Tutorial review",
         "status": "working", "task": "Check the first interaction", "startedAt": now},
        {"slot": 2, "label": "Mapper", "role": "Interface review",
         "status": "working", "task": "Check the map labels", "startedAt": now},
    ],
    "events": [{"time": now, "text": "Two fictional review tasks assigned"}],
}
print(json.dumps(example))
