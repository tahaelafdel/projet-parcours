"""Pilote local CPU : deux chargements et quatre vagues de décisions fictives."""

import argparse
import ctypes
import json
import math
import subprocess
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener


ROLES = ("commerçant", "parent", "voisin", "ouvrier", "soignante", "habitant")
GRAMMAR = 'root ::= "{" "\\"action\\"" ":" ("\\"maintenir\\"" | "\\"reduire\\"" | "\\"isoler\\"") "}"'


def peak_working_set(process):
    class Counters(ctypes.Structure):
        _fields_ = (
            [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)]
            + [
                ("peak", ctypes.c_size_t),
                ("working_set", ctypes.c_size_t),
            ]
            + [(f"other{i}", ctypes.c_size_t) for i in range(6)]
        )

    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    read = ctypes.windll.psapi.GetProcessMemoryInfo
    read.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong]
    return (
        counters.peak
        if read(process._handle, ctypes.byref(counters), counters.cb)
        else None
    )


def request(port, endpoint, body=None):
    client = build_opener(ProxyHandler({}))
    req = Request(
        f"http://127.0.0.1:{port}/{endpoint}",
        None if body is None else json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    with client.open(req, timeout=90) as result:
        return json.load(result)


def measure(port, wave, idx, size, stress=False):
    role = ROLES[idx % len(ROLES)]
    prompt = (
        f"<start_of_turn>user\nCorvale, monde fictif. Vague {wave}, agent {size}-{idx}. "
        f"Tu joues un {role}. Une annonce et un récit du voisinage se contredisent. "
        "Tu peux maintenir ta routine, réduire tes déplacements ou t'isoler. "
        "Réponds par un objet JSON avec la clé action, sans commentaire."
    )
    tail = "<end_of_turn>\n<start_of_turn>model\n"
    if stress:
        prompt += " Un voisin répète un récit incertain. " * 180
    tokens = request(
        port,
        "tokenize",
        {"content": prompt, "add_special": True, "parse_special": True},
    )["tokens"]
    tail_tokens = request(
        port, "tokenize", {"content": tail, "add_special": False, "parse_special": True}
    )["tokens"]
    if stress:
        assert len(tokens) >= 1024
        tokens = tokens[: 1024 - len(tail_tokens)]
    tokens += tail_tokens
    assert 0 < len(tokens) <= 1024
    settings = {
        "prompt": tokens,
        "n_predict": 128,
        "cache_prompt": False,
        "seed": 4207 + idx,
        "temperature": 0,
        "stream": False,
    }
    settings.update({"ignore_eos": True} if stress else {"grammar": GRAMMAR})
    start = time.perf_counter()
    result = request(port, "completion", settings)
    elapsed = time.perf_counter() - start
    timing = result["timings"]
    assert 0 < timing["predicted_n"] <= 128
    if stress:
        assert len(tokens) == 1024 and timing["predicted_n"] == 128
    else:
        assert json.loads(result["content"])["action"] in {
            "maintenir",
            "reduire",
            "isoler",
        }
    return {
        "seconds": elapsed,
        "input_tokens": len(tokens),
        "output_tokens": timing["predicted_n"],
        "prompt_ms": timing["prompt_ms"],
        "generation_ms": timing["predicted_ms"],
        "stress": stress,
        "wave": wave,
        "index": idx,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runner", "models", "logs", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    args.logs.mkdir(exist_ok=True, parents=True)
    results, processes = {}, []
    try:
        for size, count, port in (("1b", 12, 18891), ("4b", 6, 18892)):
            model = (args.models / f"gemma3-{size}.gguf").absolute()
            if not model.is_file():
                raise FileNotFoundError(model)
            flags = [
                "-ngl",
                "0",
                "-t",
                "6",
                "-tb",
                "8",
                "-c",
                "1280",
                "-np",
                "1",
                "--offline",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--no-ui",
                "--no-warmup",
                "--cache-ram",
                "0",
            ]
            started = time.perf_counter()
            with (args.logs / f"{size}.log").open("wb") as log:
                process = subprocess.Popen(
                    [str(args.runner), "-m", str(model), *flags],
                    stdout=log,
                    stderr=log,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
            processes.append(process)
            while True:
                if process.poll() is not None or time.perf_counter() - started > 90:
                    raise RuntimeError(
                        f"Démarrage local impossible : {size}. Consulter le journal."
                    )
                try:
                    if request(port, "health").get("status") == "ok":
                        break
                except URLError:
                    pass
                time.sleep(0.1)
            ready = time.perf_counter() - started
            props = request(port, "props")
            assert Path(props["model_path"]).absolute() == model
            cold = measure(port, 0, 0, size)
            results[size] = {
                "ready_seconds": ready,
                "cold": cold,
                "samples": [],
                "warm_count_per_wave": count,
                "flags": flags,
                "build": props.get("build_info"),
            }
            print(
                f"{size} : prêt en {ready:.2f} s ; premier appel {cold['seconds']:.2f} s",
                flush=True,
            )

        waves = []
        for wave in range(1, 5):
            start = time.perf_counter()
            for size, port in (("1b", 18891), ("4b", 18892)):
                data = results[size]
                for idx in range(data["warm_count_per_wave"]):
                    data["samples"].append(
                        measure(port, wave, idx, size, stress=idx == 0)
                    )
            waves.append(time.perf_counter() - start)
            print(f"Vague {wave} : 18 décisions, {waves[-1]:.2f} s", flush=True)

        for (size, data), process in zip(results.items(), processes, strict=True):
            data["peak_working_set_bytes"] = peak_working_set(process)
            values = sorted(s["seconds"] for s in data["samples"])
            assert len(values) >= 20
            data["p95_seconds"] = values[math.ceil(len(values) * 0.95) - 1]
        assert sum(len(v["samples"]) + 1 for v in results.values()) == 74
        args.output.write_text(
            json.dumps({"models": results, "wave_seconds": waves}, indent=2) + "\n",
            encoding="utf-8",
        )
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=10)


if __name__ == "__main__":
    main()
