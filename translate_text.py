
import sys
import re
import json
from pathlib import Path
import time
import telnetlib

HOST = "192.168.0.100"
PORT = 9090

my = sys.argv[1]

INPUT = Path(my)
OUTPUT = Path(my + ".id.md")
JSON_OUTPUT = Path("/dev/shm/extracted.json")

# None = semua block
# Contoh [0, 2, 4] = hanya block tertentu
ONLY_BLOCKS = None



def extract_blocks(text):
    lines = text.splitlines(keepends=True)
    blocks = []

    current = []
    in_code = False

    def add_prose():
        nonlocal current

        if current:
            blocks.append({
                "type": "prose",
                "text": "".join(current)
            })
            current = []

    for line in lines:
        content = line.rstrip("\r\n")

        # Code fence
        if re.match(r'^\s*(```|~~~)', content):
            if not in_code:
                add_prose()

            in_code = not in_code

            blocks.append({
                "type": "code_marker",
                "text": line
            })
            continue

        if in_code:
            blocks.append({
                "type": "code",
                "text": line
            })
            continue

        # Heading
        if re.match(r'^#{1,6}[ \t]+', content):
            add_prose()

            blocks.append({
                "type": "heading",
                "text": line
            })
            continue

        # Empty line: preserve exactly
        if not content.strip():
            add_prose()

            blocks.append({
                "type": "separator",
                "text": line
            })
            continue

        current.append(line)

    add_prose()

    return blocks


def translate_engine(tn, text):
    if text == "":
        text = "zz"

    tn.write(text.encode("utf-8"))

    for i in range(4):
        tn.write(b"\n")

    result = tn.read_until(
        b"============= zzzzzzText Output ================",
        timeout=30
    )

    result = result.decode("utf-8", errors="ignore")

    try:
        result = result.split("============= Text Output ================", 1)[1]
        result = result.split("============= zzzzzzText Output ================", 1)[0]

        return result.strip()

    except Exception:
        print("WARNING: format response server tidak dikenal")
        return result

def translate_text(tn, text):
    # Lindungi URL dan inline code
    pattern = r'`[^`]*`|https?://[^\s<>()]+'
    protected = []

    def save_match(match):
        key = f"`{len(protected):04d}`"
        protected.append((key, match.group(0)))
        return key

    source = re.sub(pattern, save_match, text)

    #translated = translate_engine(tn, source)
    translated = translate_engine(tn, text)

    # Pastikan semua placeholder masih ada sebelum restorasi
    #for key, original in protected:
    #    if key not in translated:
    #        print(f"WARNING: placeholder berubah atau hilang: {key}")
    #    else:
    #        translated = translated.replace(key, original)

    return translated


def main():

    original = INPUT.read_text(encoding="utf-8")

    blocks = extract_blocks(original)

    # Ambil heading dan paragraf
    indexes = [
        i for i, block in enumerate(blocks)
        if block["type"] in ("heading", "prose")
    ]

    print("Extracted blocks:")

    for index in indexes:
        block = blocks[index]

        print(
            f"[{index}] {block['type']}: "
            f"{block['text'][:100]!r}"
        )

    selected = ONLY_BLOCKS

    if selected is None:
        selected = indexes

    # Simpan hasil ekstraksi
    extracted = []

    for index in selected:
        block = blocks[index]

        extracted.append({
            "index": index,
            "type": block["type"],
            "original": block["text"],
            "translated": ""
        })

    JSON_OUTPUT.write_text(
        json.dumps(
            extracted,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    # Connect translation server
    print(
        "Connecting translation server %s:%d ..."
        % (HOST, PORT)
    )

    tn = telnetlib.Telnet(HOST, PORT)

    tn.read_until(b"Translate Server 1.0")

    print("Translation server connected.")
    print()

    for item in extracted:

        index = item["index"]
        original = blocks[index]["text"]

        # Separate trailing newlines
        match = re.search(r'(\r\n|\n|\r)*$', original)

        ending = match.group(0)
        body = original[:match.start()]

        print(
            f"Translating block {index} ({item['type']})"
        )

        translated = translate_text(tn, body)

        # Restore original newline
        item["translated"] = translated + ending

        time.sleep(1)

    # Simpan JSON hasil terjemahan
    JSON_OUTPUT.write_text(
        json.dumps(
            extracted,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    for item in extracted:
        index = item["index"]
        blocks[index]["text"] = item["translated"]

    # Rebuild tanpa menambahkan newline baru
    result = "".join(
        block["text"] for block in blocks
    )

    OUTPUT.write_text(
        result,
        encoding="utf-8"
    )

    tn.close()

    print()
    print("Translation completed!")
    print(f"Output: {OUTPUT}")


if __name__ == "__main__":
    main()
