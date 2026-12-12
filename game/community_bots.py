"""Bots communautaires (cartes créatives, marché, abonnements et likes)."""

from collections import deque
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
    _read_creative_published_file,
    _write_creative_published_file,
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

def _bfs_distances(maze, origin):
    """Distances BFS (nombre réel de cases à marcher) depuis `origin`."""
    h = len(maze)
    w = len(maze[0]) if h else 0
    sx, sy = origin
    if not (0 <= sy < h and 0 <= sx < w) or maze[sy][sx] == CREATIVE_TILE_WALL:
        return {}
    dist = {(sx, sy): 0}
    queue = deque([(sx, sy)])
    while queue:
        cx, cy = queue.popleft()
        base = dist[(cx, cy)]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = cx + dx, cy + dy
            if 0 <= ny < h and 0 <= nx < w and (nx, ny) not in dist and maze[ny][nx] != CREATIVE_TILE_WALL:
                dist[(nx, ny)] = base + 1
                queue.append((nx, ny))
    return dist


def _bot_build_maze(rng):
    """Labyrinthe fun et équitable : boucles multiples, aucun cul-de-sac,
    spawn dégagé, 4-5 orbes bien réparties, ~32-40 pastilles et 1-2 fantômes loin du spawn."""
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

    # 1. Ouvrir de nombreuses boucles (~45% des murs séparateurs) pour fluidifier l'esquive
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
    for x, y in separators[: max(18, int(len(separators) * 0.45))]:
        maze[y][x] = CREATIVE_TILE_PATH

    # 2. Supprimer TOUS les culs-de-sac (cases à 1 seule sortie) pour éviter les pièges impossibles
    for _ in range(6):
        dead_ends = []
        for y in range(1, GRID_HEIGHT - 1):
            for x in range(1, GRID_WIDTH - 1):
                if maze[y][x] != CREATIVE_TILE_PATH:
                    continue
                open_n = sum(
                    1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                    if maze[y + dy][x + dx] != CREATIVE_TILE_WALL
                )
                if open_n <= 1:
                    dead_ends.append((x, y))
        if not dead_ends:
            break
        rng.shuffle(dead_ends)
        for x, y in dead_ends:
            wall_candidates = []
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                wx, wy = x + dx, y + dy
                if 1 <= wx < GRID_WIDTH - 1 and 1 <= wy < GRID_HEIGHT - 1 and maze[wy][wx] == CREATIVE_TILE_WALL:
                    # Privilégier un mur qui rejoint déjà un autre couloir
                    adj_open = sum(
                        1 for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                        if 0 <= wy + ddy < GRID_HEIGHT and 0 <= wx + ddx < GRID_WIDTH
                        and maze[wy + ddy][wx + ddx] != CREATIVE_TILE_WALL
                    )
                    wall_candidates.append((adj_open, wx, wy))
            if wall_candidates:
                best_open = max(item[0] for item in wall_candidates)
                best_walls = [(wx, wy) for adj, wx, wy in wall_candidates if adj == best_open]
                wx, wy = rng.choice(best_walls)
                maze[wy][wx] = CREATIVE_TILE_PATH

    paths = [
        (x, y) for y in range(1, GRID_HEIGHT - 1) for x in range(1, GRID_WIDTH - 1)
        if maze[y][x] == CREATIVE_TILE_PATH
    ]
    # Spawn sur un carrefour (>= 2 sorties) pour avoir toujours plusieurs échappatoires
    junctions = [
        (x, y) for (x, y) in paths
        if sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if maze[y + dy][x + dx] != CREATIVE_TILE_WALL) >= 2
    ]
    rng.shuffle(junctions)
    spawn = junctions[0] if junctions else (paths[0] if paths else (1, 1))

    dists = _bfs_distances(maze, spawn)
    reachable = [cell for cell in paths if cell != spawn and cell in dists]

    # 3. Placer 1 à 2 fantômes amicaux (wander / shy) à distance BFS >= 10 du spawn
    far_cells = [cell for cell in reachable if dists[cell] >= 10]
    if len(far_cells) < 2:
        far_cells = sorted(reachable, key=lambda c: dists[c], reverse=True)
    else:
        rng.shuffle(far_cells)

    ghost_count = rng.choice((1, 2))
    ghost_colors = (list(BLUE), list(GHOST_ORANGE), list(GHOST_PINK))
    ghost_modes = ("wander", "shy")
    ghosts = []
    ghost_cells = set()
    for cell in far_cells:
        if len(ghosts) >= ghost_count:
            break
        # Éviter de coller 2 fantômes côte à côte
        if any(abs(cell[0] - gx) + abs(cell[1] - gy) < 5 for gx, gy in ghost_cells):
            continue
        idx = len(ghosts)
        ghosts.append({
            "x": cell[0],
            "y": cell[1],
            "color": ghost_colors[idx % len(ghost_colors)],
            "mode": ghost_modes[idx % len(ghost_modes)],
        })
        ghost_cells.add(cell)

    # 4. Placer 4-5 orbes bien réparties (1 par quadrant + 1 bonus) puis 30-40 pastilles
    collectible_cells = [cell for cell in reachable if cell not in ghost_cells]
    mid_x, mid_y = GRID_WIDTH // 2, GRID_HEIGHT // 2
    orbs_chosen = []
    for qx in (0, 1):
        for qy in (0, 1):
            quad = [
                (x, y) for (x, y) in collectible_cells
                if (x >= mid_x) == bool(qx) and (y >= mid_y) == bool(qy)
                and (x, y) not in orbs_chosen
            ]
            if quad:
                orbs_chosen.append(rng.choice(quad))
    remaining_for_orbs = [c for c in collectible_cells if c not in orbs_chosen]
    rng.shuffle(remaining_for_orbs)
    target_orbs = rng.choice((4, 5))
    while len(orbs_chosen) < target_orbs and remaining_for_orbs:
        orbs_chosen.append(remaining_for_orbs.pop())

    for ox, oy in orbs_chosen:
        maze[oy][ox] = CREATIVE_TILE_PACGOMME

    orb_set = set(orbs_chosen)
    dot_pool = [c for c in collectible_cells if c not in orb_set]
    rng.shuffle(dot_pool)
    dot_count = min(len(dot_pool), rng.randint(28, 38))
    for dx, dy in dot_pool[:dot_count]:
        maze[dy][dx] = CREATIVE_TILE_DOT

    return maze, ghosts, [spawn[0], spawn[1]]


