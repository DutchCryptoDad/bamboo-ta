"""Build the exhaustive semantic review queue from the local inventory."""

from collections import Counter
import json

from inventory import HERE, LOCAL, write


def queue():
    leaders = {}
    counts = Counter()
    with (LOCAL / "inventory.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            r = json.loads(line)
            leader = r["semantic_key_leader"]
            counts[leader] += 1
            if leader in leaders:
                continue
            assert leader == r["id"]
            leaders[leader] = dict(
                leader=leader, members=0, priority=r["priority"], category=r["primary_category"],
                family=r["algorithm_family"], evidence=r["gap_calls"] or r["theme"],
                components=r["components"], status=r["class"],
            )
    for leader, row in leaders.items():
        row["members"] = counts[leader]
    return list(leaders.values())


if __name__ == "__main__":
    write(HERE / "backlog.csv", queue())
