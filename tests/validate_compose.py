"""Validate resolved Compose paths, port exposure and service discovery without a daemon."""
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def render(service, mode):
    env = {**os.environ, "GRAFANA_PASSWORD": "validation-only", "METHOD": mode,
           "B_IP": "192.0.2.11", "BIND_IP": "192.0.2.11", "LAB_NETWORK": f"dn-{mode}",
           "DATA_URL": "http://data:8000" if mode != "direct" else ""}
    cmd = ["docker", "compose", "--env-file", os.devnull, "--profile", "*",
           "-f", f"compose/{service}.yml"]
    if mode != "direct":
        cmd += ["-f", f"compose/{service}.overlay.yml"]
    return json.loads(subprocess.check_output(cmd + ["config", "--format", "json"], cwd=ROOT, env=env))


def validate(mode):
    a = render("processor", mode)
    b = render("data", mode)
    for config in (a, b):
        for svc in config["services"].values():
            if "build" in svc:
                assert Path(svc["build"]["context"]).resolve() == (ROOT / "app").resolve()
            for volume in svc.get("volumes", []):
                if volume["type"] == "bind":
                    assert Path(volume["source"]).exists(), volume
        if mode != "direct":
            assert config["networks"]["lab"]["name"] == f"dn-{mode}"
            assert config["networks"]["lab"]["external"]
    for name, port in (("processor", 8081), ("grafana", 3000), ("prometheus", 9090)):
        ports = a["services"][name]["ports"]
        assert [(p["host_ip"], int(p["published"])) for p in ports] == [("127.0.0.1", port)]
    url = a["services"]["processor"]["environment"]["DATA_URL"]
    exposed = {(p["host_ip"], int(p["published"]), p["protocol"])
               for svc in b["services"].values() for p in svc.get("ports", [])}
    if mode == "direct":
        assert url == "http://192.0.2.11:8080"
        assert exposed == {("192.0.2.11", 8080, "tcp"), ("192.0.2.11", 5201, "udp"),
                           ("192.0.2.11", 5201, "tcp")}
    else:
        assert url == "http://data:8000" and not exposed
        assert "lab" in a["services"]["processor"]["networks"]
        for name in ("data", "iperf"):
            assert name in b["services"][name]["networks"]["lab"]["aliases"]
    print(f"{mode}: both hosts validated")


if __name__ == "__main__":
    for method in ("direct", "overlay", "encrypted"):
        validate(method)