def _is_bot_map_playable(entry):
    """Vérifie qu'une map publiée par un bot est réellement jouable et équilibrée."""
    maze = entry.get("maze")
    if not isinstance(maze, list) or len(maze) != GRID_HEIGHT:
        return False
    if any(not isinstance(row, list) or len(row) != GRID_WIDTH for row in maze):
        return False
    spawn = entry.get("spawn")
    if not (isinstance(spawn, list) and len(spawn) == 2):
        return False
    sx, sy = int(spawn[0]), int(spawn[1])
    if not (0 <= sy < GRID_HEIGHT and 0 <= sx < GRID_WIDTH) or maze[sy][sx] == CREATIVE_TILE_WALL:
        return False

    dists = _bfs_distances(maze, (sx, sy))
    dots = 0
    orbs = 0
    open_cells = 0
    edges = 0
    dead_ends = 0
    for y in range(GRID_HEIGHT):
        for x in range(GRID_WIDTH):
            v = maze[y][x]
            if v == CREATIVE_TILE_WALL:
                continue
            open_cells += 1
            if v == CREATIVE_TILE_DOT:
                dots += 1
                if (x, y) not in dists:
                    return False
            elif v == CREATIVE_TILE_PACGOMME:
                orbs += 1
                if (x, y) not in dists:
                    return False
            if 1 <= x < GRID_WIDTH - 1 and 1 <= y < GRID_HEIGHT - 1:
                deg = sum(
                    1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                    if maze[y + dy][x + dx] != CREATIVE_TILE_WALL
                )
                edges += deg
                if deg <= 1:
                    dead_ends += 1

    cycles = (edges // 2) - open_cells + 1
    if cycles < 8 or dead_ends > 2 or orbs < 4 or not (10 <= dots <= 45):
        return False

    ghosts = entry.get("ghosts") or []
    if len(ghosts) > 2:
        return False
    for g in ghosts:
        if not isinstance(g, dict):
            return False
        if g.get("mode") == "chase":
            return False
        gx, gy = int(g.get("x", 0)), int(g.get("y", 0))
        if dists.get((gx, gy), 0) < 9:
            return False
    return True


def _repair_unplayable_bot_maps(accounts):
    """Régénère automatiquement les anciennes maps impossibles des bots (sans toucher aux maps joueurs)."""
    indexes = _community_bot_indexes(accounts)
    if not indexes:
        return 0
    bot_keys = {_creative_account_key(i) for i in indexes}
    key_to_index = {_creative_account_key(i): i for i in indexes}
    data = _read_creative_published_file()
    maps = data.get("maps")
    if not isinstance(maps, list) or not maps:
        return 0

    repaired = 0
    for entry in maps:
        if not isinstance(entry, dict):
            continue
        author_key = str(entry.get("author_account") or "")
        if author_key not in bot_keys:
            continue
        if _is_bot_map_playable(entry):
            continue
        rng = random.Random(f"repair::{entry.get('id') or entry.get('name')}::{repaired}")
        maze, ghosts, spawn = _bot_build_maze(rng)
        entry["maze"] = maze
        entry["ghosts"] = ghosts
        entry["spawn"] = spawn
        repaired += 1
        bot_idx = key_to_index.get(author_key)
        map_name = entry.get("name")
        if bot_idx is not None and map_name:
            try:
                save_named_creative_level(map_name, maze, ghosts, bot_idx, spawn=spawn)
            except Exception:
                pass

    if repaired > 0:
        _write_creative_published_file(data)
    return repaired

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
    """Répare les vieilles maps injouables des bots et en crée quelques-unes au départ."""
    _repair_unplayable_bot_maps(accounts)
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
