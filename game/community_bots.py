"""Bots communautaires (cartes créatives, marché, abonnements et likes)."""

import pygame
import random

from game.constants import BLUE, GHOST_ORANGE, GHOST_PINK, GRID_HEIGHT, GRID_WIDTH, RED
from game.catalog import ACCESSORIES_PERMANENT, ACCESSORY_BY_ID, SHAPE_SKINS, SHAPE_SKIN_BY_ID
from game.creative_data import (
    CREATIVE_TILE_DOT,
    CREATIVE_TILE_PACGOMME,
    CREATIVE_TILE_PATH,
    CREATIVE_TILE_WALL,
    _creative_account_key,
    add_published_map_like,
    get_community_follows,
    list_published_creative_maps,
    publish_creative_map_to_catalog,
    sanitize_creative_level_name,
    save_named_creative_level,
    toggle_follow_creator,
)
from game.market_data import (
    enqueue_market_payment,
    load_market_payments,
    load_marketplace,
    market_skin_display_name,
    save_market_payments,
    save_marketplace,
)
from game.unlocks import list_free_avatar_files, list_free_font_files
from game.rewards_save import ensure_account_structure, save_accounts_data

COMMUNITY_BOT_ROSTER = tuple(
    {"id": bot_id, "name": name}
    for bot_id, name in (
        ("darkbot", "DarkBot"),
        ("noobmaster", "NoobMaster"),
        ("botinator", "Botinator"),
        ("zerk", "Zerk"),
        ("pixel", "Pixel"),
        ("shadow", "Shadow"),
        ("toxic", "Toxic"),
        ("glitch", "Glitch"),
        ("neko", "Neko"),
        ("frost", "Frost"),
        ("phantom", "Phantom"),
        ("kiro", "Kiro"),
        ("zyno", "Zyno"),
        ("vortex", "Vortex"),
        ("bl4ck", "Bl4ck"),
        ("ghost", "Ghost"),
        ("lucky", "Lucky"),
        ("speedy", "Speedy"),
        ("robox", "RoboX"),
        ("miniboss", "MiniBoss"),
        ("kevin", "Kevin"),
        ("jeanbot", "JeanBot"),
        ("michel", "Michel"),
        ("robert", "Robert"),
        ("gerard", "Gérard"),
        ("patrick", "Patrick"),
        ("bernard", "Bernard"),
        ("didier", "Didier"),
        ("maurice", "Maurice"),
        ("gilbert", "Gilbert"),
        ("jean-michel", "Jean-Michel"),
        ("roger", "Roger"),
        ("raymond", "Raymond"),
        ("norbert", "Norbert"),
        ("marcel", "Marcel"),
        ("hubert", "Hubert"),
        ("rene", "René"),
        ("francis", "Francis"),
        ("claude", "Claude"),
        ("bernardinho", "Bernardinho"),
        ("poulet", "Poulet"),
        ("patate", "Patate"),
        ("cornichon", "Cornichon"),
        ("baguette", "Baguette"),
        ("croissant", "Croissant"),
        ("pigeon", "Pigeon"),
        ("grumeau", "Grumeau"),
        ("fromage", "Fromage"),
        ("chaussette", "Chaussette"),
        ("bigorneau", "Bigorneau"),
        ("bot1", "bot1"),
    )
)

COMMUNITY_BOT_MAP_WORDS = (
    "Neon", "Boucle", "Echo", "Nid", "Ruche", "Orbite",
    "Delta", "Cascade", "Spire", "Mini", "Vortex", "Arcade",
)

COMMUNITY_BOT_MAP_CAP = 3

COMMUNITY_BOT_SEED_MAPS = 12

COMMUNITY_BOT_TOTAL_MAP_CAP = 30

COMMUNITY_BOT_LISTING_CAP = 2

COMMUNITY_BOT_TICK_MS = 28000

_community_bot_next_ms = 0

_COMMUNITY_BOT_BUSY = {
    "game", "ranked_arena", "local_concours_game", "ghost_mode", "local_concours_search",
    "creative_menu", "creative_editor", "creative_save_name", "creative_partie_page",
    "creative_download_page", "creative_play_map_page", "creative_edit_select_page",
}

