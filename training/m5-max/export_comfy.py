"""Export this kit's MFLUX 0.24.0 single-stream LoRA to native ComfyUI FLUX keys."""
import argparse
import json
import re
import struct
from pathlib import Path
from zipfile import ZipFile

MODULES = {"to_qkv_mlp_proj": "linear1", "to_out": "linear2"}
KEY = re.compile(r"transformer\.single_transformer_blocks\.(\d+)\.attn\.(to_qkv_mlp_proj|to_out)\.lora_([AB])\.weight")


def export(checkpoint: Path, destination: Path) -> None:
    with ZipFile(checkpoint) as archive:
        manifest = json.loads(archive.read("checkpoint.json"))
        payload = archive.read(manifest["files"]["lora_adapter"])
    size = struct.unpack("<Q", payload[:8])[0]
    header = json.loads(payload[8:8 + size])
    result = {}
    for key, tensor in header.items():
        if key == "__metadata__":
            continue
        match = KEY.fullmatch(key)
        if match is None:
            raise ValueError(f"Unsupported layer for this preset: {key}")
        block, module, side = match.groups()
        new_key = f"diffusion_model.single_blocks.{block}.{MODULES[module]}.lora_{side}.weight"
        result[new_key] = tensor
    expected = {f"diffusion_model.single_blocks.{i}.{layer}.lora_{side}.weight"
                for i in range(12) for layer in MODULES.values() for side in ("A", "B")}
    if set(result) != expected:
        raise ValueError("Expected all 48 tensors from the supplied rank-16 preset")
    encoded = json.dumps(result, separators=(",", ":")).encode()
    encoded += b" " * (-len(encoded) % 8)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("xb") as out:
        out.write(struct.pack("<Q", len(encoded)))
        out.write(encoded)
        out.write(payload[8 + size:])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    export(args.checkpoint, args.destination)
