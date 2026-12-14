import csv
import os
import sys
import textwrap

CSV_FILE = "steam_library_import.csv"
FIELDNAMES = [
    "appid",
    "name",
    "platform",
    "status",
    "playtime_forever",
    "price",
    "discount",
    "rating",
    "description",
]


def format_stars(rating):
    """Formaterar ett numeriskt betyg (0-5) som stjärnor."""
    if rating <= 0:
        return "-"
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    try:
        "★".encode(encoding)
        return "★" * rating + "☆" * (5 - rating)
    except (UnicodeEncodeError, LookupError):
        return "*" * rating + "-" * (5 - rating)


def get_sale_price(game):
    """Beräknar aktuellt pris efter eventuell rabatt."""
    discount = game.get("discount", 0)
    if discount <= 0:
        return game["price"]
    return round(game["price"] * (1 - discount / 100), 2)


def load_games(filename):
    """Läser in alla spel från CSV-filen och returnerar en lista med dictionaries."""
    games = []
    if not os.path.exists(filename):
        print(f"[INFO] Filen '{filename}' hittades inte. En ny tom databas skapas vid sparning.")
        return games

    try:
        with open(filename, mode="r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row_num, row in enumerate(reader, start=2):
                try:
                    raw_rating = (row.get("rating") or "").strip()
                    rating = int(raw_rating) if raw_rating != "" else 0
                    if not (0 <= rating <= 5):
                        rating = 0

                    raw_discount = (row.get("discount") or "").strip()
                    discount = int(raw_discount) if raw_discount != "" else 0
                    if not (0 <= discount <= 100):
                        discount = 0

                    game = {
                        "appid": int(row["appid"]),
                        "name": row["name"].strip(),
                        "platform": row["platform"].strip(),
                        "status": row["status"].strip(),
                        "playtime_forever": int(row["playtime_forever"]),
                        "price": float(row["price"]),
                        "discount": discount,
                        "rating": rating,
                        "description": row["description"].strip(),
                    }
                    games.append(game)
                except (ValueError, KeyError, TypeError) as err:
                    print(f"[VARNING] Hoppade över ogiltig rad {row_num} i '{filename}': {err}")
    except (OSError, csv.Error) as err:
        print(f"[FEL] Kunde inte läsa från '{filename}': {err}")

    return games


def save_games(filename, games):
    """Sparar hela listan med spel tillbaka till CSV-filen."""
    try:
        with open(filename, mode="w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
            writer.writeheader()
            writer.writerows(games)
        print(f"\n[SPARAT] Alla ändringar har sparats till '{filename}' ({len(games)} spel).")
        return True
    except OSError as err:
        print(f"\n[FEL] Kunde inte spara till '{filename}': {err}")
        print("Tips: Kontrollera att CSV-filen inte är öppen i Excel eller ett annat program.")
        return False


def find_game_by_appid(games, appid):
    """Letar upp ett spel via dess unika Steam AppID och returnerar spelet eller None."""
    for game in games:
        if game["appid"] == appid:
            return game
    return None


def get_valid_int(prompt, min_value=0, max_value=None, allow_empty=False, default=None):
    """Hämtar ett giltigt heltal från användaren och hanterar ogiltig inmatning."""
    while True:
        user_input = input(prompt).strip()
        if allow_empty and user_input == "":
            return default
        try:
            value = int(user_input)
            if value < min_value:
                print(f"[FEL] Talet måste vara minst {min_value}. Försök igen.")
                continue
            if max_value is not None and value > max_value:
                print(f"[FEL] Talet får vara högst {max_value}. Försök igen.")
                continue
            return value
        except ValueError:
            print("[FEL] Ogiltig inmatning! Du måste ange ett heltal.")


def get_valid_float(prompt, min_value=0.0, allow_empty=False, default=None):
    """Hämtar ett giltigt decimaltal från användaren och hanterar ogiltig inmatning."""
    while True:
        user_input = input(prompt).strip().replace(",", ".")
        if allow_empty and user_input == "":
            return default
        try:
            value = float(user_input)
            if value < min_value:
                print(f"[FEL] Priset måste vara minst {min_value}. Försök igen.")
                continue
            return round(value, 2)
        except ValueError:
            print("[FEL] Ogiltig inmatning! Ange ett pris med siffror (t.ex. 29.99).")


def get_non_empty_text(prompt, allow_empty=False, default=""):
    """Hämtar en textsträng och ser till att den inte lämnas tom i onödan."""
    while True:
        user_input = input(prompt).strip()
        if user_input == "":
            if allow_empty:
                return default
            print("[FEL] Fältet får inte vara tomt. Försök igen.")
        else:
            return user_input


def print_welcome_banner(filename, game_count):
    """Visar startbanner och tydliga användarinstruktioner."""
    print("=" * 86)
    print("                STEAM LIBRARY MANAGER - LAGERHANTERARE FÖR SPEL")
    print("=" * 86)
    print(f"Databasfil : {filename} ({game_count} spel inlästa)")
    print("-" * 86)
    print("INSTRUKTIONER:")
    print("  * Använd siffrorna 1-8 i menyn för att navigera i programmet.")
    print("  * Varje spel identifieras med sitt unika Steam AppID (heltal).")
    print("  * Du kan sätta spel på rea med valfri rabatt i procent (1-100 %).")
    print("  * Ändringar sparas automatiskt till CSV-filen när du avslutar (val 8).")
    print("=" * 86)


def display_menu():
    """Skriver ut huvudmenyn."""
    print("\n--- HUVUDMENY ---")
    print("1. Visa alla spel (översiktstabell)")
    print("2. Visa detaljer om ett specifikt spel")
    print("3. Lägg till ett nytt spel")
    print("4. Ändra ett befintligt spel")
    print("5. Ge eller ändra stjärnbetyg på ett spel")
    print("6. Sätt eller ta bort rea på ett spel")
    print("7. Ta bort ett spel")
    print("8. Spara och avsluta")


def list_games(games):
    """Visar en formaterad tabell med en överblick över alla spel i biblioteket."""
    print("\n" + "=" * 86)
    print(f"{'APPID':<10} {'SPELTITEL':<26} {'STATUS':<9} {'SPELTID':<10} {'PRIS':>8} {'REA':>6}  {'BETYG':<10}")
    print("-" * 86)

    if not games:
        print("  Biblioteket är tomt. Välj alternativ 3 för att lägga till ett spel.")
    else:
        for game in sorted(games, key=lambda g: g["name"].lower()):
            hours = round(game["playtime_forever"] / 60, 1)
            hours_str = f"{hours:.1f} h"
            title = game["name"][:24] + ".." if len(game["name"]) > 26 else game["name"]

            current_price = get_sale_price(game)
            price_str = "Free" if current_price == 0 else f"${current_price:.2f}"
            sale_str = f"-{game['discount']}%" if game["discount"] > 0 else "-"
            stars = format_stars(game["rating"])

            print(
                f"{game['appid']:<10} {title:<26} {game['status']:<9} "
                f"{hours_str:>8}   {price_str:>8} {sale_str:>6}  {stars:<10}"
            )

    print("=" * 86)
    print(f"Totalt antal spel: {len(games)}")


def show_game_details(games):
    """Visar all sparad information om ett enskilt spel."""
    if not games:
        print("\n[INFO] Biblioteket är tomt. Det finns inga spel att visa.")
        return

    appid = get_valid_int("\nAnge Steam AppID för spelet du vill se detaljer om: ", min_value=1)
    game = find_game_by_appid(games, appid)

    if game is None:
        print(f"[FEL] Inget spel med AppID {appid} hittades i biblioteket.")
        return

    hours = round(game["playtime_forever"] / 60, 1)
    if game["price"] == 0:
        price_str = "Gratis (Free-to-Play)"
    elif game["discount"] > 0:
        sale_price = get_sale_price(game)
        price_str = f"${sale_price:.2f} (REA -{game['discount']}%, ord. pris ${game['price']:.2f})"
    else:
        price_str = f"${game['price']:.2f} (Ingen aktiv rea)"

    rating_str = (
        f"{format_stars(game['rating'])} ({game['rating']}/5)"
        if game["rating"] > 0
        else "Ej betygsatt"
    )
    wrapped_desc = textwrap.fill(game["description"], width=58)

    print("\n+" + "-" * 66 + "+")
    print(f"| SPELDETALJER: {game['name']:<50} |")
    print("+" + "-" * 66 + "+")
    print(f"  Steam AppID : {game['appid']}")
    print(f"  Plattform   : {game['platform']}")
    print(f"  Status      : {game['status']}")
    print(f"  Speltid     : {game['playtime_forever']} minuter ({hours} timmar)")
    print(f"  Pris        : {price_str}")
    print(f"  Betyg       : {rating_str}")
    print("  Beskrivning :")
    for line in wrapped_desc.splitlines():
        print(f"    {line}")
    print("+" + "-" * 66 + "+")


def rate_game(games):
    """Låter användaren ge eller uppdatera stjärnbetyg (1-5 stjärnor) för ett spel."""
    if not games:
        print("\n[INFO] Biblioteket är tomt. Det finns inga spel att betygsätta.")
        return

    print("\n--- BETYGSÄTT SPEL ---")
    appid = get_valid_int("Ange Steam AppID för spelet du vill betygsätta: ", min_value=1)
    game = find_game_by_appid(games, appid)

    if game is None:
        print(f"[FEL] Inget spel med AppID {appid} hittades.")
        return

    current_rating = (
        f"{format_stars(game['rating'])} ({game['rating']}/5)"
        if game["rating"] > 0
        else "Ej betygsatt"
    )
    print(f"Valt spel      : {game['name']}")
    print(f"Nuvarande betyg: {current_rating}")

    new_rating = get_valid_int(
        "Ange nytt betyg i antal stjärnor (1-5, eller 0 för att ta bort betyg): ",
        min_value=0,
        max_value=5,
    )
    game["rating"] = new_rating

    if new_rating == 0:
        print(f"\n[OK] Betyget för '{game['name']}' har tagits bort.")
    else:
        print(f"\n[OK] '{game['name']}' har nu betyget {format_stars(new_rating)} ({new_rating}/5)!")


def set_game_sale(games):
    """Låter användaren sätta eller ta bort rea (rabatt i %) på ett spel."""
    if not games:
        print("\n[INFO] Biblioteket är tomt. Det finns inga spel att sätta på rea.")
        return

    print("\n--- SÄTT ELLER TA BORT REA ---")
    appid = get_valid_int("Ange Steam AppID för spelet: ", min_value=1)
    game = find_game_by_appid(games, appid)

    if game is None:
        print(f"[FEL] Inget spel med AppID {appid} hittades.")
        return

    if game["price"] == 0:
        print(f"[INFO] '{game['name']}' är redan gratis ($0.00) och kan inte sättas på rea.")
        return

    current_sale_price = get_sale_price(game)
    print(f"Valt spel      : {game['name']}")
    print(f"Ordinarie pris : ${game['price']:.2f}")
    if game["discount"] > 0:
        print(f"Nuvarande rea  : -{game['discount']}% (${current_sale_price:.2f})")
    else:
        print("Nuvarande rea  : Ingen")

    new_discount = get_valid_int(
        "Ange rabatt i procent (1-100, eller 0 för att ta bort rea): ",
        min_value=0,
        max_value=100,
    )
    game["discount"] = new_discount

    if new_discount == 0:
        print(f"\n[OK] Rean för '{game['name']}' är borttagen. Priset är åter ${game['price']:.2f}.")
    else:
        new_price = get_sale_price(game)
        print(
            f"\n[OK] '{game['name']}' är nu på rea med -{new_discount}%! "
            f"Nytt pris: ${new_price:.2f} (ord. ${game['price']:.2f})."
        )


def add_game(games):
    """Lägger till ett nytt spel i listan efter kontroll av unikt AppID."""
    print("\n--- LÄGG TILL NYTT SPEL ---")
    appid = get_valid_int("Ange Steam AppID (t.ex. 620 för Portal 2): ", min_value=1)

    if find_game_by_appid(games, appid) is not None:
        print(f"[FEL] Ett spel med AppID {appid} finns redan i biblioteket!")
        return

    name = get_non_empty_text("Speltitel: ")
    platform = get_non_empty_text("Plattform (tryck Enter för 'Steam'): ", allow_empty=True, default="Steam")
    status = get_non_empty_text("Status (t.ex. Owned / Wishlist, Enter för 'Owned'): ", allow_empty=True, default="Owned")
    playtime = get_valid_int("Speltid i minuter (0 eller mer): ", min_value=0)
    price = get_valid_float("Ordinarie pris i USD (t.ex. 19.99 eller 0 för gratis): ", min_value=0.0)
    discount = 0
    if price > 0:
        discount = get_valid_int(
            "Rabatt i procent 0-100 (tryck Enter för 0): ",
            min_value=0,
            max_value=100,
            allow_empty=True,
            default=0,
        )
    rating = get_valid_int("Betyg i antal stjärnor (1-5, eller 0 för ej betygsatt): ", min_value=0, max_value=5)
    description = get_non_empty_text("Kort beskrivning av spelet: ")

    new_game = {
        "appid": appid,
        "name": name,
        "platform": platform,
        "status": status,
        "playtime_forever": playtime,
        "price": price,
        "discount": discount,
        "rating": rating,
        "description": description,
    }
    games.append(new_game)
    print(f"\n[OK] '{name}' (AppID: {appid}) har lagts till i biblioteket!")


def update_game(games):
    """Ändrar uppgifter för ett befintligt spel i biblioteket."""
    if not games:
        print("\n[INFO] Biblioteket är tomt. Det finns inga spel att ändra.")
        return

    print("\n--- ÄNDRA BEFINTLIGT SPEL ---")
    appid = get_valid_int("Ange Steam AppID för spelet du vill ändra: ", min_value=1)
    game = find_game_by_appid(games, appid)

    if game is None:
        print(f"[FEL] Inget spel med AppID {appid} hittades.")
        return

    print(f"\nRedigerar: {game['name']} (AppID: {game['appid']})")
    print("Tips: Tryck bara Enter på ett fält om du vill behålla det nuvarande värdet.\n")

    game["name"] = get_non_empty_text(
        f"Ny titel [{game['name']}]: ", allow_empty=True, default=game["name"]
    )
    game["platform"] = get_non_empty_text(
        f"Ny plattform [{game['platform']}]: ", allow_empty=True, default=game["platform"]
    )
    game["status"] = get_non_empty_text(
        f"Ny status [{game['status']}]: ", allow_empty=True, default=game["status"]
    )
    game["playtime_forever"] = get_valid_int(
        f"Ny speltid i minuter [{game['playtime_forever']}]: ",
        min_value=0,
        allow_empty=True,
        default=game["playtime_forever"],
    )
    game["price"] = get_valid_float(
        f"Nytt ordinarie pris [{game['price']}]: ",
        min_value=0.0,
        allow_empty=True,
        default=game["price"],
    )
    if game["price"] == 0:
        game["discount"] = 0
    else:
        game["discount"] = get_valid_int(
            f"Ny rabatt i % 0-100 [{game['discount']}]: ",
            min_value=0,
            max_value=100,
            allow_empty=True,
            default=game["discount"],
        )
    game["rating"] = get_valid_int(
        f"Nytt betyg 0-5 stjärnor [{game['rating']}]: ",
        min_value=0,
        max_value=5,
        allow_empty=True,
        default=game["rating"],
    )
    game["description"] = get_non_empty_text(
        f"Ny beskrivning [{game['description']}]: ",
        allow_empty=True,
        default=game["description"],
    )

    print(f"\n[OK] Uppgifterna för '{game['name']}' har uppdaterats!")


def delete_game(games):
    """Tar bort ett spel från biblioteket efter bekräftelse från användaren."""
    if not games:
        print("\n[INFO] Biblioteket är tomt. Det finns inga spel att ta bort.")
        return

    print("\n--- TA BORT SPEL ---")
    appid = get_valid_int("Ange Steam AppID för spelet du vill ta bort: ", min_value=1)
    game = find_game_by_appid(games, appid)

    if game is None:
        print(f"[FEL] Inget spel med AppID {appid} hittades.")
        return

    confirm = input(f"Är du säker på att du vill ta bort '{game['name']}'? (j/n): ").strip().lower()
    if confirm in ("j", "ja", "y", "yes"):
        games.remove(game)
        print(f"[OK] '{game['name']}' har tagits bort från biblioteket.")
    else:
        print("[AVBRUTET] Inget spel togs bort.")


def main():
    """Huvudfunktion som styr programmets livscykel och menyloop."""
    games = load_games(CSV_FILE)
    print_welcome_banner(CSV_FILE, len(games))

    while True:
        display_menu()
        choice = input("\nVälj ett alternativ (1-8): ").strip()

        if choice == "1":
            list_games(games)
        elif choice == "2":
            show_game_details(games)
        elif choice == "3":
            add_game(games)
        elif choice == "4":
            update_game(games)
        elif choice == "5":
            rate_game(games)
        elif choice == "6":
            set_game_sale(games)
        elif choice == "7":
            delete_game(games)
        elif choice == "8":
            save_games(CSV_FILE, games)
            print("Avslutar Steam Library Manager. Hej då!")
            break
        else:
            print("[FEL] Ogiltigt menyval. Ange en siffra mellan 1 och 8.")


if __name__ == "__main__":
    main()