def _community_bot_indexes(accounts):
    return [i for i, account in enumerate(accounts or []) if isinstance(account, dict) and account.get("is_bot")]

def _bot_game_data(account):
    game_data = account.get("game_data")
    if not isinstance(game_data, dict):
        game_data = {}
        account["game_data"] = game_data
    return game_data

def _bot_build_maze(rng):
    """Labyrinthe jouable avec boucles, pastilles, orbes, spawn sûr et fantômes éloignés."""
    maze = [[CREATIVE_TILE_WALL for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
    stack = [(1, 1)]
    maze[1][1] = CREATIVE_TILE_PATH
    while stack:
        x, y = stack[-1]
        options = []
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            nx, ny = x + dx, y + dy
            if 1 <= nx < GRID_WIDTH - 1 and 1 <= ny < GRID_HEIGHT - 1 and maze[ny][nx] == CREATIVE_TILE_WALL:
                options.append((nx, ny, dx, dy))
        if not options:
            stack.pop()
            continue
        nx, ny, dx, dy = rng.choice(options)
        maze[y + dy // 2][x + dx // 2] = CREATIVE_TILE_PATH
        maze[ny][nx] = CREATIVE_TILE_PATH
        stack.append((nx, ny))
    # Ouvrir des boucles pour éviter les culs-de-sac impossibles face aux fantômes
    separators = []
    for y in range(1, GRID_HEIGHT - 1):
        for x in range(1, GRID_WIDTH - 1):
            if maze[y][x] != CREATIVE_TILE_WALL:
                continue
            horiz = maze[y][x - 1] == CREATIVE_TILE_PATH and maze[y][x + 1] == CREATIVE_TILE_PATH
            vert = maze[y - 1][x] == CREATIVE_TILE_PATH and maze[y + 1][x] == CREATIVE_TILE_PATH
            if horiz or vert:
                separators.append((x, y))
    rng.shuffle(separators)
    for x, y in separators[: max(8, len(separators) // 4)]:
        maze[y][x] = CREATIVE_TILE_PATH
    paths = [(x, y) for y in range(GRID_HEIGHT) for x in range(GRID_WIDTH) if maze[y][x] == CREATIVE_TILE_PATH]
    rng.shuffle(paths)
    spawn = paths[0] if paths else (1, 1)
    other_paths = [cell for cell in paths if cell != spawn]
    far_cells = [
        cell for cell in other_paths
        if abs(cell[0] - spawn[0]) + abs(cell[1] - spawn[1]) >= 8
    ]
    ghost_pool = far_cells if len(far_cells) >= 2 else sorted(
        other_paths,
        key=lambda c: abs(c[0] - spawn[0]) + abs(c[1] - spawn[1]),
        reverse=True,
    )
    ghost_colors = (list(BLUE), list(GHOST_ORANGE), list(GHOST_PINK), list(RED))
    ghost_modes = ("wander", "shy", "patrol", "chase")
    ghosts = []
    ghost_cells = set()
    for cell in ghost_pool[:2]:
        idx = len(ghosts)
        ghosts.append({
            "x": cell[0],
            "y": cell[1],
            "color": ghost_colors[idx % len(ghost_colors)],
            "mode": ghost_modes[idx % len(ghost_modes)],
        })
        ghost_cells.add(cell)
    collectible_cells = [cell for cell in other_paths if cell not in ghost_cells]
    rng.shuffle(collectible_cells)
    orb_count = min(4, max(2, len(collectible_cells) // 40))
    dot_cap = max(12, len(collectible_cells) // 3)
    for i, (x, y) in enumerate(collectible_cells):
        if i < orb_count:
            maze[y][x] = CREATIVE_TILE_PACGOMME
        elif i < orb_count + dot_cap:
            maze[y][x] = CREATIVE_TILE_DOT
    return maze, ghosts, [spawn[0], spawn[1]]

def _bot_fresh_map_name(used_names, rng):
    for _ in range(24):
        name = sanitize_creative_level_name(
            f"{rng.choice(COMMUNITY_BOT_MAP_WORDS)} {rng.randint(1, 9)}"
        )
        if name and name not in used_names:
            return name
    return None

def _bot_publish_map(accounts, index):
    all_published = list_published_creative_maps()
    bot_keys = {_creative_account_key(i) for i in _community_bot_indexes(accounts)}
    bot_total = sum(1 for entry in all_published if entry.get("author_account") in bot_keys)
    if bot_total >= COMMUNITY_BOT_TOTAL_MAP_CAP:
        return False
    author_key = _creative_account_key(index)
    published = [
        entry for entry in all_published
        if entry.get("author_account") == author_key
    ]
    if len(published) >= COMMUNITY_BOT_MAP_CAP:
        return False
    used_names = {entry["name"] for entry in all_published}
    name = _bot_fresh_map_name(used_names, random.Random())
    if not name:
        return False
    maze, ghosts, spawn = _bot_build_maze(random.Random())
    if not save_named_creative_level(name, maze, ghosts, index, spawn=spawn):
        return False
    ok, _message = publish_creative_map_to_catalog(
        name, index, accounts[index].get("player_name"),
    )
    return ok

def _bot_restock(account):
    game_data = _bot_game_data(account)
    skins = list(game_data.get("owned_skins") or [])
    accessories = list(game_data.get("owned_accessories") or [])
    skin_pool = [skin["id"] for skin in SHAPE_SKINS if skin["id"] not in skins]
    accessory_pool = [item["id"] for item in ACCESSORIES_PERMANENT if item["id"] not in accessories]
    if skin_pool:
        skins.append(random.choice(skin_pool))
    if accessory_pool:
        accessories.append(random.choice(accessory_pool))
    game_data["owned_skins"] = skins
    game_data["owned_accessories"] = accessories

def _bot_list_item(accounts, index):
    listings = load_marketplace()
    mine = [listing for listing in listings if listing.get("seller_index") == index]
    if len(mine) >= COMMUNITY_BOT_LISTING_CAP:
        return False
    account = accounts[index]
    game_data = _bot_game_data(account)
    listed = {listing.get("item_type") for listing in mine}
    skins = list(game_data.get("owned_skins") or [])
    accessories = list(game_data.get("owned_accessories") or [])
    choices = [("skin", skin_id) for skin_id in skins if skin_id not in listed]
    choices += [("accessory", acc_id) for acc_id in accessories if acc_id not in listed]
    if not choices:
        _bot_restock(account)
        save_accounts_data(accounts)
        return False
    kind, item_id = random.choice(choices)
    if kind == "skin":
        shop_price = SHAPE_SKIN_BY_ID.get(item_id, {}).get("price", (400, 2, 1))
        item_name = market_skin_display_name(item_id).replace(" [Skin]", "")
        skins.remove(item_id)
        game_data["owned_skins"] = skins
        category = "skin"
    else:
        accessory = ACCESSORY_BY_ID.get(item_id) or {}
        shop_price = accessory.get("price", (200, 1, 1))
        item_name = accessory.get("name", item_id)
        accessories.remove(item_id)
        game_data["owned_accessories"] = accessories
        category = "accessory"
    pacoins = max(40, int(shop_price[0] * random.uniform(0.45, 0.8)))
    crowns = max(0, int(shop_price[1] * random.uniform(0.4, 0.85)))
    gems = max(0, int(shop_price[2] * random.uniform(0.4, 0.85)))
    listings.append({
        "id": f"bot_{account.get('bot_id')}_{random.randint(1000, 9999)}",
        "seller_index": index,
        "seller_name": account.get("player_name") or "Bot",
        "item_type": item_id,
        "item_name": item_name,
        "item_data": {"type": item_id, "name": item_name},
        "item_category": category,
        "source_slot": f"{kind}:{item_id}",
        "price_pacoins": pacoins,
        "price_crowns": crowns,
        "price_gems": gems,
    })
    if not save_marketplace(listings):
        return False
    save_accounts_data(accounts)
    return True

def _bot_buy_listing(accounts, index):
    listings = load_marketplace()
    game_data = _bot_game_data(accounts[index])
    pacoins = int(game_data.get("jeton_poche") or 0)
    crowns = int(game_data.get("crown_poche") or 0)
    gems = int(game_data.get("gemme_poche") or 0)
    owned_skins = set(game_data.get("owned_skins") or [])
    owned_accessories = set(game_data.get("owned_accessories") or [])
    options = []
    for listing in listings:
        if listing.get("seller_index") == index:
            continue
        category = listing.get("item_category")
        item_id = listing.get("item_type")
        if category == "skin" and item_id in owned_skins:
            continue
        if category == "accessory" and item_id in owned_accessories:
            continue
        if category not in ("skin", "accessory"):
            continue
        price_p = int(listing.get("price_pacoins") or 0)
        price_c = int(listing.get("price_crowns") or 0)
        price_g = int(listing.get("price_gems") or 0)
        if pacoins >= price_p and crowns >= price_c and gems >= price_g:
            options.append(listing)
    if not options:
        return False
    listing = random.choice(options)
    price_p = int(listing.get("price_pacoins") or 0)
    price_c = int(listing.get("price_crowns") or 0)
    price_g = int(listing.get("price_gems") or 0)
    remaining = [item for item in listings if item.get("id") != listing.get("id")]
    if not save_marketplace(remaining):
        return False
    game_data["jeton_poche"] = pacoins - price_p
    game_data["crown_poche"] = crowns - price_c
    game_data["gemme_poche"] = gems - price_g
    if listing.get("item_category") == "skin":
        skins = list(game_data.get("owned_skins") or [])
        skins.append(listing.get("item_type"))
        game_data["owned_skins"] = skins
    else:
        accessories = list(game_data.get("owned_accessories") or [])
        accessories.append(listing.get("item_type"))
        game_data["owned_accessories"] = accessories
    seller_index = listing.get("seller_index")
    if isinstance(seller_index, int) and 0 <= seller_index < len(accounts) and accounts[seller_index].get("is_bot"):
        seller_data = _bot_game_data(accounts[seller_index])
        seller_data["jeton_poche"] = int(seller_data.get("jeton_poche") or 0) + price_p
        seller_data["crown_poche"] = int(seller_data.get("crown_poche") or 0) + price_c
        seller_data["gemme_poche"] = int(seller_data.get("gemme_poche") or 0) + price_g
    else:
        enqueue_market_payment(
            seller_index, listing.get("seller_name"), price_p, price_c, price_g, listing.get("id"),
        )
    save_accounts_data(accounts)
    return True

def _bot_follow(accounts, index):
    me = _creative_account_key(index)
    authors = []
    seen = set()
    for entry in list_published_creative_maps():
        author = str(entry.get("author_account") or "")
        if author and author != me and author not in seen:
            seen.add(author)
            authors.append(author)
    if not authors:
        return False
    follows = set(get_community_follows(index))
    choices = [author for author in authors if author not in follows]
    if not choices:
        return False
    ok, following, _message = toggle_follow_creator(index, random.choice(choices))
    return ok and following

def _bot_like_map(accounts, index):
    me = _creative_account_key(index)
    maps = [
        entry for entry in list_published_creative_maps()
        if entry.get("author_account") != me and me not in (entry.get("likes") or [])
    ]
    if not maps:
        return False
    return add_published_map_like(random.choice(maps)["id"], index)

def _collect_bot_payments(accounts):
    """Verse aux bots l'argent de leurs ventes, sans toucher aux paiements des joueurs."""
    payments = load_market_payments()
    if not payments:
        return
    bot_indexes = set(_community_bot_indexes(accounts))
    remaining = []
    changed = False
    for pay in payments:
        seller_index = pay.get("seller_index")
        if isinstance(seller_index, int) and seller_index in bot_indexes:
            game_data = _bot_game_data(accounts[seller_index])
            game_data["jeton_poche"] = int(game_data.get("jeton_poche") or 0) + int(pay.get("pacoins") or 0)
            game_data["crown_poche"] = int(game_data.get("crown_poche") or 0) + int(pay.get("crowns") or 0)
            game_data["gemme_poche"] = int(game_data.get("gemme_poche") or 0) + int(pay.get("gems") or 0)
            changed = True
        else:
            remaining.append(pay)
    if changed:
        save_market_payments(remaining)
        save_accounts_data(accounts)

def _seed_community_bot_world(accounts):
    """Quelques maps jouables et ventes au départ pour animer la communauté."""
    indexes = _community_bot_indexes(accounts)
    bot_keys = {_creative_account_key(i) for i in indexes}
    published = list_published_creative_maps()
    bot_maps = sum(1 for entry in published if entry.get("author_account") in bot_keys)
    published_authors = {entry.get("author_account") for entry in published}
    for index in indexes:
        if bot_maps >= COMMUNITY_BOT_SEED_MAPS:
            break
        if _creative_account_key(index) in published_authors:
            continue
        if _bot_publish_map(accounts, index):
            bot_maps += 1
            published_authors.add(_creative_account_key(index))
    listings = load_marketplace()
    listed_sellers = {listing.get("seller_index") for listing in listings}
    added = 0
    for index in indexes:
        if index in listed_sellers or added >= 8:
            continue
        if _bot_list_item(accounts, index):
            added += 1
    _collect_bot_payments(accounts)

def ensure_community_bots(accounts):
    """Crée les bots manquants. Ils vendent, achètent et s'abonnent, sans devoir publier."""
    if not isinstance(accounts, list):
        return False
    wanted_ids = {spec["id"] for spec in COMMUNITY_BOT_ROSTER}
    present = {account.get("bot_id") for account in accounts if isinstance(account, dict) and account.get("is_bot")}
    obsolete = [
        account for account in accounts
        if isinstance(account, dict) and account.get("is_bot") and account.get("bot_id") not in wanted_ids
    ]
    missing = [spec for spec in COMMUNITY_BOT_ROSTER if spec["id"] not in present]
    changed = False
    for account, spec in zip(obsolete, missing):
        account["bot_id"] = spec["id"]
        account["player_name"] = spec["name"]
        present.add(spec["id"])
        changed = True
    for spec in COMMUNITY_BOT_ROSTER:
        for account in accounts:
            if isinstance(account, dict) and account.get("is_bot") and account.get("bot_id") == spec["id"]:
                if account.get("player_name") != spec["name"]:
                    account["player_name"] = spec["name"]
                    changed = True
                break
    fonts = list_free_font_files()
    avatars = list_free_avatar_files()
    for offset, spec in enumerate(COMMUNITY_BOT_ROSTER):
        if spec["id"] in present:
            continue
        rng = random.Random(spec["id"])
        skin_ids = [skin["id"] for skin in SHAPE_SKINS]
        accessory_ids = [item["id"] for item in ACCESSORIES_PERMANENT]
        rng.shuffle(skin_ids)
        rng.shuffle(accessory_ids)
        account = {
            "is_bot": True,
            "bot_id": spec["id"],
            "player_name": spec["name"],
            "selected_avatar": avatars[offset % len(avatars)] if avatars else None,
            "selected_font": fonts[offset % len(fonts)] if fonts else None,
            "trophies": [],
            "owned_fonts": [],
            "owned_avatars": [],
            "last_used": 0,
            "game_data": {
                "jeton_poche": 80000,
                "crown_poche": 400,
                "gemme_poche": 200,
                "owned_skins": skin_ids[:4],
                "owned_accessories": accessory_ids[:3],
                "equipped_accessories": {},
                "inventaire_items": {},
                "pouvoir_items": [],
                "gadget_items": [],
                "objet_items": [],
                "capacite_items": [],
            },
        }
        ensure_account_structure(account)
        accounts.append(account)
        changed = True
    if changed:
        save_accounts_data(accounts)
    _seed_community_bot_world(accounts)
    return changed

def tick_community_bots(accounts, current_state):
    """Une action de temps en temps : map, vente, achat, abonnement ou like."""
    global _community_bot_next_ms
    if not accounts or current_state in _COMMUNITY_BOT_BUSY:
        return
    now = pygame.time.get_ticks()
    if now < _community_bot_next_ms:
        return
    _community_bot_next_ms = now + COMMUNITY_BOT_TICK_MS
    indexes = _community_bot_indexes(accounts)
    if not indexes:
        return
    _collect_bot_payments(accounts)
    index = random.choice(indexes)
    action = random.choice((_bot_publish_map, _bot_list_item, _bot_buy_listing, _bot_follow, _bot_like_map))
    try:
        action(accounts, index)
    except (OSError, TypeError, ValueError, KeyError):
        return
