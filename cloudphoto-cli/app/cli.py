import argparse
import sys
from storage import Albums


def main():
    parser = argparse.ArgumentParser()
    flags = parser.add_mutually_exclusive_group(required=True)
    flags.add_argument("--add-album")
    flags.add_argument("--list-albums", action="store_true")
    flags.add_argument("--add-photo", nargs=3)
    flags.add_argument("--list-photos")
    flags.add_argument("--delete-photo", nargs=2)
    flags.add_argument("--delete-album")
    args = parser.parse_args()
    store = Albums()
    if args.add_album is not None:
        store.create(args.add_album)
    elif args.add_photo:
        aid, name, path = args.add_photo
        with open(path, "rb") as file:
            store.upload(aid, name, file)
    elif args.delete_album is not None:
        store.delete(args.delete_album)
    elif args.delete_photo:
        store.delete(*args.delete_photo)
    else:
        if args.list_photos is not None:
            store.album(args.list_photos)
        for item in store.items(args.list_photos):
            print(*item.values(), sep="\t")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(str(exc) if isinstance(exc, (OSError, KeyError)) else type(exc).__name__, file=sys.stderr)
        sys.exit(1)
