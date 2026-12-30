import json
import sys


def select(data: dict, mode: str) -> str:
    groups = data["groups"]

    if not isinstance(groups, list):
        raise ValueError("Invalid groups")

    if mode == "empty":
        if groups:
            raise ValueError("Existing CVD groups; inspect fleet before create")
        return ""

    if mode != "serial":
        raise ValueError("Unknown mode")

    if len(groups) != 1 or len(groups[0]["instances"]) != 1:
        raise ValueError("Expected exactly one CVD group and instance")

    port = groups[0]["instances"][0]["adb_port"]

    if isinstance(port, bool) or not str(port).isdigit() or not 1 <= int(port) <= 65535:
        raise ValueError("Invalid/missing adb_port")

    return f"127.0.0.1:{port}"


if __name__ == "__main__":
    try:
        print(select(json.load(sys.stdin), sys.argv[1]))
    except (ValueError, KeyError, TypeError, IndexError) as exc:
        sys.exit(f"Fleet validation failed: {exc}")
