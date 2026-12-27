"""Turn candidates.zip (made on Kaggle) into web/demo, leaving out every rejected photo.

An AI assistant looked at every photo. Rejected: people's faces, text or phone numbers, collages, distressing
injuries, or no clear view of the animal. Whether the AI was right was not looked at.
"""
import argparse
import json
import shutil
import zipfile
from pathlib import Path

from make_game import contact_sheets, write

ROOT = Path(__file__).resolve().parents[1]
REJECTED = ROOT / "pipeline" / "rejected_photos.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path)
    parser.add_argument("--sheets", type=Path, help="write numbered contact sheets here and stop")
    parser.add_argument("--rounds", type=int, default=70)
    parser.add_argument("--waiting", type=int, default=20)
    args = parser.parse_args()
    with zipfile.ZipFile(args.zip) as z:
        read = lambda name: json.loads(z.read(name).decode("utf-8"))
        rounds, pets, lessons = read("rounds.json")["rounds"], read("waiting.json")["pets"], read("lessons.json")
        names = [p["photo"] for r in rounds for p in r["pets"]] + [p["photo"] for p in pets]
        if args.sheets:
            args.sheets.mkdir(parents=True, exist_ok=True)
            for sheet in contact_sheets([(n[:-4], z.open(f"photos/{n}")) for n in names], args.sheets, 10, 6, 180):
                print(sheet)
            return
        rejected = set(json.loads(REJECTED.read_text(encoding="utf-8")))
        assert rejected <= {n[:-4] for n in names}, "unknown photo in the rejected list"
        rounds = [r for r in rounds if not rejected & {p["photo"][:-4] for p in r["pets"]}][:args.rounds]
        pets = [p for p in pets if p["photo"][:-4] not in rejected][:args.waiting]
        out = ROOT / "web" / "demo"
        shutil.rmtree(out / "photos", ignore_errors=True)
        (out / "photos").mkdir(parents=True)
        for p in [p for r in rounds for p in r["pets"]] + pets:
            (out / "photos" / p["photo"]).write_bytes(z.read(f"photos/{p['photo']}"))
    write(out / "rounds.json", {"rounds": rounds})
    write(out / "waiting.json", {"pets": pets})
    write(out / "lessons.json", lessons)
    right = sum(r["ai"] == r["waited"] for r in rounds)
    print(f"{len(rounds)} rounds, {len(pets)} waiting pets; the AI is right on {right} rounds ({right / len(rounds):.0%})")


if __name__ == "__main__":
    main()
